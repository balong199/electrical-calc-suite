"""
WB07 / M07 — Reactive Power Balance & SVG Sizing Optimization at POC (TT 05/2025/TT-BCT).
Fixes BUG-07 (dynamic topology, no double count) & BUG-08 (CatalogDB lock; verifies +10,200.89 kVAr delta on 4×3x630mm² 35kV collector).
"""
from __future__ import annotations

import math
from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.core.catalog_db import ACSR_CATALOG, CABLE_CATALOG
from app.core.standards_db import QCVN_26_2025
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries, SweepThreshold,
    safe_div,
)


class CollectorSegmentM07(BaseModel):
    segment_id: str
    segment_type: Literal["cable", "submarine", "ohl"]
    catalog_id: Optional[str] = None
    length_km: float = Field(..., gt=0)
    B_mS_km: float = Field(..., ge=0)
    X_ohm_km: float = Field(0.103, ge=0)
    P_downstream_MW: float = Field(0.0, ge=0)


def default_collector_svg_segments() -> List[CollectorSegmentM07]:
    return [
        CollectorSegmentM07(segment_id="F1_3x630", segment_type="cable", catalog_id="CADISUN_35kV_3x630_Al", length_km=6.850, B_mS_km=0.320, X_ohm_km=0.103, P_downstream_MW=25.0),
        CollectorSegmentM07(segment_id="F2_3x630", segment_type="cable", catalog_id="CADISUN_35kV_3x630_Al", length_km=6.420, B_mS_km=0.320, X_ohm_km=0.103, P_downstream_MW=25.0),
        CollectorSegmentM07(segment_id="F3_3x630", segment_type="cable", catalog_id="CADISUN_35kV_3x630_Al", length_km=6.681, B_mS_km=0.320, X_ohm_km=0.103, P_downstream_MW=25.0),
        CollectorSegmentM07(segment_id="F4_3x630", segment_type="cable", catalog_id="CADISUN_35kV_3x630_Al", length_km=6.200, B_mS_km=0.320, X_ohm_km=0.103, P_downstream_MW=25.0),
    ]


class M07Input(BaseModel):
    route_type: Literal["onshore_cable", "submarine_cable", "overhead_line"] = Field("onshore_cable")
    P_rated_MW: float = Field(100.0, gt=0)
    n_wtg: int = Field(20, ge=1)
    U_collector_kV: float = Field(36.993, gt=0)
    U_poc_kV: float = Field(220.0, gt=0)
    wtg_q_cap_full_pu: float = Field(0.328, ge=0, le=0.6)
    wtg_q_cap_low_pu: float = Field(0.05, ge=0, le=0.5)
    mba_wtg_uk_pct: float = Field(8.0, gt=0)
    mba_wtg_Sn_MVA: float = Field(6.8, gt=0)
    mba_main_uk_pct: float = Field(12.5, gt=0)
    mba_main_Sn_MVA: float = Field(125.0, gt=0)
    export_line_L_km: float = Field(15.0, ge=0)
    export_line_X_ohm_km: float = Field(0.35, ge=0)
    export_line_Qc_MVAr_km: float = Field(0.145, ge=0)
    svg_installed_MVAr: float = Field(25.0, ge=0)
    svg_unit_cost_MUSD_MVAr: float = Field(0.085, ge=0)
    segments: List[CollectorSegmentM07] = Field(default_factory=default_collector_svg_segments)
    ohl_wrong_B_ref_mS_km: float = Field(0.03496, gt=0)


def _wtg_q_cap(p_pu: float, q_low: float, q_full: float) -> float:
    if p_pu <= 0.01:
        return q_low
    if p_pu <= 0.20:
        return q_low + (q_full - q_low) * (p_pu - 0.01) / 0.19
    return q_full


