"""
WB04 / M04 — Induced Sheath Voltage & SVL Selection (IEEE Std 575-2014, IEC 60099-4, QCVN 26:2025).
Fixes BUG-02: exact 2e-4 H/km (= mu_0 / (2*pi) * 1000).
"""
from __future__ import annotations

import math
from typing import List, Literal
from pydantic import BaseModel, Field, model_validator

from app.core.standards_db import MU_0
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries, SweepThreshold,
    safe_div, safe_log, safe_sqrt,
)


class M04Input(BaseModel):
    Un_kV: float = Field(500.0, gt=0)
    f_Hz: float = Field(50.0, gt=0, le=60.0)
    bonding_scheme: Literal["single_point", "cross_bonded", "both_ends"] = Field("cross_bonded")
    formation: Literal["flat", "trefoil"] = Field("flat")
    L_sec_km: float = Field(0.45, gt=0, le=20.0)
    S_phase_mm: float = Field(400.0, gt=10.0)
    r_sheath_mean_mm: float = Field(61.5, gt=2.0)
    I_load_A: float = Field(1414.0, ge=0)
    Isc_1p_kA: float = Field(17.97, ge=0)
    k_screen_factor: float = Field(1.0, gt=0.1, le=1.0)
    rho_soil_ohm_m: float = Field(100.0, gt=0)
    limit_normal_V: float = Field(100.0, gt=0)
    svl_Ur_kV: float = Field(10.0, gt=0)
    svl_Uc_kV: float = Field(8.0, gt=0)
    svl_Utov_5s_kV: float = Field(10.35, gt=0)
    svl_Upl_kV: float = Field(26.0, gt=0)
    jacket_BIL_kV: float = Field(37.5, gt=0)

    @model_validator(mode="after")
    def validate_geometry(self) -> "M04Input":
        if self.S_phase_mm <= 2.0 * self.r_sheath_mean_mm:
            raise ValueError(f"Khoảng cách tim pha S ({self.S_phase_mm} mm) phải lớn hơn đường kính vỏ kim loại ({2*self.r_sheath_mean_mm} mm).")
        return self


