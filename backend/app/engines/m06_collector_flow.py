"""
WB06 / M06 — Multi-Feeder Collector Network BFS Power Flow (Pi-Model) & Isolated Neutral Capacitive Current Check.
Uses backend/app/engines/wb06_feeder_bfs.py (`solve_wb06_network`) with:
  - Explicit m / km length_unit + auto_detect_meters=True guard (prevents BFS divergence & Ic explosion)
  - 100% multi-feeder & multi-branch coverage (supports both Excel leaf->sink and legacy sink->leaf entry)
  - Structured Excel-style SLD data (`sld_data`) with per-feeder chains & totals
  - Strict 2-4 decimal formatting (zero scientific notation / NaN / Infinity)
  - Preserves BUG-05 (alpha_Cu=0.00393, alpha_Al=0.00403) & BUG-06 (QCVN 26:2025/BCT Ic <= 10 A)
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.core.standards_db import QCVN_26_2025
from app.core.response_models import (
    CheckItem,
    FormulaStep,
    ModuleCalcResponse,
    RemediationTier,
    SweepRequest,
    SweepResponse,
    SweepSeries,
    SweepThreshold,
    safe_div,
)
from app.engines.wb06_feeder_bfs import solve_wb06_network


class CollectorBranch(BaseModel):
    branch_id: str
    from_node: str
    to_node: str
    line_type: Literal["cable", "submarine", "ohl"] = "cable"
    catalog_id: Optional[str] = None
    cable_name: Optional[str] = None
    material: Literal["Al", "Cu"] = "Al"
    length_km: float = Field(..., gt=0)
    R20_ohm_km: float = Field(..., gt=0)
    X_ohm_km: float = Field(..., ge=0)
    C0_uF_km: float = Field(..., ge=0)
    I_amp_A: float = Field(450.0, gt=0)
    P_gen_MW: float = Field(0.0, ge=0)
    Q_gen_MVAr: float = Field(0.0)
    cosphi: Optional[float] = Field(None, ge=0.5, le=1.0)


def default_collector_35kv_branches() -> List[CollectorBranch]:
    return [
        CollectorBranch(branch_id="C1_TBA_WTG1", from_node="TBA_35kV", to_node="WTG1", line_type="cable", cable_name="3x400 Al XLPE", material="Al", length_km=0.95, R20_ohm_km=0.0778, X_ohm_km=0.109, C0_uF_km=0.270, I_amp_A=470.0, P_gen_MW=5.5, Q_gen_MVAr=0.0),
        CollectorBranch(branch_id="C2_WTG1_WTG2", from_node="WTG1", to_node="WTG2", line_type="cable", cable_name="3x300 Al XLPE", material="Al", length_km=0.88, R20_ohm_km=0.1000, X_ohm_km=0.114, C0_uF_km=0.270, I_amp_A=415.0, P_gen_MW=5.5, Q_gen_MVAr=0.0),
        CollectorBranch(branch_id="OHL1_WTG2_WTG3", from_node="WTG2", to_node="WTG3", line_type="ohl", cable_name="ACSR-120/19", material="Al", length_km=4.10, R20_ohm_km=0.2440, X_ohm_km=0.376, C0_uF_km=0.0095, I_amp_A=380.0, P_gen_MW=5.5, Q_gen_MVAr=0.0),
        CollectorBranch(branch_id="OHL2_WTG3_WTG4", from_node="WTG3", to_node="WTG4", line_type="ohl", cable_name="ACSR-120/19", material="Al", length_km=3.47, R20_ohm_km=0.2440, X_ohm_km=0.376, C0_uF_km=0.0095, I_amp_A=380.0, P_gen_MW=5.5, Q_gen_MVAr=0.0),
    ]


class M06Input(BaseModel):
    route_type: Literal["onshore_cable", "submarine_cable", "overhead_line"] = Field("onshore_cable")
    Un_kV: float = Field(35.0, gt=0)
    U_slack_pu: float = Field(1.0, gt=0.8, le=1.15)
    f_Hz: float = Field(50.0, gt=0, le=60.0)
    T_op_cable_C: float = Field(90.0, ge=20.0, le=120.0)
    T_op_ohl_C: float = Field(70.0, ge=20.0, le=120.0)
    cosphi_default: float = Field(0.95, ge=0.5, le=1.0)
    length_unit: Literal["km", "m"] = Field("km")
    auto_detect_meters: bool = Field(True)
    neutral_mode: Literal["isolated", "petersen", "ngr", "solid"] = Field("isolated")
    Ik2E_kA: float = Field(8.47, ge=0)
    phase2_extra_Ic_A: float = Field(0.0, ge=0)
    power_scale: float = Field(1.0, ge=0.0, le=2.0)
    branches: List[CollectorBranch] = Field(default_factory=default_collector_35kv_branches)


_SINK_KEYWORDS = ("tba", "poc", "trạm", "tram", "substation", "slack", "cáp bờ", "cap bo", "bờ", "bo", "bus", "grid")


def _is_substation_like(name: str) -> bool:
    low = (name or "").strip().lower()
    return any(k in low for k in _SINK_KEYWORDS)


def _detect_root_to_leaf(branches: List[CollectorBranch]) -> bool:
    """
    Returns True if user entered edges in Root(TBA)->Leaf(WTG) direction (legacy convention),
    or False if user entered edges in Leaf(WTG)->Sink(TBA / cáp bờ) Excel generation direction.
    """
    if not branches:
        return False
    from_set = {(b.from_node or "").strip() for b in branches if (b.from_node or "").strip()}
    to_set = {(b.to_node or "").strip() for b in branches if (b.to_node or "").strip()}
    sources = from_set - to_set
    sinks = to_set - from_set

    sink_has_sub = any(_is_substation_like(n) for n in sinks)
    src_has_sub = any(_is_substation_like(n) for n in sources)

    if sink_has_sub and not src_has_sub:
        return False
    if src_has_sub and not sink_has_sub:
        return True
    # If single source fans out to multiple leaf sinks (root-to-leaf tree), flip it
    if len(sources) == 1 and len(sinks) > 1:
        return True
    # Default: Excel generation direction (from WTG -> to sink)
    return False


def _route_type_for_bfs(line_type: str) -> str:
    if line_type == "submarine":
        return "submarine"
    if line_type == "ohl":
        return "overhead_line"
    return "onshore_cable"


def _line_type_from_bfs(route_type: str) -> str:
    if route_type == "submarine":
        return "submarine"
    if route_type == "overhead_line":
        return "ohl"
    return "cable"


def calculate_m06(inp: M06Input) -> ModuleCalcResponse:
    root_to_leaf = _detect_root_to_leaf(inp.branches)

    # Convert CollectorBranch rows into solve_wb06_network segments
    bfs_segments: List[Dict[str, Any]] = []
    for br in inp.branches:
        fn = br.to_node.strip() if root_to_leaf else br.from_node.strip()
        tn = br.from_node.strip() if root_to_leaf else br.to_node.strip()
        p_mw = round(br.P_gen_MW * inp.power_scale, 6)
        # Preserve explicit Q_gen_MVAr when non-zero or when cosphi isn't overriding (for legacy unity-PF defaults)
        if br.cosphi is not None:
            q_explicit: Optional[float] = None
            pf_val = br.cosphi
        elif abs(br.Q_gen_MVAr) > 1e-9:
            q_explicit = round(br.Q_gen_MVAr * inp.power_scale, 6)
            pf_val = inp.cosphi_default
        else:
            # Use cosphi_default when non-unity and user didn't force Q=0 on legacy default
            q_explicit = 0.0 if root_to_leaf else None
            pf_val = 1.0 if root_to_leaf else inp.cosphi_default

        default_label = br.cable_name or br.catalog_id or (
            f"{br.material} XLPE (Biển)" if br.line_type == "submarine"
            else "ACSR (ĐZ không)" if br.line_type == "ohl"
            else f"{br.material} XLPE (Đất)"
        )
        seg_temp = inp.T_op_cable_C if br.line_type in ("cable", "submarine") else inp.T_op_ohl_C
        bfs_segments.append({
            "code": br.branch_id,
            "from_node": fn,
            "to_node": tn,
            "route_type": _route_type_for_bfs(br.line_type),
            "cable_name": default_label,
            "material": br.material,
            "length": br.length_km,
            "r20_ohm_km": br.R20_ohm_km,
            "x_ohm_km": br.X_ohm_km,
            "c0_uF_km": br.C0_uF_km,
            "i_cp_A": br.I_amp_A,
            "p_gen_mw": p_mw,
            "q_gen_mvar": q_explicit,
            "cosphi": pf_val,
            "temp_c": seg_temp,
        })

    bfs = solve_wb06_network(
        segments=bfs_segments,
        u_n_kv=inp.Un_kV,
        cosphi_default=inp.cosphi_default,
        temp_c=inp.T_op_cable_C,
        length_unit=inp.length_unit,
        auto_detect_meters=inp.auto_detect_meters,
        freq_hz=inp.f_Hz,
        u_slack_pu=inp.U_slack_pu,
    )

    segs_out: List[Dict[str, Any]] = bfs.get("segments", [])
    feeders: List[Dict[str, Any]] = bfs.get("feeders", [])
    summary: Dict[str, Any] = bfs.get("summary", {})
    warnings: List[str] = list(bfs.get("warnings", []))

    Ic_cable_A = 0.0
    Ic_submarine_A = 0.0
    Ic_ohl_A = 0.0
    loss_cable_kW = 0.0
    loss_submarine_kW = 0.0
    loss_ohl_kW = 0.0
    Qc_total_MVAr = 0.0
    omega = 2.0 * math.pi * inp.f_Hz
    U_base_V = inp.Un_kV * 1e3

    max_loading_pct = 0.0
    max_loading_branch = ""
    v_pu_list: List[float] = [inp.U_slack_pu]
    branch_results: List[Dict[str, Any]] = []

    for s in segs_out:
        ltype = _line_type_from_bfs(str(s.get("route_type", "onshore_cable")))
        ic_val = float(s.get("ic_A", 0.0))
        dp_kw = float(s.get("dp_kw", 0.0))
        dq_kvar = float(s.get("dq_kvar", 0.0))
        l_km = float(s.get("length_km", 0.0))
        c0_uf = float(s.get("c0_uF_km", 0.0))
        Qc_total_MVAr += omega * (c0_uf * 1e-6) * l_km * (U_base_V ** 2) * 1e-6

        if ltype == "cable":
            Ic_cable_A += ic_val
            loss_cable_kW += dp_kw
        elif ltype == "submarine":
            Ic_submarine_A += ic_val
            loss_submarine_kW += dp_kw
        else:
            Ic_ohl_A += ic_val
            loss_ohl_kW += dp_kw

        load_pct = float(s.get("loading_pct", 0.0))
        if load_pct >= max_loading_pct:
            max_loading_pct = load_pct
            max_loading_branch = str(s.get("code", ""))

        v_ch_pu = float(s.get("u_child_pu", 1.0))
        v_pu_list.append(v_ch_pu)
        du_node_pct = round(abs(v_ch_pu - inp.U_slack_pu) * 100.0, 3)

        branch_results.append({
            "branch_id": str(s.get("code", "")),
            "from_node": str(s.get("from_node", "")),
            "to_node": str(s.get("to_node", "")),
            "line_type": ltype,
            "cable_name": str(s.get("cable_name", "")),
            "length_km": round(l_km, 3),
            "length_m": round(float(s.get("length_m", l_km * 1000.0)), 1),
            "I_A": round(float(s.get("i_load_A", 0.0)), 2),
            "I_amp_A": round(float(s.get("i_cp_A", 0.0)), 1),
            "loading_pct": round(load_pct, 2),
            "P_loss_kW": round(dp_kw, 2),
            "Q_loss_kVAr": round(dq_kvar, 2),
            "V_to_pu": round(v_ch_pu, 4),
            "dU_seg_pct": round(float(s.get("du_pct", 0.0)), 4),
            "dU_pct": du_node_pct,
            "Ic_A": round(ic_val, 3),
            "status": str(s.get("status", "PASS")),
        })

    total_P_gen_MW = float(summary.get("total_p_gen_mw", 0.0))
    total_P_loss_kW = float(summary.get("total_dp_kw", 0.0))
    total_P_loss_MW = total_P_loss_kW / 1000.0
    total_Q_loss_kVAr = float(summary.get("total_dq_kvar", 0.0))
    total_Q_loss_MVAr = total_Q_loss_kVAr / 1000.0
    loss_pct = float(summary.get("total_dp_pct", 0.0))

    v_max_pu = max(v_pu_list) if v_pu_list else 1.0
    v_min_pu = min(v_pu_list) if v_pu_list else 1.0
    max_v_dev_pct = max(abs(v_max_pu - 1.0), abs(1.0 - v_min_pu)) * 100.0

    Ic_total_A = Ic_cable_A + Ic_submarine_A + Ic_ohl_A + inp.phase2_extra_Ic_A
    ic_limit_A = QCVN_26_2025["isolated_35kv_ic_limit_A"]
    ic_exceeded = (inp.neutral_mode == "isolated") and (Ic_total_A > ic_limit_A)
    fault_check_mode = (
        "Chạm đất kép Ik2E (Lưới trung tính cách ly)"
        if inp.neutral_mode == "isolated"
        else "Ngắn mạch 1 pha chạm đất"
    )

    if ic_exceeded:
        warnings.append(
            f"CẢNH BÁO ĐỎ QCVN 26:2025/BCT: Dòng điện dung chạm đất Ic = {Ic_total_A:.2f} A > 10 A trong lưới {inp.Un_kV:g} kV trung tính cách ly! Bắt buộc lắp cuộn Petersen / NGR."
        )

    neutral_lbl = {
        "isolated": f"cách ly {inp.Un_kV:g} kV",
        "petersen": "Cuộn Petersen",
        "ngr": "Điện trở NGR",
        "solid": "Nối đất trực tiếp",
    }.get(inp.neutral_mode, inp.neutral_mode)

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
        CheckItem(
            code="WB06-VOLT",
            name="Độ lệch điện áp nút lớn nhất ΔU%",
            value=round(max_v_dev_pct, 3),
            limit=5.0,
            unit="%",
            utilization_pct=round(safe_div(max_v_dev_pct, 5.0) * 100.0, 1),
            status="PASS" if max_v_dev_pct <= 5.0 else "FAIL",
            standard="TT 05/2025/TT-BCT (±5%)",
            message=f"V_min={v_min_pu:.4f} pu, V_max={v_max_pu:.4f} pu ({len(feeders)} tuyến / {len(branch_results)} đoạn).",
        ),
        CheckItem(
            code="WB06-LOSS",
            name="Tổn thất công suất tác dụng mạng thu gom ΔP%",
            value=round(loss_pct, 3),
            limit=2.5,
            unit="%",
            utilization_pct=round(safe_div(loss_pct, 2.5) * 100.0, 1),
            status="PASS" if loss_pct <= 2.5 else "WARN",
            standard="TT 05/2025 (Fix BUG-05 BFS Π-Model)",
            message=f"ΔP = {total_P_loss_kW:.2f} kW / {total_P_gen_MW:.2f} MW = {loss_pct:.3f}%.",
        ),
        CheckItem(
            code="WB06-LOAD",
            name="Hệ số mang tải nhánh cáp cao nhất",
            value=round(max_loading_pct, 2),
            limit=100.0,
            unit="%",
            utilization_pct=round(max_loading_pct, 1),
            status="PASS" if max_loading_pct <= 100.0 else "FAIL",
            standard="IEC 60287",
            message=f"Nhánh tải cao nhất: {max_loading_branch} ({max_loading_pct:.2f}%).",
        ),
    ]

    remediations: List[RemediationTier] = []
    if any(c.status == "FAIL" for c in checks):
        remediations = [
            RemediationTier(
                level=1,
                title="Điều chỉnh nấc OLTC thanh cái về 0.99 pu",
                description="Hạ điện áp thanh cái TBA để giữ điện áp các nút tuabin trong dải ±5%.",
                action_params={"U_slack_pu": 0.99},
            ),
            RemediationTier(
                level=2,
                title="Chuyển chế độ trung tính sang cuộn Petersen / NGR",
                description=f"Vì Ic = {Ic_total_A:.2f} A > 10 A, bắt buộc lắp cuộn dập hồ quang Petersen hoặc điện trở NGR theo QCVN 26:2025.",
                action_params={"neutral_mode": "petersen"},
            ),
            RemediationTier(
                level=3,
                title="Tách phân đoạn thanh cái GĐ1/GĐ2 hoặc nâng tiết diện cáp gốc",
                description="Giảm tổng chiều dài cáp đấu chung thanh cái và giảm tổn thất ΔP%.",
                action_params={"neutral_mode": "ngr"},
            ),
        ]

    formula_trace = [
        FormulaStep(
            step="1. Trào lưu BFS đa tuyến mô hình Π & hiệu chỉnh nhiệt độ chuẩn (Fix BUG-05)",
            latex=r"R(T_{\text{op}}) = R_{20}[1+\alpha_{20}(T_{\text{op}}-20)], \quad \alpha_{\text{Al}}=0.00403, \ \alpha_{\text{Cu}}=0.00393",
            substituted=rf"\Delta P = {total_P_loss_kW:.2f}\text{{ kW}} ({loss_pct:.3f}\%), \ V_{{\max}} = {v_max_pu:.4f}\text{{ pu}}",
            result=f"ΔP = {loss_pct:.3f}%, ΔU_max = {max_v_dev_pct:.3f}%",
            standard="BFS Π-Model / TT 05/2025",
        ),
        FormulaStep(
            step=f"2. Dòng điện dung chạm đất {inp.Un_kV:g} kV trung tính cách ly (Fix BUG-06)",
            latex=r"I_c = \sum 3\omega C_0 U_{\text{ph}} L \le 10\ \text{A}",
            substituted=rf"I_c = {Ic_cable_A:.2f}\text{{ A (đất)}} + {Ic_submarine_A:.2f}\text{{ A (biển)}} + {Ic_ohl_A:.2f}\text{{ A (ĐZ)}} + {inp.phase2_extra_Ic_A:.2f}\text{{ A (GĐ2)}}",
            result=f"{Ic_total_A:.2f} A ({'VƯỢT 10 A' if ic_exceeded else 'ĐẠT'})",
            standard="QCVN 26:2025/BCT",
        ),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = (
        "FAIL" if any(c.status == "FAIL" for c in checks)
        else ("WARN" if any(c.status == "WARN" for c in checks) else "PASS")
    )
    conclusion = (
        f"Mạng thu gom ({len(feeders)} tuyến / {len(branch_results)} đoạn): Tổn thất ΔP = {total_P_loss_kW:.2f} kW ({loss_pct:.3f}%), "
        f"độ lệch áp ΔU_max = {max_v_dev_pct:.3f}%, tổng dòng điện dung chạm đất Ic = {Ic_total_A:.2f} A. "
        + (
            "KẾT LUẬN: KHÔNG ĐẠT — dòng Ic vượt quá 10 A cho lưới trung tính cách ly theo QCVN 26:2025/BCT, cần lắp cuộn Petersen hoặc NGR."
            if ic_exceeded
            else (
                "KẾT LUẬN: ĐẠT yêu cầu trào lưu, tổn thất và chế độ trung tính."
                if overall != "FAIL"
                else "KẾT LUẬN: CÓ NHÁNH QUÁ TẢI HOẶC LỆCH ÁP > 5%."
            )
        )
    )

    sld_summary = {
        "total_ic_A": round(Ic_total_A, 2),
        "max_du_pct": round(max_v_dev_pct, 3),
        "total_dp_kw": round(total_P_loss_kW, 2),
        "total_dq_kvar": round(total_Q_loss_kVAr, 2),
        "total_dp_pct": round(loss_pct, 3),
        "segment_count": len(branch_results),
        "feeder_count": len(feeders),
    }

    return ModuleCalcResponse(
        module_id="M06",
        wb_id="WB06",
        module_name="Tổn thất Điện áp, Công suất & Trung tính 35 kV",
        overall_status=overall,
        outputs={
            "total_P_gen_MW": round(total_P_gen_MW, 3),
            "total_P_loss_MW": round(total_P_loss_MW, 4),
            "total_P_loss_kW": round(total_P_loss_kW, 2),
            "total_Q_loss_MVAr": round(total_Q_loss_MVAr, 4),
            "total_Q_loss_kVAr": round(total_Q_loss_kVAr, 2),
            "Qc_collector_MVAr": round(Qc_total_MVAr, 4),
            "loss_pct": round(loss_pct, 3),
            "V_min_pu": round(v_min_pu, 4),
            "V_max_pu": round(v_max_pu, 4),
            "max_v_dev_pct": round(max_v_dev_pct, 3),
            "max_loading_pct": round(max_loading_pct, 2),
            "Ic_cable_A": round(Ic_cable_A, 2),
            "Ic_submarine_A": round(Ic_submarine_A, 2),
            "Ic_ohl_A": round(Ic_ohl_A, 2),
            "Ic_total_A": round(Ic_total_A, 2),
            "P_loss_cable_kW": round(loss_cable_kW, 2),
            "P_loss_submarine_kW": round(loss_submarine_kW, 2),
            "P_loss_ohl_kW": round(loss_ohl_kW, 2),
            "fault_check_mode": fault_check_mode,
            "length_unit": inp.length_unit,
            "converged": bool(bfs.get("converged", True)),
            "branches": branch_results,
            "feeders": feeders,
            "sld_data": {
                "u_n_kv": inp.Un_kV,
                "feeders": feeders,
                "summary": sld_summary,
            },
        },
        checks=checks,
        formula_trace=formula_trace,
        remediations=remediations,
        warnings=warnings,
        conclusion_vi=conclusion,
        downstream_exports={
            "Delta_P_MW": round(total_P_loss_MW, 4),
            "Delta_Q_MVAr": round(total_Q_loss_MVAr, 4),
            "Qc_collector_MVAr": round(Qc_total_MVAr, 4),
            "k_loss_pct": round(loss_pct, 3),
        },
    )


def sweep_m06(req: SweepRequest) -> SweepResponse:
    base = M06Input(**req.base_inputs)
    xs = [req.x_min + i * (req.x_max - req.x_min) / (req.steps - 1) for i in range(req.steps)]
    loss_vals, vmax_vals = [], []
    for x in xs:
        d = base.model_dump()
        d[req.param_x] = max(0.0, x)
        r = calculate_m06(M06Input(**d))
        loss_vals.append(round(float(r.outputs["loss_pct"]), 3))
        vmax_vals.append(round(float(r.outputs["max_v_dev_pct"]), 3))
    return SweepResponse(
        module_id="M06",
        chart_title=f"Tổn thất ΔP% & Độ lệch áp ΔU% theo {req.param_x}",
        x_label=req.param_x,
        y_label="Tỷ lệ (%)",
        x_values=[round(x, 3) for x in xs],
        series=[
            SweepSeries(name="Tổn thất ΔP (%)", unit="%", data=loss_vals, color="#2563eb"),
            SweepSeries(name="Độ lệch áp ΔU (%)", unit="%", data=vmax_vals, color="#10b981"),
        ],
        thresholds=[
            SweepThreshold(name="Mục tiêu tổn thất 2.5%", value=2.5, unit="%", color="#f59e0b"),
            SweepThreshold(name="Giới hạn TT 05 (±5%)", value=5.0, unit="%", color="#ef4444"),
        ],
    )
