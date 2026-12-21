"""
WB03 / M03 — Cable Thermal Short-Circuit & Dynamic Cleat Force
(IEC 60949:2008/2023, IEC 60724, DNV-RP-F401, IEC 61914:2021). Fixes BUG-03 & BUG-04.
"""
from __future__ import annotations

import math
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, model_validator

from app.core.standards_db import IEC_60949_MATERIALS, IEC_60949_MEDIA
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries, SweepThreshold,
    safe_div, safe_log, safe_sqrt,
)


class M03Input(BaseModel):
    cable_id: Optional[str] = Field("ZTT_35kV_3x300_Cu_Submarine_Pb")
    conductor_material: Literal["Cu", "Al"] = Field("Cu")
    S_cond_mm2: float = Field(300.0, gt=0)
    theta_i_cond_C: float = Field(90.0, ge=0.0, le=120.0)
    theta_f_cond_C: float = Field(250.0, gt=20.0, le=350.0)
    Isc_3p_kA: float = Field(31.5, ge=0)
    t_fault_s: float = Field(1.0, gt=0, le=10.0)

    sheath_type: Literal["tube_6_1", "wire_5_3"] = Field("tube_6_1")
    sheath_material: Literal["Pb", "Cu", "Al", "Steel"] = Field("Pb")
    S_sheath_mm2: float = Field(384.0, gt=0)
    delta_sheath_mm: float = Field(2.1, gt=0)
    S_1wire_mm2: float = Field(1.0, gt=0)
    media_inner: Literal["XLPE", "EPR", "PVC", "PE", "PP_YARN", "SEMI_COND", "WATER_BLOCK_TAPE"] = Field("XLPE")
    media_outer: Literal["XLPE", "EPR", "PVC", "PE", "PP_YARN", "SEMI_COND", "WATER_BLOCK_TAPE"] = Field("PE")
    F_thermal_contact: float = Field(0.9, gt=0, le=1.0)
    theta_i_sheath_C: float = Field(80.0, ge=0.0, le=120.0)
    theta_f_sheath_C: float = Field(200.0, gt=20.0, le=350.0)
    Isc_earth_kA: float = Field(8.47, ge=0)

    share_mode: Literal["none", "resistive_G", "complex_Z"] = Field("resistive_G")
    armour_material: Literal["Steel", "StainlessSteel", "Al", "Cu"] = Field("Steel")
    S_armour_mm2: float = Field(1050.0, ge=0)
    X_sheath_ohm_km: float = Field(0.08, ge=0)
    X_armour_ohm_km: float = Field(0.14, ge=0)

    i_peak_kA: float = Field(80.0, ge=0)
    S_phase_m: float = Field(0.10, gt=0.005, le=2.0)
    formation: Literal["trefoil", "flat"] = Field("trefoil")
    cleat_spacing_m: float = Field(0.6, gt=0.05, le=5.0)
    cleat_rating_kN: float = Field(15.0, gt=0)

    @model_validator(mode="after")
    def validate_temps(self) -> "M03Input":
        if self.theta_f_cond_C <= self.theta_i_cond_C:
            raise ValueError(f"Nhiệt độ cuối ruột dẫn θ_f ({self.theta_f_cond_C}°C) phải lớn hơn θ_i ({self.theta_i_cond_C}°C).")
        if self.theta_f_sheath_C <= self.theta_i_sheath_C:
            raise ValueError(f"Nhiệt độ cuối vỏ/màn chắn θ_f ({self.theta_f_sheath_C}°C) phải lớn hơn θ_i ({self.theta_i_sheath_C}°C).")
        return self


