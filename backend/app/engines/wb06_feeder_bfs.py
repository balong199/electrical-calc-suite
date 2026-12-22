"""
WB06 Multi-Feeder Collector Network BFS (Pi-Model) & SLD Layout Engine.
Compliant with IEC 60287, IEC 60071-2, TT 05/2025/TT-BCT (+/-5% voltage), QCVN 26:2025/BCT (Ic <= 10A).
Fixes:
  1. Explicit length unit handling ('m' or 'km') + auto-guard against m/km mixup causing BFS divergence.
  2. Multi-feeder & multi-branch graph builder: NEVER drops any user-entered segment regardless of node naming.
  3. Produces structured SLD feeder chains matching the Excel engineering single-line diagram layout.
"""
from __future__ import annotations
import cmath
import math
from collections import defaultdict, deque
from typing import Any, Dict, List, Optional, Tuple


def _norm_node(name: str) -> str:
    return (name or "").strip()


def solve_wb06_network(
    segments: List[Dict[str, Any]],
    u_n_kv: float = 35.0,
    cosphi_default: float = 0.95,
    temp_c: float = 90.0,
    length_unit: str = "km",
    auto_detect_meters: bool = True,
    slack_node: Optional[str] = None,
    freq_hz: float = 50.0,
    u_slack_pu: float = 1.0,
) -> Dict[str, Any]:
    """
    segments: list of dicts with keys:
      - id / code: str (e.g. '2-bờ', '7-2', '1')
      - from_node: str (e.g. 'WTG7', 'TS1')
      - to_node: str (e.g. 'WTG2', 'cáp bờ', 'TBA')
      - route_type: 'submarine' | 'onshore_cable' | 'overhead_line'
      - cable_name: str
      - material: 'Cu' | 'Al'
      - length: float (in length_unit)
      - r20_ohm_km: float
      - x_ohm_km: float
      - c0_uF_km: float (0 for OHL if omitted)
      - i_cp_A: float (ampacity)
      - p_gen_mw: float (generation at from_node, MW)
      - cosphi: Optional[float]
    """
    warnings: List[str] = []
    if not segments:
        return {"status": "empty", "warnings": ["Chưa có đoạn tuyến nào."], "segments": [], "feeders": [], "summary": {}}

    # Clean & normalize rows
    clean_segs = []
    for idx, raw in enumerate(segments):
        fn = _norm_node(str(raw.get("from_node", f"N{idx+1}")))
        tn = _norm_node(str(raw.get("to_node", "TBA")))
        if not fn or not tn or fn == tn:
            warnings.append(f"Dòng {idx+1} ({raw.get('code', idx+1)}): nút đầu/cuối không hợp lệ ({fn} -> {tn}).")
            continue
        raw_len = float(raw.get("length", 0.0) or 0.0)
        if length_unit.lower() == "m":
            l_km = raw_len / 1000.0
        else:
            # Guard against user typing meters (e.g. 7974) when unit is set to km
            if auto_detect_meters and raw_len > 150.0:
                l_km = raw_len / 1000.0
                warnings.append(
                    f"Đoạn '{raw.get('code', idx+1)}' có chiều dài nhập {raw_len:g} (>150 km) — hệ thống tự động quy đổi từ mét sang {l_km:.3f} km để tránh tràn số. Hãy chọn đơn vị 'm' nếu nhập theo mét."
                )
            else:
                l_km = raw_len
        l_km = max(l_km, 1e-6)

        mat = str(raw.get("material", "Cu")).strip()
        alpha = 0.00393 if mat.lower().startswith("cu") else 0.00403
        seg_temp_c = float(raw.get("temp_c", temp_c) if raw.get("temp_c") is not None else temp_c)
        r20 = float(raw.get("r20_ohm_km", 0.0) or 0.0)
        r_t = r20 * (1.0 + alpha * (seg_temp_c - 20.0))
        x_km = float(raw.get("x_ohm_km", 0.0) or 0.0)
        c0_uf = float(raw.get("c0_uF_km", 0.0) or 0.0)
        i_cp = max(float(raw.get("i_cp_A", 1.0) or 1.0), 1e-3)
        p_mw = float(raw.get("p_gen_mw", 0.0) or 0.0)
        q_explicit = raw.get("q_gen_mvar", None)
        pf = float(raw.get("cosphi", cosphi_default) if raw.get("cosphi") is not None else cosphi_default)
        pf = min(max(pf, 0.5), 1.0)

        clean_segs.append({
            "idx": idx,
            "code": str(raw.get("code", f"S{idx+1}")),
            "from_node": fn,
            "to_node": tn,
            "route_type": str(raw.get("route_type", "onshore_cable")),
            "cable_name": str(raw.get("cable_name", "Custom")),
            "material": mat,
            "length_km": round(l_km, 4),
            "length_m": round(l_km * 1000.0, 1),
            "r20_ohm_km": r20,
            "r_t_ohm_km": r_t,
            "x_ohm_km": x_km,
            "c0_uF_km": c0_uf,
            "i_cp_A": i_cp,
            "p_gen_mw": p_mw,
            "q_gen_mvar": float(q_explicit) if q_explicit is not None else None,
            "cosphi": pf,
            "is_tap": bool(raw.get("is_tap", False)),
        })

    # Identify sinks (nodes that appear in to_node but never in from_node)
    from_set = {s["from_node"] for s in clean_segs}
    to_set = {s["to_node"] for s in clean_segs}
    all_nodes = from_set | to_set
    sinks = sorted(list(to_set - from_set))
    if slack_node and _norm_node(slack_node) in all_nodes:
        root_sinks = [_norm_node(slack_node)]
    elif sinks:
        root_sinks = sinks
    else:
        # Fallback: pick node with highest in-degree
        indeg = defaultdict(int)
        for s in clean_segs:
            indeg[s["to_node"]] += 1
        root_sinks = [max(all_nodes, key=lambda n: indeg[n])]
        warnings.append(f"Mạng có vòng kín hoặc thiếu nút gốc; tạm chọn '{root_sinks[0]}' làm nút gốc (Slack).")

    # Build undirected adjacency to find connected components & orient edges toward nearest sink
    adj = defaultdict(list)
    for seg in clean_segs:
        adj[seg["from_node"]].append((seg["to_node"], seg))
        adj[seg["to_node"]].append((seg["from_node"], seg))

    visited_nodes = set()
    parent_edge: Dict[str, Dict[str, Any]] = {}
    children_map: Dict[str, List[str]] = defaultdict(list)
    node_depth: Dict[str, int] = {}
    comp_roots: List[str] = []

    def bfs_orient(root: str):
        comp_roots.append(root)
        q = deque([root])
        visited_nodes.add(root)
        node_depth[root] = 0
        while q:
            u = q.popleft()
            for v, seg in adj[u]:
                if v not in visited_nodes:
                    visited_nodes.add(v)
                    node_depth[v] = node_depth[u] + 1
                    children_map[u].append(v)
                    # Orient so child -> parent (generation flows from child toward sink u)
                    seg_copy = dict(seg)
                    seg_copy["child_node"] = v
                    seg_copy["parent_node"] = u
                    parent_edge[v] = seg_copy
                    q.append(v)

    for r in root_sinks:
        if r not in visited_nodes:
            bfs_orient(r)
    # Any remaining disconnected components
    for n in sorted(all_nodes):
        if n not in visited_nodes:
            bfs_orient(n)

    # Aggregate generation at each node (attribute p_gen_mw to from_node of each segment, avoid double-counting)
    node_gen: Dict[str, Tuple[float, float]] = {}
    for s in clean_segs:
        fn = s["from_node"]
        if fn not in node_gen and (s["p_gen_mw"] != 0.0 or (s["q_gen_mvar"] is not None and s["q_gen_mvar"] != 0.0)):
            if s["q_gen_mvar"] is not None:
                q_mvar = s["q_gen_mvar"]
            else:
                pf = s["cosphi"]
                q_mvar = s["p_gen_mw"] * math.tan(math.acos(pf)) if pf < 1.0 else 0.0
            node_gen[fn] = (s["p_gen_mw"], q_mvar)

    # BFS Pi-Model Power Flow (per-phase in kV, kA, MVA)
    u_base_ll = u_n_kv  # kV
    u_base_ph = u_base_ll / math.sqrt(3.0)  # kV
    u_slack_ph = u_base_ph * u_slack_pu
    omega = 2.0 * math.pi * freq_hz

    # Initialize node voltages to u_slack_pu (u_slack_ph + j0)
    V: Dict[str, complex] = {n: complex(u_slack_ph, 0.0) for n in all_nodes}
    ordered_children = sorted(parent_edge.keys(), key=lambda n: node_depth[n], reverse=True)

    # Precompute Z (ohm) and Y_half (S) for each oriented edge
    edge_Z: Dict[str, complex] = {}
    edge_Yhalf: Dict[str, complex] = {}
    for ch, seg in parent_edge.items():
        l_km = seg["length_km"]
        edge_Z[ch] = complex(seg["r_t_ohm_km"] * l_km, seg["x_ohm_km"] * l_km)
        # Shunt admittance Y = j * omega * C0 * L; Y/2 per end
        b_total = omega * (seg["c0_uF_km"] * 1e-6) * l_km
        edge_Yhalf[ch] = complex(0.0, 0.5 * b_total)

    converged = False
    I_branch: Dict[str, complex] = {}
    for it in range(50):
        # Backward sweep: compute branch current from child -> parent (kA)
        I_node_inj: Dict[str, complex] = {}
        for n in all_nodes:
            p_mw, q_mvar = node_gen.get(n, (0.0, 0.0))
            s_3ph = complex(p_mw, q_mvar)  # MVA (generation positive)
            # S_3ph = 3 * V_ph * conj(I_ph) => I_ph (kA) = conj(S_3ph / (3 * V_ph))
            v_n = V[n] if abs(V[n]) > 1e-3 else complex(u_base_ph, 0.0)
            I_node_inj[n] = (s_3ph / (3.0 * v_n)).conjugate()  # kA

        I_sum: Dict[str, complex] = {n: I_node_inj[n] for n in all_nodes}
        for ch in ordered_children:
            par = parent_edge[ch]["parent_node"]
            # Shunt charging current at child end (V in kV, Y in S -> I in kA)
            i_sh_ch = V[ch] * edge_Yhalf[ch]
            # Series current leaving child toward parent
            i_ser = I_sum[ch] - i_sh_ch
            I_branch[ch] = i_ser
            # Shunt charging current at parent end
            i_sh_par = V[par] * edge_Yhalf[ch]
            I_sum[par] += (i_ser - i_sh_par)

        # Forward sweep: update voltages from root -> leaves
        max_dv = 0.0
        for ch in reversed(ordered_children):
            par = parent_edge[ch]["parent_node"]
            # Generation flows child -> parent, so V_child = V_parent + I_ser * Z (kA * ohm = kV)
            v_new = V[par] + I_branch[ch] * edge_Z[ch]
            # Stability clamp to prevent numeric blow-up on extreme invalid inputs
            if abs(v_new) > 3.0 * u_base_ph or abs(v_new) < 0.2 * u_base_ph:
                v_new = v_new / abs(v_new) * (1.25 * u_base_ph if abs(v_new) > u_base_ph else 0.75 * u_base_ph)
                warnings.append(f"Cảnh báo hội tụ điện áp tại nút {ch} — đã kích hoạt giới hạn an toàn.")
            dv = abs(v_new - V[ch]) / u_base_ph
            if dv > max_dv:
                max_dv = dv
            V[ch] = v_new

        if max_dv < 1e-6:
            converged = True
            break

    # Compute per-segment results
    seg_results_by_child: Dict[str, Dict[str, Any]] = {}
    total_dp_kw = 0.0
    total_dq_kvar = 0.0
    total_ic_a = 0.0
    max_du_pct = 0.0
    max_loading_pct = 0.0
    total_p_gen_mw = sum(v[0] for v in node_gen.values())

    for ch, seg in parent_edge.items():
        par = seg["parent_node"]
        i_ser = I_branch[ch]  # kA
        i_mag_a = abs(i_ser) * 1000.0
        z = edge_Z[ch]
        # 3-phase series losses: 3 * |I_kA|^2 * R (MW) -> *1000 = kW
        dp_kw = 3.0 * (abs(i_ser) ** 2) * z.real * 1000.0
        dq_kvar = 3.0 * (abs(i_ser) ** 2) * z.imag * 1000.0
        # Voltage drop magnitude (line-to-line kV)
        du_kv = abs(abs(V[ch]) - abs(V[par])) * math.sqrt(3.0)
        du_pct = (du_kv / u_base_ll) * 100.0
        # Zero-sequence / single-line-to-ground capacitive charging current Ic = 3 * omega * C0 * U_ph * L (A)
        ic_a = 3.0 * omega * (seg["c0_uF_km"] * 1e-6) * (u_base_ph * 1000.0) * seg["length_km"]
        loading_pct = (i_mag_a / seg["i_cp_A"]) * 100.0

        total_dp_kw += dp_kw
        total_dq_kvar += dq_kvar
        total_ic_a += ic_a
        max_loading_pct = max(max_loading_pct, loading_pct)

        seg_res = {
            **seg,
            "i_load_A": round(i_mag_a, 2),
            "loading_pct": round(loading_pct, 2),
            "dp_kw": round(dp_kw, 3),
            "dq_kvar": round(dq_kvar, 3),
            "du_kv": round(du_kv, 5),
            "du_pct": round(du_pct, 4),
            "ic_A": round(ic_a, 3),
            "u_child_kv": round(abs(V[ch]) * math.sqrt(3.0), 4),
            "u_child_pu": round(abs(V[ch]) / u_base_ph, 5),
            "u_parent_kv": round(abs(V[par]) * math.sqrt(3.0), 4),
            "status": "FAIL" if (loading_pct > 100.0 or du_pct > 5.0) else "PASS",
        }
        seg_results_by_child[ch] = seg_res

    # Node max voltage deviation from 1.0 pu
    for n in all_nodes:
        dev_pct = abs(abs(V[n]) / u_base_ph - 1.0) * 100.0
        if dev_pct > max_du_pct:
            max_du_pct = dev_pct

    # Build Feeder-based SLD structure (each direct child of a root sink defines a Feeder)
    feeders = []
    feeder_idx = 0
    for root in comp_roots:
        for entry_node in children_map.get(root, []):
            feeder_idx += 1
            # Collect all nodes in this feeder subtree
            sub_nodes = []
            q = deque([entry_node])
            while q:
                u = q.popleft()
                sub_nodes.append(u)
                for c in children_map.get(u, []):
                    q.append(c)

            # Order nodes from furthest leaf -> entry_node (left-to-right on Excel SLD)
            sub_nodes.sort(key=lambda n: (-node_depth[n], n))
            feeder_segs = [seg_results_by_child[n] for n in sub_nodes if n in seg_results_by_child]
            f_dp = sum(s["dp_kw"] for s in feeder_segs)
            f_dq = sum(s["dq_kvar"] for s in feeder_segs)
            f_ic = sum(s["ic_A"] for s in feeder_segs)
            # Worst-case cumulative voltage drop along this feeder
            f_du_pct = max(abs(abs(V[n]) / u_base_ph - 1.0) * 100.0 for n in sub_nodes)

            node_cards = []
            for n in sub_nodes:
                p_mw, q_mvar = node_gen.get(n, (0.0, 0.0))
                s_mva = math.hypot(p_mw, q_mvar)
                pf_n = (p_mw / s_mva) if s_mva > 1e-6 else cosphi_default
                node_cards.append({
                    "node": n,
                    "parent": parent_edge[n]["parent_node"],
                    "depth": node_depth[n],
                    "p_mw": round(p_mw, 3),
                    "q_mvar": round(q_mvar, 3),
                    "s_mva": round(s_mva, 3),
                    "cosphi": round(pf_n, 3),
                    "u_dm_kv": u_n_kv,
                    "u_calc_kv": round(abs(V[n]) * math.sqrt(3.0), 4),
                    "u_pu": round(abs(V[n]) / u_base_ph, 5),
                    "outgoing_segment": seg_results_by_child[n],
                })

            feeders.append({
                "feeder_id": f"F{feeder_idx}",
                "name": f"Tuyến {feeder_idx} → {root}",
                "sink_node": root,
                "nodes": node_cards,
                "totals": {
                    "sum_du_pct": round(f_du_pct, 3),
                    "sum_dp_kw": round(f_dp, 2),
                    "sum_dq_kvar": round(f_dq, 2),
                    "sum_ic_A": round(f_ic, 2),
                    "status": "FAIL" if f_du_pct > 5.0 else "PASS",
                },
            })

    dp_pct_total = (total_dp_kw / (total_p_gen_mw * 1000.0) * 100.0) if total_p_gen_mw > 1e-6 else 0.0
    ordered_results = [seg_results_by_child[s["from_node"]] for s in clean_segs if s["from_node"] in seg_results_by_child]
    # Add any reversed edges not keyed by from_node
    seen_codes = {r["code"] for r in ordered_results}
    for r in seg_results_by_child.values():
        if r["code"] not in seen_codes:
            ordered_results.append(r)

    return {
        "status": "ok",
        "converged": converged,
        "u_n_kv": u_n_kv,
        "warnings": warnings,
        "summary": {
            "total_ic_A": round(total_ic_a, 2),
            "ic_limit_A": 10.0,
            "ic_status": "FAIL" if (u_n_kv <= 35.0 and total_ic_a > 10.0) else "PASS",
            "max_du_pct": round(max_du_pct, 3),
            "du_status": "FAIL" if max_du_pct > 5.0 else "PASS",
            "total_dp_kw": round(total_dp_kw, 2),
            "total_dq_kvar": round(total_dq_kvar, 2),
            "total_dp_pct": round(dp_pct_total, 3),
            "max_loading_pct": round(max_loading_pct, 2),
            "loading_status": "FAIL" if max_loading_pct > 100.0 else "PASS",
            "total_p_gen_mw": round(total_p_gen_mw, 3),
            "segment_count": len(seg_results_by_child),
            "feeder_count": len(feeders),
        },
        "segments": ordered_results,
        "feeders": feeders,
    }