def calculate_m04(inp: M04Input) -> ModuleCalcResponse:
    omega = 2.0 * math.pi * inp.f_Hz
    L_sec_m = inp.L_sec_km * 1e3
    S_m, r_s_m = inp.S_phase_mm * 1e-3, inp.r_sheath_mean_mm * 1e-3
    k_mu_H_m = MU_0 / (2.0 * math.pi)  # BUG-02 FIX: 2e-7 H/m = 2e-4 H/km

    if inp.formation == "trefoil":
        Xm_norm_ohm_m = omega * k_mu_H_m * safe_log(S_m / r_s_m, 0.0)
        E_s_norm_V = inp.I_load_A * Xm_norm_ohm_m * L_sec_m
        E_s_center_V = E_s_norm_V
    else:
        g_outer = safe_sqrt(safe_log((math.sqrt(2.0) * S_m) / r_s_m, 0.0) ** 2 + ((math.sqrt(3.0) / 2.0) * math.log(2.0)) ** 2)
        Xm_norm_ohm_m = omega * k_mu_H_m * g_outer
        E_s_norm_V = inp.I_load_A * Xm_norm_ohm_m * L_sec_m
        E_s_center_V = inp.I_load_A * omega * k_mu_H_m * safe_log(S_m / r_s_m, 0.0) * L_sec_m

    E_s_norm_eff_V = 0.0 if inp.bonding_scheme == "both_ends" else E_s_norm_V
    De_m = 658.5 * safe_sqrt(safe_div(inp.rho_soil_ohm_m, inp.f_Hz, 1.0))
    Xm_fault_ohm_m = omega * k_mu_H_m * safe_log(De_m / r_s_m, 1.0)
    E_s_fault_kV = (inp.Isc_1p_kA * 1e3) * inp.k_screen_factor * Xm_fault_ohm_m * L_sec_m * 1e-3
    svl_margin = safe_div(inp.jacket_BIL_kV, inp.svl_Upl_kV, 0.0)

    checks = [
        CheckItem(code="WB04-NORM", name="Điện áp cảm ứng vỏ bình thường E_s,norm", value=round(E_s_norm_eff_V, 2), limit=inp.limit_normal_V, unit="V", utilization_pct=round(safe_div(E_s_norm_eff_V, inp.limit_normal_V) * 100.0, 1), status="PASS" if E_s_norm_eff_V <= inp.limit_normal_V else "FAIL", standard="IEEE Std 575-2014 / QCVN 26:2025", message=f"E_s,norm = {E_s_norm_eff_V:.2f} V (pha giữa {E_s_center_V:.2f} V) vs giới hạn {inp.limit_normal_V:.0f} V."),
        CheckItem(code="WB04-FAULT", name="Điện áp vỏ khi sự cố 1 pha E_s,fault vs SVL U_TOV", value=round(E_s_fault_kV, 3), limit=inp.svl_Utov_5s_kV, unit="kV", utilization_pct=round(safe_div(E_s_fault_kV, inp.svl_Utov_5s_kV) * 100.0, 1), status="PASS" if E_s_fault_kV <= inp.svl_Utov_5s_kV else "FAIL", standard="IEEE Std 575 / IEC 60099-4", message=f"E_s,fault = {E_s_fault_kV:.2f} kV (De = {De_m:.1f} m) vs SVL U_TOV = {inp.svl_Utov_5s_kV:.2f} kV."),
        CheckItem(code="WB04-BIL", name="Hệ số dự trữ bảo vệ vỏ HDPE (BIL / Upl)", value=round(svl_margin, 2), limit=1.25, unit="pu", utilization_pct=round(safe_div(1.25, svl_margin, 9.99) * 100.0, 1), status="PASS" if svl_margin >= 1.25 else "FAIL", standard="IEC 60099-4", message=f"BIL / Upl = {svl_margin:.2f} (yêu cầu ≥ 1.25)."),
    ]

    remediations: List[RemediationTier] = []
    if any(c.status == "FAIL" for c in checks):
        remediations = [
            RemediationTier(level=1, title="Rút ngắn chiều dài phân đoạn L_sec hoặc chuyển Trefoil", description="Giảm L_sec bằng thêm hộp Link Box hoặc xếp cáp tam giác giảm hỗ cảm.", action_params={"L_sec_km": round(max(0.15, inp.L_sec_km * 0.75), 2), "formation": "trefoil"}),
            RemediationTier(level=2, title="Bổ sung dây đồng tiếp địa song song ECC (k_r = 0.70)", description="Lắp dây ECC chạy dọc mương cáp giảm 30% điện áp cảm ứng sự cố.", action_params={"k_screen_factor": 0.7}),
            RemediationTier(level=3, title="Nâng cấp SVL có U_TOV cao hơn hoặc chuyển Cross-Bonding", description="Chọn SVL phù hợp nhưng vẫn giữ BIL_jacket / Upl ≥ 1.25.", action_params={"svl_Utov_5s_kV": round(max(inp.svl_Utov_5s_kV, E_s_fault_kV * 1.15), 2)}),
        ]

    formula_trace = [
        FormulaStep(step="1. Hằng số hỗ cảm chuẩn IEEE 575 (Fix BUG-02)", latex=r"k_\mu = \frac{\mu_0}{2\pi}\cdot 1000 = 2\times 10^{-4}\ \text{H/km}", substituted=rf"\omega k_\mu = {omega*k_mu_H_m*1e3:.5f}\ \Omega/\text{{km}}, \ X_m = {Xm_norm_ohm_m*1e3:.4f}\ \Omega/\text{{km}}", result=f"Xm = {Xm_norm_ohm_m*1e3:.4f} Ω/km", standard="IEEE Std 575-2014"),
        FormulaStep(step="2. Điện áp cảm ứng vỏ bình thường", latex=r"E_{s,\text{norm}} = I_{\text{load}} \cdot X_m \cdot L_{\text{sec}}", substituted=rf"E_{{s,\text{{norm}}}} = {inp.I_load_A} \cdot {Xm_norm_ohm_m*1e3:.4f} \cdot {inp.L_sec_km}", result=f"{E_s_norm_eff_V:.2f} V", standard="IEEE Std 575-2014"),
        FormulaStep(step="3. Điện áp vỏ khi sự cố 1 pha (Carson-Pollaczek)", latex=r"D_e = 658.5\sqrt{\frac{\rho}{f}}, \quad E_{s,\text{fault}} = I_{sc,1p} k_r \omega \cdot 2\times 10^{-4}\ln\frac{D_e}{r_s} L_{\text{sec}}", substituted=rf"D_e = {De_m:.1f}\text{{ m}}, \ E_{{s,\text{{fault}}}} = {E_s_fault_kV:.2f}\text{{ kV}}", result=f"{E_s_fault_kV:.2f} kV", standard="IEEE 575 / IEC 60099-4"),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "FAIL" if any(c.status == "FAIL" for c in checks) else "PASS"
    conclusion = (
        f"Phân đoạn vỏ L_sec = {inp.L_sec_km} km ({inp.bonding_scheme}, {inp.formation}) có E_s,norm = {E_s_norm_eff_V:.1f} V (≤ {inp.limit_normal_V:.0f} V) và E_s,fault = {E_s_fault_kV:.2f} kV (≤ SVL U_TOV = {inp.svl_Utov_5s_kV:.2f} kV). "
        + ("KẾT LUẬN: ĐẠT tiêu chuẩn IEEE Std 575-2014 và IEC 60099-4." if overall == "PASS" else "KẾT LUẬN: KHÔNG ĐẠT — cần rút ngắn L_sec, đặt dây ECC hoặc nâng cấp SVL.")
    )

    return ModuleCalcResponse(
        module_id="M04", wb_id="WB04", module_name="Điện áp Cảm ứng Vỏ cáp & SVL", overall_status=overall,
        outputs={
            "De_m": round(De_m, 1), "Xm_norm_ohm_km": round(Xm_norm_ohm_m * 1e3, 4),
            "Xm_fault_ohm_km": round(Xm_fault_ohm_m * 1e3, 4), "E_s_norm_V": round(E_s_norm_eff_V, 2),
            "E_s_center_V": round(E_s_center_V, 2), "E_s_fault_kV": round(E_s_fault_kV, 3),
            "svl_margin": round(svl_margin, 2),
        },
        checks=checks, formula_trace=formula_trace, remediations=remediations, conclusion_vi=conclusion,
        downstream_exports={"E_s_fault_kV": round(E_s_fault_kV, 3), "svl_Utov_5s_kV": inp.svl_Utov_5s_kV},
    )


def sweep_m04(req: SweepRequest) -> SweepResponse:
    base = M04Input(**req.base_inputs)
    xs = [req.x_min + i * (req.x_max - req.x_min) / (req.steps - 1) for i in range(req.steps)]
    es_norm, es_fault = [], []
    for x in xs:
        d = base.model_dump()
        d[req.param_x] = max(0.01, x)
        r = calculate_m04(M04Input(**d))
        es_norm.append(r.outputs["E_s_norm_V"])
        es_fault.append(r.outputs["E_s_fault_kV"])
    return SweepResponse(
        module_id="M04", chart_title=f"Điện áp cảm ứng vỏ E_s theo {req.param_x}",
        x_label=req.param_x, y_label="E_s,norm (V)", x_values=[round(x, 3) for x in xs],
        series=[SweepSeries(name="E_s bình thường (V)", unit="V", data=es_norm, color="#2563eb")],
        thresholds=[SweepThreshold(name=f"Ngưỡng {base.limit_normal_V:.0f} V", value=base.limit_normal_V, unit="V", color="#ef4444"), SweepThreshold(name="Công cộng 65 V", value=65.0, unit="V", color="#f59e0b")],
        extra_charts=[{"title": f"Điện áp sự cố E_s,fault (kV) theo {req.param_x}", "x_label": req.param_x, "y_label": "E_s,fault (kV)", "x_values": [round(x, 3) for x in xs], "series": [{"name": "E_s sự cố (kV)", "data": es_fault, "color": "#dc2626"}], "thresholds": [{"name": "SVL U_TOV", "value": base.svl_Utov_5s_kV, "unit": "kV", "color": "#16a34a"}]}],
    )