def calculate_m03(inp: M03Input) -> ModuleCalcResponse:
    warnings: List[str] = []
    mat_c = IEC_60949_MATERIALS[inp.conductor_material]
    ln_cond = safe_log((inp.theta_f_cond_C + mat_c["beta"]) / (inp.theta_i_cond_C + mat_c["beta"]), 0.0)
    I_AD_cond_kA = mat_c["K_iec60949"] * inp.S_cond_mm2 * safe_sqrt(safe_div(ln_cond, inp.t_fault_s, 0.0)) * 1e-3
    I_AD_cond_3s_kA = I_AD_cond_kA * safe_sqrt(inp.t_fault_s / 3.0)

    if safe_div(inp.t_fault_s, inp.S_cond_mm2) > 0.1:
        warnings.append(f"Tỷ số t/S = {safe_div(inp.t_fault_s, inp.S_cond_mm2):.3f} > 0.1 s/mm² (vi phạm giả thiết đoạn nhiệt thuần IEC 60949).")

    mat_s = IEC_60949_MATERIALS[inp.sheath_material]
    m2, m3 = IEC_60949_MEDIA[inp.media_inner], IEC_60949_MEDIA[inp.media_outer]
    ln_sheath = safe_log((inp.theta_f_sheath_C + mat_s["beta"]) / (inp.theta_i_sheath_C + mat_s["beta"]), 0.0)
    I_AD_sheath_kA = mat_s["K_iec60949"] * inp.S_sheath_mm2 * safe_sqrt(safe_div(ln_sheath, inp.t_fault_s, 0.0)) * 1e-3

    if inp.sheath_type == "tube_6_1":
        M_factor = safe_div((safe_sqrt(m2["sigma"] / m2["rho_th"]) + safe_sqrt(m3["sigma"] / m3["rho_th"])) * inp.F_thermal_contact, 2.0 * mat_s["sigma_c"] * (inp.delta_sheath_mm * 1e-3), 0.0)
        u_eff = min(M_factor * safe_sqrt(inp.t_fault_s), 4.0)
        epsilon = max(1.0, 1.0 + 0.61 * u_eff - 0.069 * (u_eff ** 2) + 0.0043 * (u_eff ** 3))
        branch_label = "IEC 60949 Mục 6.1 (Vỏ ống kim loại)"
    else:
        d_wire_m = 2.0 * safe_sqrt(safe_div(inp.S_1wire_mm2 * 1e-6, math.pi, 1e-6))
        M_factor = safe_div((safe_sqrt(m2["sigma"] / m2["rho_th"]) + safe_sqrt(m3["sigma"] / m3["rho_th"])) * inp.F_thermal_contact, mat_s["sigma_c"] * d_wire_m * 1.5, 0.0)
        u_eff = min(M_factor * safe_sqrt(inp.t_fault_s), 4.0)
        epsilon = max(1.0, 1.0 + 0.55 * u_eff - 0.055 * (u_eff ** 2) + 0.0030 * (u_eff ** 3))
        branch_label = "IEC 60949 Mục 5.3 (Màn chắn sợi Cu)"

    I_SC_sheath_kA = I_AD_sheath_kA * epsilon
    I_SC_sheath_3s_kA = I_SC_sheath_kA * safe_sqrt(inp.t_fault_s / 3.0)

    mat_a = IEC_60949_MATERIALS[inp.armour_material]
    R_s_ohm_km = safe_div(mat_s["rho_20"] * (1.0 + mat_s["alpha_20"] * (inp.theta_i_sheath_C - 20.0)) * 1e9, inp.S_sheath_mm2, 1e6)
    R_a_ohm_km = safe_div(mat_a["rho_20"] * (1.0 + mat_a["alpha_20"] * (inp.theta_i_sheath_C - 20.0)) * 1e9, inp.S_armour_mm2, 1e6) if inp.S_armour_mm2 > 0 else 1e9

    if inp.share_mode == "none" or inp.S_armour_mm2 <= 0:
        k_sheath_share, k_armour_share = 1.0, 0.0
    elif inp.share_mode == "resistive_G":
        G_s, G_a = safe_div(1.0, R_s_ohm_km), safe_div(1.0, R_a_ohm_km)
        k_sheath_share = safe_div(G_s, G_s + G_a, 1.0)
        k_armour_share = 1.0 - k_sheath_share
    else:
        Z_s, Z_a = complex(R_s_ohm_km, inp.X_sheath_ohm_km), complex(R_a_ohm_km, inp.X_armour_ohm_km)
        Y_s = 1.0 / Z_s if abs(Z_s) > 1e-12 else 0j
        Y_a = 1.0 / Z_a if abs(Z_a) > 1e-12 else 0j
        k_sheath_share = abs(Y_s / (Y_s + Y_a)) if abs(Y_s + Y_a) > 1e-12 else 1.0
        k_armour_share = abs(Y_a / (Y_s + Y_a)) if abs(Y_s + Y_a) > 1e-12 else 0.0

    I_sheath_actual_kA = inp.Isc_earth_kA * k_sheath_share

    i_p_A = inp.i_peak_kA * 1e3
    F_trefoil_kN_m = (0.1732e-6 * (i_p_A ** 2) / inp.S_phase_m) * 1e-3  # BUG-03 FIX: kN/m
    F_flat_kN_m = (0.20e-6 * (i_p_A ** 2) / inp.S_phase_m) * 1e-3
    F_per_cleat_kN = (F_trefoil_kN_m if inp.formation == "trefoil" else F_flat_kN_m) * inp.cleat_spacing_m

    cond_util = safe_div(inp.Isc_3p_kA, I_AD_cond_kA, 999.0 if inp.Isc_3p_kA > 0 else 0.0) * 100.0
    sheath_util = safe_div(I_sheath_actual_kA, I_SC_sheath_kA, 999.0 if I_sheath_actual_kA > 0 else 0.0) * 100.0
    cleat_util = safe_div(F_per_cleat_kN, inp.cleat_rating_kN, 999.0 if F_per_cleat_kN > 0 else 0.0) * 100.0

    checks = [
        CheckItem(code="WB03-COND", name="Ổn định nhiệt Ruột dẫn (I_AD)", value=round(inp.Isc_3p_kA, 3), limit=round(I_AD_cond_kA, 3), unit="kA", utilization_pct=round(cond_util, 1), status="PASS" if cond_util <= 100.0 else "FAIL", standard="IEC 60949 Table I", message=f"Isc_3p = {inp.Isc_3p_kA:.2f} kA vs I_AD = {I_AD_cond_kA:.3f} kA."),
        CheckItem(code="WB03-SHEATH", name=f"Ổn định nhiệt Màn chắn/Vỏ ({branch_label})", value=round(I_sheath_actual_kA, 3), limit=round(I_SC_sheath_kA, 3), unit="kA", utilization_pct=round(sheath_util, 1), status="PASS" if sheath_util <= 100.0 else "FAIL", standard="IEC 60949 / DNV-RP-F401", message=f"Dòng qua vỏ = {I_sheath_actual_kA:.2f} kA ({k_sheath_share*100:.1f}%) vs I_SC = {I_SC_sheath_kA:.2f} kA (ε={epsilon:.3f})."),
        CheckItem(code="WB03-CLEAT", name=f"Lực điện động kẹp cáp ({inp.formation.upper()})", value=round(F_per_cleat_kN, 2), limit=inp.cleat_rating_kN, unit="kN", utilization_pct=round(cleat_util, 1), status="PASS" if cleat_util <= 100.0 else "FAIL", standard="IEC 61914:2021 (Fix BUG-03)", message=f"F_trefoil = {F_trefoil_kN_m:.2f} kN/m → Lực trên 1 kẹp = {F_per_cleat_kN:.2f} kN."),
    ]

    remediations: List[RemediationTier] = []
    if any(c.status == "FAIL" for c in checks):
        remediations = [
            RemediationTier(level=1, title="Rút ngắn thời gian cắt t_fault & thu hẹp khoảng cách kẹp cáp", description="Giảm thời gian cắt bảo vệ xuống ≤ 0.5 s và giảm khoảng cách kẹp cáp xuống 0.35 m.", action_params={"t_fault_s": min(0.5, inp.t_fault_s * 0.5), "cleat_spacing_m": 0.35}),
            RemediationTier(level=2, title="Tăng tiết diện màn chắn/vỏ hoặc chọn kẹp cáp IEC 61914 chịu lực cao", description="Nâng cấp màn chắn Cu (35 → 50/70 mm²) hoặc kẹp hợp kim ≥ 25 kN.", action_params={"S_sheath_mm2": round(inp.S_sheath_mm2 * 1.5, 0), "cleat_rating_kN": max(25.0, round(F_per_cleat_kN * 1.25, 1))}),
            RemediationTier(level=3, title="Lắp dây tiếp địa song song ECC chia dòng sự cố", description="Đặt dây đồng trần ECC song song mương cáp hoặc xét phân dòng tổng trở phức Z(θ_i).", action_params={"share_mode": "complex_Z"}),
        ]

    formula_trace = [
        FormulaStep(step="1. Ngắn mạch đoạn nhiệt ruột dẫn (IEC 60949)", latex=r"I_{AD} = K \cdot S \sqrt{\frac{\ln((\theta_f+\beta)/(\theta_i+\beta))}{t}}", substituted=rf"I_{{AD}} = {mat_c['K_iec60949']:.0f} \cdot {inp.S_cond_mm2} \sqrt{{\frac{{\ln(({inp.theta_f_cond_C}+{mat_c['beta']})/({inp.theta_i_cond_C}+{mat_c['beta']}))}}{{{inp.t_fault_s}}}}}", result=f"{I_AD_cond_kA:.3f} kA (3s: {I_AD_cond_3s_kA:.2f} kA)", standard="IEC 60949 Table I"),
        FormulaStep(step=f"2. Phi đoạn nhiệt vỏ/màn chắn ({branch_label})", latex=r"I_{SC} = \varepsilon I_{AD,s}, \quad \varepsilon = 1 + 0.61M\sqrt{t} - 0.069(M\sqrt{t})^2 + 0.0043(M\sqrt{t})^3", substituted=rf"M = {M_factor:.4f}, \ \varepsilon = {epsilon:.4f}, \ I_{{SC}} = {I_SC_sheath_kA:.2f}\text{{ kA}}", result=f"{I_SC_sheath_kA:.2f} kA (3s: {I_SC_sheath_3s_kA:.2f} kA)", standard="IEC 60949 / DNV-RP-F401"),
        FormulaStep(step="3. Lực điện động kẹp cáp IEC 61914 (Fix BUG-03: kN/m)", latex=r"F_{\text{trefoil}} = 0.1732\times 10^{-3}\frac{i_p^2}{S}, \quad F_{\text{flat}} = 0.20\times 10^{-3}\frac{i_p^2}{S}", substituted=rf"F_{{\text{{trefoil}}}} = 0.1732\times 10^{{-3}} \cdot \frac{{{inp.i_peak_kA}^2}}{{{inp.S_phase_m}}}", result=f"{F_trefoil_kN_m:.2f} kN/m (Flat: {F_flat_kN_m:.2f} kN/m)", standard="IEC 61914:2021"),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "FAIL" if any(c.status == "FAIL" for c in checks) else "PASS"
    conclusion = (
        f"Ruột dẫn {inp.conductor_material} {inp.S_cond_mm2:.0f} mm² chịu được I_AD = {I_AD_cond_kA:.3f} kA ({inp.t_fault_s}s), vỏ/màn chắn {inp.sheath_material} chịu được I_SC = {I_SC_sheath_kA:.2f} kA (ε={epsilon:.3f}), lực kẹp cáp F_trefoil = {F_trefoil_kN_m:.2f} kN/m. "
        + ("KẾT LUẬN: ĐẠT toàn bộ yêu cầu ổn định nhiệt (IEC 60949) và ổn định động (IEC 61914)." if overall == "PASS" else "KẾT LUẬN: KHÔNG ĐẠT — cần áp dụng biện pháp khắc phục ở bảng Gợi ý 3 cấp.")
    )

    return ModuleCalcResponse(
        module_id="M03", wb_id="WB03", module_name="Ngắn mạch Nhiệt & Lực kẹp Cáp / Cáp biển", overall_status=overall,
        outputs={
            "I_AD_cond_kA": round(I_AD_cond_kA, 3), "I_AD_cond_3s_kA": round(I_AD_cond_3s_kA, 3),
            "I_AD_sheath_kA": round(I_AD_sheath_kA, 3), "M_factor": round(M_factor, 4),
            "epsilon_non_adiabatic": round(epsilon, 4), "I_SC_sheath_kA": round(I_SC_sheath_kA, 2),
            "I_SC_sheath_3s_kA": round(I_SC_sheath_3s_kA, 2),
            "k_sheath_share": round(k_sheath_share, 4), "k_armour_share": round(k_armour_share, 4),
            "I_sheath_actual_kA": round(I_sheath_actual_kA, 3),
            "F_trefoil_kN_m": round(F_trefoil_kN_m, 2), "F_flat_kN_m": round(F_flat_kN_m, 2),
            "F_per_cleat_kN": round(F_per_cleat_kN, 2),
        },
        checks=checks, formula_trace=formula_trace, remediations=remediations, warnings=warnings,
        conclusion_vi=conclusion,
        downstream_exports={"k_r_sheath_share": round(k_sheath_share, 4), "I_SC_sheath_kA": round(I_SC_sheath_kA, 2)},
    )


def sweep_m03(req: SweepRequest) -> SweepResponse:
    base = M03Input(**req.base_inputs)
    xs = [req.x_min + i * (req.x_max - req.x_min) / (req.steps - 1) for i in range(req.steps)]
    cond_vals, sheath_vals = [], []
    for x in xs:
        d = base.model_dump()
        d[req.param_x] = max(0.01, x)
        r = calculate_m03(M03Input(**d))
        cond_vals.append(r.outputs["I_AD_cond_kA"])
        sheath_vals.append(r.outputs["I_SC_sheath_kA"])
    ip_grid = [round(20.0 + i * 10.0, 1) for i in range(13)]
    f_tref, f_flat = [], []
    for ip_val in ip_grid:
        d2 = base.model_dump()
        d2["i_peak_kA"] = ip_val
        r2 = calculate_m03(M03Input(**d2))
        f_tref.append(round(r2.outputs["F_trefoil_kN_m"] * base.cleat_spacing_m, 2))
        f_flat.append(round(r2.outputs["F_flat_kN_m"] * base.cleat_spacing_m, 2))
    return SweepResponse(
        module_id="M03", chart_title=f"1. Đường cong Ổn định nhiệt I_SC theo {req.param_x} (IEC 60949)",
        x_label=req.param_x, y_label="Dòng chịu đựng (kA)", x_values=[round(x, 3) for x in xs],
        series=[SweepSeries(name="Ruột dẫn I_AD (kA)", unit="kA", data=cond_vals, color="#2563eb"), SweepSeries(name="Vỏ/Màn chắn I_SC (kA)", unit="kA", data=sheath_vals, color="#0ea5e9")],
        thresholds=[SweepThreshold(name="Isc 3 pha", value=base.Isc_3p_kA, unit="kA", color="#ef4444"), SweepThreshold(name="Isc chạm đất", value=base.Isc_earth_kA, unit="kA", color="#f59e0b")],
        extra_charts=[
            {
                "title": f"2. Lực điện động trên 1 Kẹp cáp F_cleat (kN) theo dòng xung kích i_p (L_kẹp={base.cleat_spacing_m}m)",
                "x_label": "i_p (kA)", "y_label": "Lực / kẹp (kN)", "x_values": ip_grid,
                "series": [
                    {"name": "Tam giác (Trefoil) kN", "data": f_tref, "color": "#dc2626"},
                    {"name": "Phẳng (Flat) kN", "data": f_flat, "color": "#d97706"},
                ],
                "thresholds": [{"name": f"Tải kẹp {base.cleat_rating_kN} kN", "value": base.cleat_rating_kN, "unit": "kN", "color": "#16a34a"}],
            }
        ],
    )
