"""
WB06 / M06 — Collector Network BFS Power Flow (Pi-model) & 35 kV Isolated Neutral Capacitive Current Check.
Fixes BUG-05 (alpha_Cu=0.00393, alpha_Al=0.00403 at T_op, BFS Pi-model) & BUG-06 (Ic > 10A QCVN alert + Ik2E).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.core.standards_db import IEC_60949_MATERIALS, QCVN_26_2025
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries, SweepThreshold,
    safe_div,
)


class CollectorBranch(BaseModel):
    branch_id: str
    from_node: str
    to_node: str
    line_type: Literal["cable", "submarine", "ohl"] = "cable"
    catalog_id: Optional[str] = None
    material: Literal["Al", "Cu"] = "Al"
    length_km: float = Field(..., gt=0)
    R20_ohm_km: float = Field(..., gt=0)
    X_ohm_km: float = Field(..., ge=0)
    C0_uF_km: float = Field(..., ge=0)
    I_amp_A: float = Field(450.0, gt=0)
    P_gen_MW: float = Field(0.0, ge=0)
    Q_gen_MVAr: float = Field(0.0)


def default_collector_35kv_branches() -> List[CollectorBranch]:
    return [
        CollectorBranch(branch_id="C1_TBA_WTG1", from_node="TBA_35kV", to_node="WTG1", line_type="cable", material="Al", length_km=0.95, R20_ohm_km=0.0778, X_ohm_km=0.109, C0_uF_km=0.270, I_amp_A=470.0, P_gen_MW=5.5, Q_gen_MVAr=0.0),
        CollectorBranch(branch_id="C2_WTG1_WTG2", from_node="WTG1", to_node="WTG2", line_type="cable", material="Al", length_km=0.88, R20_ohm_km=0.1000, X_ohm_km=0.114, C0_uF_km=0.270, I_amp_A=415.0, P_gen_MW=5.5, Q_gen_MVAr=0.0),
        CollectorBranch(branch_id="OHL1_WTG2_WTG3", from_node="WTG2", to_node="WTG3", line_type="ohl", material="Al", length_km=4.10, R20_ohm_km=0.2440, X_ohm_km=0.376, C0_uF_km=0.0095, I_amp_A=380.0, P_gen_MW=5.5, Q_gen_MVAr=0.0),
        CollectorBranch(branch_id="OHL2_WTG3_WTG4", from_node="WTG3", to_node="WTG4", line_type="ohl", material="Al", length_km=3.47, R20_ohm_km=0.2440, X_ohm_km=0.376, C0_uF_km=0.0095, I_amp_A=380.0, P_gen_MW=5.5, Q_gen_MVAr=0.0),
    ]


class M06Input(BaseModel):
    route_type: Literal["onshore_cable", "submarine_cable", "overhead_line"] = Field("onshore_cable")
    Un_kV: float = Field(35.0, gt=0)
    U_slack_pu: float = Field(1.0, gt=0.8, le=1.15)
    f_Hz: float = Field(50.0, gt=0, le=60.0)
    T_op_cable_C: float = Field(90.0, ge=20.0, le=120.0)
    T_op_ohl_C: float = Field(70.0, ge=20.0, le=120.0)
    neutral_mode: Literal["isolated", "petersen", "ngr", "solid"] = Field("isolated")
    Ik2E_kA: float = Field(8.47, ge=0)
    phase2_extra_Ic_A: float = Field(0.0, ge=0)
    power_scale: float = Field(1.0, ge=0.0, le=2.0)
    branches: List[CollectorBranch] = Field(default_factory=default_collector_35kv_branches)


def calculate_m06(inp: M06Input) -> ModuleCalcResponse:
    U_base_V = inp.Un_kV * 1e3
    U_ph_V = U_base_V / math.sqrt(3.0)
    omega = 2.0 * math.pi * inp.f_Hz

    branch_params: List[Dict[str, Any]] = []
    nodes: set[str] = set()
    children_map: Dict[str, List[int]] = {}
    in_deg: Dict[str, int] = {}
    Ic_cable_A = 0.0
    Ic_submarine_A = 0.0
    Ic_ohl_A = 0.0
    Qc_total_VAr = 0.0

    for idx, br in enumerate(inp.branches):
        alpha_20 = IEC_60949_MATERIALS[br.material]["alpha_20"]
        T_op = inp.T_op_cable_C if br.line_type in ("cable", "submarine") else inp.T_op_ohl_C
        R_T_ohm = br.R20_ohm_km * (1.0 + alpha_20 * (T_op - 20.0)) * br.length_km
        X_ohm = br.X_ohm_km * br.length_km
        B_S = omega * (br.C0_uF_km * 1e-6) * br.length_km
        ic_br = 3.0 * omega * (br.C0_uF_km * 1e-6) * U_ph_V * br.length_km
        if br.line_type == "cable":
            Ic_cable_A += ic_br
        elif br.line_type == "submarine":
            Ic_submarine_A += ic_br
        else:
            Ic_ohl_A += ic_br
        Qc_total_VAr += B_S * (U_base_V ** 2)

        branch_params.append({
            "br": br, "R_ohm": R_T_ohm, "X_ohm": X_ohm, "Z_ohm": complex(R_T_ohm, X_ohm),
            "B_half_S": B_S / 2.0, "Ic_A": ic_br,
            "P_W": br.P_gen_MW * 1e6 * inp.power_scale, "Q_VAr": br.Q_gen_MVAr * 1e6 * inp.power_scale,
        })
        nodes.add(br.from_node)
        nodes.add(br.to_node)
        children_map.setdefault(br.from_node, []).append(idx)
        in_deg[br.to_node] = in_deg.get(br.to_node, 0) + 1
        in_deg.setdefault(br.from_node, 0)

    root_candidates = [n for n, d in in_deg.items() if d == 0]
    root_node = root_candidates[0] if root_candidates else (inp.branches[0].from_node if inp.branches else "TBA_35kV")

    ordered_idx: List[int] = []
    q = [root_node]
    seen = {root_node}
    while q:
        curr = q.pop(0)
        for b_idx in children_map.get(curr, []):
            ordered_idx.append(b_idx)
            nxt = branch_params[b_idx]["br"].to_node
            if nxt not in seen:
                seen.add(nxt)
                q.append(nxt)

    V_slack = complex(U_ph_V * inp.U_slack_pu, 0.0)
    V_node: Dict[str, complex] = {n: V_slack for n in nodes}
    S_inj: Dict[str, complex] = {n: 0j for n in nodes}
    for bp in branch_params:
        S_inj[bp["br"].to_node] += complex(bp["P_W"], bp["Q_VAr"])

    I_branch: Dict[int, complex] = {i: 0j for i in range(len(branch_params))}
    for _ in range(40):
        V_prev = dict(V_node)
        I_net = {n: ((S_inj[n] / (3.0 * V_node[n])).conjugate() if abs(V_node[n]) > 1e-6 else 0j) for n in nodes}
        for b_idx in reversed(ordered_idx):
            bp = branch_params[b_idx]
            u, v = bp["br"].from_node, bp["br"].to_node
            I_series = I_net[v] - complex(0.0, bp["B_half_S"]) * V_node[v]
            I_branch[b_idx] = I_series
            I_net[u] = I_net[u] + I_series - complex(0.0, bp["B_half_S"]) * V_node[u]
        V_node[root_node] = V_slack
        for b_idx in ordered_idx:
            bp = branch_params[b_idx]
            V_node[bp["br"].to_node] = V_node[bp["br"].from_node] + I_branch[b_idx] * bp["Z_ohm"]
        if max((abs(V_node[n] - V_prev[n]) / U_ph_V for n in nodes), default=0.0) < 1e-7:
            break

    total_P_gen_MW = sum(bp["P_W"] for bp in branch_params) * 1e-6
    total_P_loss_W = 0.0
    loss_cable_W = 0.0
    loss_submarine_W = 0.0
    loss_ohl_W = 0.0
    total_Q_loss_VAr = 0.0
    max_loading_pct = 0.0
    max_loading_branch = ""
    branch_results = []

    for idx, bp in enumerate(branch_params):
        I_mag = abs(I_branch[idx])
        p_loss = 3.0 * (I_mag ** 2) * bp["R_ohm"]
        q_loss = 3.0 * (I_mag ** 2) * bp["X_ohm"]
        total_P_loss_W += p_loss
        if bp["br"].line_type == "cable":
            loss_cable_W += p_loss
        elif bp["br"].line_type == "submarine":
            loss_submarine_W += p_loss
        else:
            loss_ohl_W += p_loss
        total_Q_loss_VAr += q_loss
        load_pct = safe_div(I_mag, bp["br"].I_amp_A) * 100.0
        if load_pct > max_loading_pct:
            max_loading_pct = load_pct
            max_loading_branch = bp["br"].branch_id
        v_to_pu = abs(V_node[bp["br"].to_node]) / U_ph_V
        du_pct = abs(v_to_pu - inp.U_slack_pu) * 100.0
        branch_results.append({
            "branch_id": bp["br"].branch_id, "from_node": bp["br"].from_node, "to_node": bp["br"].to_node,
            "line_type": bp["br"].line_type, "length_km": bp["br"].length_km,
            "I_A": round(I_mag, 2), "I_amp_A": bp["br"].I_amp_A, "loading_pct": round(load_pct, 1),
            "P_loss_kW": round(p_loss * 1e-3, 3), "Q_loss_kVAr": round(q_loss * 1e-3, 3),
            "V_to_pu": round(v_to_pu, 4), "dU_pct": round(du_pct, 3), "Ic_A": round(bp["Ic_A"], 3),
            "status": "PASS" if (load_pct <= 100.0 and du_pct <= 5.0) else "FAIL",
        })

    total_P_loss_MW = total_P_loss_W * 1e-6
    total_Q_loss_MVAr = total_Q_loss_VAr * 1e-6
    Qc_total_MVAr = Qc_total_VAr * 1e-6
    loss_pct = safe_div(total_P_loss_MW, total_P_gen_MW) * 100.0 if total_P_gen_MW > 1e-9 else 0.0
    v_pu_list = [abs(V_node[n]) / U_ph_V for n in nodes]
    v_max_pu, v_min_pu = (max(v_pu_list), min(v_pu_list)) if v_pu_list else (1.0, 1.0)
    max_v_dev_pct = max(abs(v_max_pu - 1.0), abs(1.0 - v_min_pu)) * 100.0

    Ic_total_A = Ic_cable_A + Ic_submarine_A + Ic_ohl_A + inp.phase2_extra_Ic_A
    ic_limit_A = QCVN_26_2025["isolated_35kv_ic_limit_A"]
    ic_exceeded = (inp.neutral_mode == "isolated") and (Ic_total_A > ic_limit_A)
    fault_check_mode = "Chạm đất kép Ik2E (Lưới trung tính cách ly)" if inp.neutral_mode == "isolated" else "Ngắn mạch 1 pha chạm đất"

    warnings: List[str] = []
    if ic_exceeded:
        warnings.append(f"CẢNH BÁO ĐỎ QCVN 26:2025/BCT: Dòng điện dung chạm đất Ic = {Ic_total_A:.2f} A > 10 A trong lưới 35 kV trung tính cách ly! Bắt buộc lắp cuộn Petersen / NGR.")

    neutral_lbl = {"isolated": "cách ly 35 kV", "petersen": "Cuộn Petersen", "ngr": "Điện trở NGR", "solid": "Nối đất trực tiếp"}.get(inp.neutral_mode, inp.neutral_mode)
    checks = [
        CheckItem(
            code="WB06-IC35",
            name=f"Dòng điện dung chạm đất Ic ({neutral_lbl})",
            value=round(Ic_total_A, 2),
            limit=ic_limit_A if inp.neutral_mode == "isolated" else None,
            unit="A",
            utilization_pct=round(safe_div(Ic_total_A, ic_limit_A) * 100.0, 1) if inp.neutral_mode == "isolated" else None,
            status="FAIL" if ic_exceeded else "PASS",
            standard="QCVN 26:2025/BCT & IEC 60071-2 (Fix BUG-06)",
            message=f"Ic_tổng = {Ic_total_A:.2f} A (Đất {Ic_cable_A:.2f} A + Biển {Ic_submarine_A:.2f} A + ĐZ {Ic_ohl_A:.2f} A). Chế độ: {fault_check_mode}.",
        ),
        CheckItem(code="WB06-VOLT", name="Độ lệch điện áp nút lớn nhất ΔU%", value=round(max_v_dev_pct, 2), limit=5.0, unit="%", utilization_pct=round(safe_div(max_v_dev_pct, 5.0) * 100.0, 1), status="PASS" if max_v_dev_pct <= 5.0 else "FAIL", standard="TT 05/2025/TT-BCT (±5%)", message=f"V_min={v_min_pu:.4f} pu, V_max={v_max_pu:.4f} pu."),
        CheckItem(code="WB06-LOSS", name="Tổn thất công suất tác dụng mạng thu gom ΔP%", value=round(loss_pct, 3), limit=2.5, unit="%", utilization_pct=round(safe_div(loss_pct, 2.5) * 100.0, 1), status="PASS" if loss_pct <= 2.5 else "WARN", standard="TT 05/2025 (Fix BUG-05 BFS Π-Model)", message=f"ΔP = {total_P_loss_MW*1000:.2f} kW / {total_P_gen_MW:.2f} MW = {loss_pct:.3f}%."),
        CheckItem(code="WB06-LOAD", name="Hệ số mang tải nhánh cáp cao nhất", value=round(max_loading_pct, 1), limit=100.0, unit="%", utilization_pct=round(max_loading_pct, 1), status="PASS" if max_loading_pct <= 100.0 else "FAIL", standard="IEC 60287", message=f"Nhánh tải cao nhất: {max_loading_branch} ({max_loading_pct:.1f}%)."),
    ]

    remediations: List[RemediationTier] = []
    if any(c.status == "FAIL" for c in checks):
        remediations = [
            RemediationTier(level=1, title="Điều chỉnh nấc OLTC thanh cái 35 kV về 0.99 pu", description="Hạ điện áp thanh cái TBA để giữ điện áp các nút tuabin trong dải ±5%.", action_params={"U_slack_pu": 0.99}),
            RemediationTier(level=2, title="Chuyển chế độ trung tính sang cuộn Petersen / NGR", description=f"Vì Ic = {Ic_total_A:.2f} A > 10 A, bắt buộc lắp cuộn dập hồ quang Petersen hoặc điện trở NGR theo QCVN 26:2025.", action_params={"neutral_mode": "petersen"}),
            RemediationTier(level=3, title="Tách phân đoạn thanh cái GĐ1/GĐ2 hoặc nâng tiết diện cáp gốc", description="Giảm tổng chiều dài cáp đấu chung thanh cái và giảm tổn thất ΔP%.", action_params={"neutral_mode": "ngr"}),
        ]

    formula_trace = [
        FormulaStep(step="1. Trào lưu BFS mô hình Π & hiệu chỉnh nhiệt độ chuẩn (Fix BUG-05)", latex=r"R(T_{\text{op}}) = R_{20}[1+\alpha_{20}(T_{\text{op}}-20)], \quad \alpha_{\text{Al}}=0.00403, \ \alpha_{\text{Cu}}=0.00393", substituted=rf"\Delta P = {total_P_loss_MW*1000:.2f}\text{{ kW}} ({loss_pct:.3f}\%), \ V_{{\max}} = {v_max_pu:.4f}\text{{ pu}}", result=f"ΔP = {loss_pct:.3f}%, ΔU_max = {max_v_dev_pct:.2f}%", standard="BFS Π-Model / TT 05/2025"),
        FormulaStep(step="2. Dòng điện dung chạm đất 35 kV trung tính cách ly (Fix BUG-06)", latex=r"I_c = \sum 3\omega C_0 U_{\text{ph}} L \le 10\ \text{A}", substituted=rf"I_c = {Ic_cable_A:.2f}\text{{ A (cáp)}} + {Ic_ohl_A:.2f}\text{{ A (ĐZ)}} + {inp.phase2_extra_Ic_A:.2f}\text{{ A (GĐ2)}}", result=f"{Ic_total_A:.2f} A ({'VƯỢT 10 A' if ic_exceeded else 'ĐẠT'})", standard="QCVN 26:2025/BCT"),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "FAIL" if any(c.status == "FAIL" for c in checks) else ("WARN" if any(c.status == "WARN" for c in checks) else "PASS")
    conclusion = (
        f"Tổn thất mạng thu gom ΔP = {total_P_loss_MW*1000:.1f} kW ({loss_pct:.3f}%), độ lệch áp ΔU_max = {max_v_dev_pct:.2f}%, tổng dòng điện dung chạm đất Ic = {Ic_total_A:.2f} A. "
        + ("KẾT LUẬN: KHÔNG ĐẠT — dòng Ic vượt quá 10 A cho lưới trung tính cách ly 35 kV theo QCVN 26:2025/BCT, cần lắp cuộn Petersen hoặc NGR." if ic_exceeded else ("KẾT LUẬN: ĐẠT yêu cầu trào lưu, tổn thất và chế độ trung tính 35 kV." if overall != "FAIL" else "KẾT LUẬN: CÓ NHÁNH QUÁ TẢI HOẶC LỆCH ÁP > 5%."))
    )

    return ModuleCalcResponse(
        module_id="M06", wb_id="WB06", module_name="Tổn thất Điện áp, Công suất & Trung tính 35 kV", overall_status=overall,
        outputs={
            "total_P_gen_MW": round(total_P_gen_MW, 3), "total_P_loss_MW": round(total_P_loss_MW, 4),
            "total_P_loss_kW": round(total_P_loss_MW * 1000.0, 2), "total_Q_loss_MVAr": round(total_Q_loss_MVAr, 4),
            "Qc_collector_MVAr": round(Qc_total_MVAr, 4), "loss_pct": round(loss_pct, 3),
            "V_min_pu": round(v_min_pu, 4), "V_max_pu": round(v_max_pu, 4),
            "max_v_dev_pct": round(max_v_dev_pct, 2), "max_loading_pct": round(max_loading_pct, 1),
            "Ic_cable_A": round(Ic_cable_A, 2), "Ic_submarine_A": round(Ic_submarine_A, 2), "Ic_ohl_A": round(Ic_ohl_A, 2), "Ic_total_A": round(Ic_total_A, 2),
            "P_loss_cable_kW": round(loss_cable_W * 1e-3, 2), "P_loss_submarine_kW": round(loss_submarine_W * 1e-3, 2), "P_loss_ohl_kW": round(loss_ohl_W * 1e-3, 2),
            "fault_check_mode": fault_check_mode, "branches": branch_results,
        },
        checks=checks, formula_trace=formula_trace, remediations=remediations, warnings=warnings,
        conclusion_vi=conclusion,
        downstream_exports={"Delta_P_MW": round(total_P_loss_MW, 4), "Delta_Q_MVAr": round(total_Q_loss_MVAr, 4), "Qc_collector_MVAr": round(Qc_total_MVAr, 4), "k_loss_pct": round(loss_pct, 3)},
    )


def sweep_m06(req: SweepRequest) -> SweepResponse:
    base = M06Input(**req.base_inputs)
    xs = [req.x_min + i * (req.x_max - req.x_min) / (req.steps - 1) for i in range(req.steps)]
    loss_vals, vmax_vals = [], []
    for x in xs:
        d = base.model_dump()
        d[req.param_x] = max(0.0, x)
        r = calculate_m06(M06Input(**d))
        loss_vals.append(r.outputs["loss_pct"])
        vmax_vals.append(r.outputs["max_v_dev_pct"])
    return SweepResponse(
        module_id="M06", chart_title=f"Tổn thất ΔP% & Độ lệch áp ΔU% theo {req.param_x}",
        x_label=req.param_x, y_label="Tỷ lệ (%)", x_values=[round(x, 3) for x in xs],
        series=[SweepSeries(name="Tổn thất ΔP (%)", unit="%", data=loss_vals, color="#2563eb"), SweepSeries(name="Độ lệch áp ΔU (%)", unit="%", data=vmax_vals, color="#10b981")],
        thresholds=[SweepThreshold(name="Mục tiêu tổn thất 2.5%", value=2.5, unit="%", color="#f59e0b"), SweepThreshold(name="Giới hạn TT 05 (±5%)", value=5.0, unit="%", color="#ef4444")],
    )