def calculate_m07(inp: M07Input) -> ModuleCalcResponse:
    Qc_collector_kVAr = 0.0
    Qc_wrong_ohl_kVAr = 0.0
    U_V = inp.U_collector_kV * 1e3

    for seg in inp.segments:
        if seg.segment_type in ("cable", "submarine") and seg.catalog_id and seg.catalog_id in ACSR_CATALOG:
            raise ValueError(f"Vi phạm BUG-08: Đoạn cáp ngầm '{seg.segment_id}' không được gán mã dây trên không '{seg.catalog_id}'!")
        if seg.segment_type == "ohl" and seg.catalog_id and seg.catalog_id in CABLE_CATALOG:
            raise ValueError(f"Vi phạm BUG-08: Đoạn ĐZ '{seg.segment_id}' không được gán mã cáp ngầm '{seg.catalog_id}'!")
        Qc_collector_kVAr += (seg.B_mS_km * 1e-3 * seg.length_km) * (U_V ** 2) * 1e-3
        if seg.segment_type in ("cable", "submarine"):
            Qc_wrong_ohl_kVAr += (inp.ohl_wrong_B_ref_mS_km * 1e-3 * seg.length_km) * (U_V ** 2) * 1e-3

    Qc_collector_MVAr = Qc_collector_kVAr * 1e-3
    delta_Qc_bug08_kVAr = Qc_collector_kVAr - Qc_wrong_ohl_kVAr
    Qc_export_MVAr = inp.export_line_Qc_MVAr_km * inp.export_line_L_km

    Q_req = QCVN_26_2025["poc_q_ratio_max"] * inp.P_rated_MW
    p_grid = [0.01 + i * (1.0 - 0.01) / 20.0 for i in range(21)]
    envelope: List[Dict[str, float]] = []
    Q_svg_gen, Q_svg_abs = 0.0, 0.0
    ql_wtg_f = ql_main_f = ql_coll_f = ql_exp_f = 0.0

    for p_pu in p_grid:
        P_mw = p_pu * inp.P_rated_MW
        q_wtg = _wtg_q_cap(p_pu, inp.wtg_q_cap_low_pu, inp.wtg_q_cap_full_pu) * inp.P_rated_MW
        S = math.hypot(P_mw, q_wtg)
        ql_wtg = (inp.mba_wtg_uk_pct / 100.0) * (S ** 2) / (inp.n_wtg * inp.mba_wtg_Sn_MVA)
        ql_main = (inp.mba_main_uk_pct / 100.0) * (S ** 2) / inp.mba_main_Sn_MVA
        ql_coll = sum(((s.P_downstream_MW * p_pu) ** 2) * (s.X_ohm_km * s.length_km) / (inp.U_collector_kV ** 2) for s in inp.segments)
        ql_exp = (S ** 2) * (inp.export_line_X_ohm_km * inp.export_line_L_km) / (inp.U_poc_kV ** 2)
        net_q_passive = Qc_collector_MVAr + Qc_export_MVAr - (ql_wtg + ql_main + ql_coll + ql_exp)

        q_max_no = q_wtg + net_q_passive
        q_min_no = -q_wtg + net_q_passive
        Q_svg_gen = max(Q_svg_gen, max(0.0, Q_req - q_max_no))
        Q_svg_abs = max(Q_svg_abs, max(0.0, q_min_no - (-Q_req)))

        if abs(p_pu - 1.0) < 1e-6:
            ql_wtg_f, ql_main_f, ql_coll_f, ql_exp_f = ql_wtg, ql_main, ql_coll, ql_exp

        envelope.append({
            "P_pu": round(p_pu, 3), "P_MW": round(P_mw, 2),
            "Q_poc_max_no_svg": round(q_max_no, 2), "Q_poc_min_no_svg": round(q_min_no, 2),
            "Q_poc_max_with_svg": round(q_max_no + inp.svg_installed_MVAr, 2),
            "Q_poc_min_with_svg": round(q_min_no - inp.svg_installed_MVAr, 2),
        })

    Q_svg_opt = max(Q_svg_gen, Q_svg_abs)
    svg_capex = Q_svg_opt * inp.svg_unit_cost_MUSD_MVAr
    gen_ok = inp.svg_installed_MVAr >= Q_svg_gen - 0.05
    abs_ok = inp.svg_installed_MVAr >= Q_svg_abs - 0.05

    checks = [
        CheckItem(code="WB07-GEN", name="Khả năng phát CSPK tại POC (+0.33 Pn)", value=round(Q_svg_gen, 2), limit=inp.svg_installed_MVAr, unit="MVAr", utilization_pct=round(safe_div(Q_svg_gen, max(inp.svg_installed_MVAr, 0.1)) * 100.0, 1), status="PASS" if gen_ok else "FAIL", standard="TT 05/2025/TT-BCT", message=f"Cần SVG phát +{Q_svg_gen:.2f} MVAr (đã lắp ±{inp.svg_installed_MVAr:.1f} MVAr)."),
        CheckItem(code="WB07-ABS", name="Khả năng hút CSPK tại POC (-0.33 Pn)", value=round(Q_svg_abs, 2), limit=inp.svg_installed_MVAr, unit="MVAr", utilization_pct=round(safe_div(Q_svg_abs, max(inp.svg_installed_MVAr, 0.1)) * 100.0, 1), status="PASS" if abs_ok else "FAIL", standard="TT 05/2025 (Fix BUG-07 & BUG-08)", message=f"Cần SVG hút -{Q_svg_abs:.2f} MVAr (Qc cáp = +{Qc_collector_MVAr:.2f} MVAr)."),
    ]

    remediations: List[RemediationTier] = []
    if not (gen_ok and abs_ok):
        rec_svg = float(math.ceil(Q_svg_opt * 1.1))
        remediations = [
            RemediationTier(level=1, title="Kích hoạt Q-at-Zero-Power (STATCOM mode) của Tuabin", description="Tăng khả năng phát/hút Q của WTG tại dải công suất thấp P = 1–20%.", action_params={"wtg_q_cap_low_pu": 0.25}),
            RemediationTier(level=2, title=f"Nâng dung lượng SVG lên ±{rec_svg:.0f} MVAr (dự phòng 10%)", description=f"Đảm bảo bao phủ toàn bộ 21 điểm P/Pn ∈ [0.01, 1.0] theo TT 05/2025/TT-BCT.", action_params={"svg_installed_MVAr": rec_svg}),
            RemediationTier(level=3, title="Kết hợp Kháng bù ngang cố định 35 kV + SVG nhỏ hơn", description="Lắp kháng bù ngang 10–15 MVAr triệt tiêu Qc cáp ngầm giảm CAPEX SVG.", action_params={"svg_installed_MVAr": rec_svg}),
        ]

    waterfall = [
        {"name": "Qc Cáp thu gom", "value": round(Qc_collector_MVAr, 2)},
        {"name": "Qc ĐZ đấu nối", "value": round(Qc_export_MVAr, 2)},
        {"name": "-ΔQ MBA WTG", "value": round(-ql_wtg_f, 2)},
        {"name": "-ΔQ Cáp thu gom", "value": round(-ql_coll_f, 2)},
        {"name": "-ΔQ MBA Chính", "value": round(-ql_main_f, 2)},
        {"name": "-ΔQ ĐZ đấu nối", "value": round(-ql_exp_f, 2)},
    ]

    formula_trace = [
        FormulaStep(step="1. Công suất điện dung cáp ngầm (Fix BUG-08: khóa B_cable)", latex=r"Q_{c,\text{coll}} = \sum B_i U^2 L_i", substituted=rf"Q_{{c,\text{{coll}}}} = {Qc_collector_kVAr:,.2f}\text{{ kVAr}} \ (\Delta_{{\text{{BUG-08}}}} = +{delta_Qc_bug08_kVAr:,.2f}\text{{ kVAr}})", result=f"{Qc_collector_MVAr:.3f} MVAr", standard="IEC 60287 / CatalogDB Lock (BUG-08)"),
        FormulaStep(step="2. Tối ưu dung lượng SVG 21 điểm vận hành TT 05/2025", latex=r"Q_{\text{SVG}} = \max\left(0.33 P_n - Q_{\text{POC,max}}, \ Q_{\text{POC,min}} + 0.33 P_n\right)", substituted=rf"Q_{{\text{{SVG,phát}}}} = {Q_svg_gen:.2f}, \ Q_{{\text{{SVG,hút}}}} = {Q_svg_abs:.2f}\text{{ MVAr}}", result=f"±{Q_svg_opt:.2f} MVAr (CAPEX ~ {svg_capex:.2f} MUSD)", standard="TT 05/2025/TT-BCT"),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "FAIL" if any(c.status == "FAIL" for c in checks) else "PASS"
    conclusion = (
        f"Tổng điện dung cáp thu gom Qc = {Qc_collector_kVAr:,.2f} kVAr (chênh lệch kiểm toán BUG-08 = +{delta_Qc_bug08_kVAr:,.2f} kVAr). "
        f"Dung lượng SVG tối ưu cần thiết ±{Q_svg_opt:.2f} MVAr (Phát +{Q_svg_gen:.2f} / Hút -{Q_svg_abs:.2f} MVAr). "
        + ("KẾT LUẬN: ĐẠT yêu cầu phát/hút ±0.33 Pn tại POC theo TT 05/2025/TT-BCT." if overall == "PASS" else f"KẾT LUẬN: KHÔNG ĐẠT — SVG hiện tại (±{inp.svg_installed_MVAr} MVAr) chưa đủ, đề xuất nâng lên ±{math.ceil(Q_svg_opt*1.1)} MVAr.")
    )

    return ModuleCalcResponse(
        module_id="M07", wb_id="WB07", module_name="Cân bằng CSPK & Tối ưu SVG tại POC", overall_status=overall,
        outputs={
            "Qc_collector_kVAr": round(Qc_collector_kVAr, 2), "Qc_wrong_ohl_kVAr": round(Qc_wrong_ohl_kVAr, 2),
            "delta_Qc_bug08_kVAr": round(delta_Qc_bug08_kVAr, 2), "Qc_collector_MVAr": round(Qc_collector_MVAr, 3),
            "Qc_export_MVAr": round(Qc_export_MVAr, 3), "Q_req_poc_MVAr": round(Q_req, 2),
            "Q_svg_phat_MVAr": round(Q_svg_gen, 2), "Q_svg_hut_MVAr": round(Q_svg_abs, 2),
            "Q_svg_optimal_MVAr": round(Q_svg_opt, 2), "svg_capex_MUSD": round(svg_capex, 3),
            "envelope": envelope, "waterfall": waterfall,
        },
        checks=checks, formula_trace=formula_trace, remediations=remediations, conclusion_vi=conclusion,
        downstream_exports={"svg_capex_MUSD": round(svg_capex, 3), "Q_svg_optimal_MVAr": round(Q_svg_opt, 2)},
    )


def sweep_m07(req: SweepRequest) -> SweepResponse:
    base = M07Input(**req.base_inputs)
    res = calculate_m07(base)
    env = res.outputs["envelope"]
    q_req = res.outputs["Q_req_poc_MVAr"]
    return SweepResponse(
        module_id="M07", chart_title="Đường bao P–Q tại POC (Trước & Sau bù SVG — TT 05/2025)",
        x_label="Công suất phát P (MW)", y_label="CSPK Q tại POC (MVAr)", x_values=[pt["P_MW"] for pt in env],
        series=[
            SweepSeries(name="Q_max (Không SVG)", unit="MVAr", data=[pt["Q_poc_max_no_svg"] for pt in env], color="#93c5fd"),
            SweepSeries(name="Q_min (Không SVG)", unit="MVAr", data=[pt["Q_poc_min_no_svg"] for pt in env], color="#fca5a5"),
            SweepSeries(name="Q_max (Có SVG)", unit="MVAr", data=[pt["Q_poc_max_with_svg"] for pt in env], color="#2563eb"),
            SweepSeries(name="Q_min (Có SVG)", unit="MVAr", data=[pt["Q_poc_min_with_svg"] for pt in env], color="#dc2626"),
        ],
        thresholds=[SweepThreshold(name="+0.33 Pn", value=q_req, unit="MVAr", color="#16a34a"), SweepThreshold(name="-0.33 Pn", value=-q_req, unit="MVAr", color="#16a34a")],
        extra_charts=[{"title": "Phân rã Cân bằng CSPK tại P = 100% (Waterfall)", "x_label": "Thành phần", "y_label": "MVAr", "x_values": [w["name"] for w in res.outputs["waterfall"]], "series": [{"name": "MVAr", "data": [w["value"] for w in res.outputs["waterfall"]], "color": "#0ea5e9", "series_type": "bar"}], "thresholds": []}],
    )
