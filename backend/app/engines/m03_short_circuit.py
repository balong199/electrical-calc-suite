"""
WB03 / M03 (v3.2) — Unified Cable & OHL Thermal Short-Circuit (PL5 / PL6 / PL9 / LienKet_WB)
& Dynamic Cleat Force (IEC 60949:2008/2023, IEC 60724, DNV-RP-F401, IEC 61914:2021).
Fixes BUG-03, BUG-04, and all 5 IEC 60949 / IEC 61914 short-circuit audit rules (beta=234.5, conductor diameter sync,
no broken external links, true Sec 5.3/6.1 non-adiabatic epsilon, IEC 61914 cleat force & L_cleat_max).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, model_validator

from app.core.standards_db import IEC_60949_MATERIALS, IEC_60949_MEDIA
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries, SweepThreshold,
    safe_div, safe_log, safe_sqrt,
)


class M03Input(BaseModel):
    route_type: Literal["onshore_cable", "submarine_cable", "overhead_line"] = Field("onshore_cable")
    wb_link_source: str = Field("WB02 (Cáp ngầm) / CatalogDB")
    cable_id: Optional[str] = Field("ZTT_35kV_3x300_Cu_Submarine_Pb")
    conductor_material: Literal["Cu", "Al"] = Field("Cu")
    S_cond_mm2: float = Field(300.0, gt=0)
    d_cond_mm: Optional[float] = Field(None, gt=0, description="Đường kính lõi dẫn (mm) để kiểm tra nhất quán hình học IEC 60287/60949")
    theta_i_cond_C: float = Field(90.0, ge=0.0, le=120.0)
    theta_f_cond_C: float = Field(250.0, gt=20.0, le=350.0)
    Isc_3p_kA: float = Field(31.5, ge=0)
    Isc_1p_kA: float = Field(0.0, ge=0)
    Ik2E_kA: float = Field(0.0, ge=0)
    t_fault_s: float = Field(1.0, gt=0, le=10.0)

    # PL6: Screen / Sheath & Submarine 3-Core Armour Sharing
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

    # PL9: Grounding / Earth Continuity Conductor (ECC) & IEC 61914 Dynamic Cleat Force
    ecc_material: Literal["Cu", "Al", "Steel"] = Field("Cu")
    S_ecc_mm2: float = Field(95.0, gt=0)
    theta_i_ecc_C: float = Field(40.0, ge=0.0, le=120.0)
    theta_f_ecc_C: float = Field(250.0, gt=20.0, le=450.0)
    I_ecc_kA: float = Field(8.47, ge=0)

    i_peak_kA: float = Field(80.0, ge=0)
    S_phase_m: float = Field(0.10, gt=0.005, le=2.0)
    formation: Literal["trefoil", "flat"] = Field("trefoil")
    cleat_spacing_m: float = Field(0.6, gt=0.05, le=5.0)
    cleat_rating_kN: float = Field(15.0, gt=0)

    @model_validator(mode="after")
    def validate_temps(self) -> "M03Input":
        if self.theta_f_cond_C <= self.theta_i_cond_C:
            raise ValueError(f"Nhiệt độ cuối lõi dẫn θ_f ({self.theta_f_cond_C}°C) phải lớn hơn θ_i ({self.theta_i_cond_C}°C).")
        if self.theta_f_sheath_C <= self.theta_i_sheath_C:
            raise ValueError(f"Nhiệt độ cuối vỏ/màn chắn θ_f ({self.theta_f_sheath_C}°C) phải lớn hơn θ_i ({self.theta_i_sheath_C}°C).")
        if self.theta_f_ecc_C <= self.theta_i_ecc_C:
            raise ValueError(f"Nhiệt độ cuối dây nối đất θ_f ({self.theta_f_ecc_C}°C) phải lớn hơn θ_i ({self.theta_i_ecc_C}°C).")
        return self


def _calc_theta_actual(theta_i: float, beta: float, I_kA: float, t_s: float, S_mm2: float, K: float) -> float:
    """IEC 60949 adiabatic final temperature theta_actual (°C), overflow-safe."""
    if I_kA <= 0 or t_s <= 0 or S_mm2 <= 0 or K <= 0:
        return theta_i
    exponent = (safe_div(I_kA * 1000.0 * safe_sqrt(t_s), S_mm2 * K, 0.0)) ** 2
    exponent = min(exponent, 5.0)  # prevent exp overflow while flagging > 2000°C clearly
    return min(2500.0, (theta_i + beta) * math.exp(exponent) - beta)


def _calc_s_min(I_kA: float, t_s: float, K: float, ln_ratio: float) -> float:
    """IEC 60949 minimum required conductor cross-section S_min (mm²)."""
    denom = K * safe_sqrt(ln_ratio)
    return safe_div(I_kA * 1000.0 * safe_sqrt(t_s), denom, 0.0)


def calculate_m03(inp: M03Input) -> ModuleCalcResponse:
    warnings: List[str] = []

    # Geometry Consistency Guard: check conductor diameter consistency d_c ≈ 1.13*sqrt(S/0.85)
    d_c_est_mm = 1.13 * safe_sqrt(safe_div(inp.S_cond_mm2, 0.85, 1.0))
    if inp.d_cond_mm is not None and d_c_est_mm > 0:
        if abs(inp.d_cond_mm - d_c_est_mm) / d_c_est_mm > 0.35:
            warnings.append(
                f"Cảnh báo nhất quán hình học (IEC 60287/60949): Đường kính lõi d_c = {inp.d_cond_mm:.1f} mm không khớp tiết diện S = {inp.S_cond_mm2:.0f} mm² (ước tính chuẩn ≈ {d_c_est_mm:.1f} mm)."
            )

    # =========================================================================
    # PL5: CONDUCTOR SHORT-CIRCUIT (IEC 60949 Table I — Cu beta = 234.5 K)
    # =========================================================================
    mat_c = IEC_60949_MATERIALS[inp.conductor_material]
    K_c = float(mat_c["K_iec60949"])
    beta_c = float(mat_c["beta"])  # Cu = 234.5 K per IEC 60949 Table I
    I_req_cond_kA = max(inp.Isc_3p_kA, inp.Isc_1p_kA, inp.Ik2E_kA)

    ln_cond = safe_log((inp.theta_f_cond_C + beta_c) / (inp.theta_i_cond_C + beta_c), 0.0)
    I_AD_cond_kA = K_c * inp.S_cond_mm2 * safe_sqrt(safe_div(ln_cond, inp.t_fault_s, 0.0)) * 1e-3
    I_AD_cond_3s_kA = I_AD_cond_kA * safe_sqrt(inp.t_fault_s / 3.0)
    theta_actual_cond_C = _calc_theta_actual(inp.theta_i_cond_C, beta_c, I_req_cond_kA, inp.t_fault_s, inp.S_cond_mm2, K_c)
    S_min_cond_mm2 = _calc_s_min(I_req_cond_kA, inp.t_fault_s, K_c, ln_cond)

    t_over_S_cond = safe_div(inp.t_fault_s, inp.S_cond_mm2, 0.0)
    adiabatic_ok = t_over_S_cond < 0.1
    if not adiabatic_ok:
        warnings.append(
            f"Tỷ số t/S = {t_over_S_cond:.4f} ≥ 0.1 s/mm² (vượt ngưỡng đoạn nhiệt thuần IEC 60949 — cần xét hiệu chỉnh truyền nhiệt)."
        )

    # PL5 Quick Comparison Table at t = 0.2s, 0.5s, 1.0s, 3.0s
    pl5_time_table: List[Dict[str, Any]] = []
    for t_std in (0.2, 0.5, 1.0, 3.0):
        iad_t = K_c * inp.S_cond_mm2 * safe_sqrt(safe_div(ln_cond, t_std, 0.0)) * 1e-3
        th_t = _calc_theta_actual(inp.theta_i_cond_C, beta_c, I_req_cond_kA, t_std, inp.S_cond_mm2, K_c)
        smin_t = _calc_s_min(I_req_cond_kA, t_std, K_c, ln_cond)
        ratio_t = safe_div(t_std, inp.S_cond_mm2, 0.0)
        ok_t = (iad_t >= I_req_cond_kA) and (th_t <= inp.theta_f_cond_C)
        pl5_time_table.append({
            "t_s": t_std,
            "I_AD_kA": round(iad_t, 3),
            "theta_actual_C": round(th_t, 1),
            "S_min_mm2": round(smin_t, 1),
            "t_over_S": round(ratio_t, 4),
            "status": "PASS" if ok_t else "FAIL",
        })

    # =========================================================================
    # PL6: SCREEN / SHEATH & SUBMARINE 3-CORE ARMOUR SHARING (Sec 5.3 / 6.1)
    # =========================================================================
    mat_s = IEC_60949_MATERIALS[inp.sheath_material]
    m2, m3 = IEC_60949_MEDIA[inp.media_inner], IEC_60949_MEDIA[inp.media_outer]
    ln_sheath = safe_log((inp.theta_f_sheath_C + mat_s["beta"]) / (inp.theta_i_sheath_C + mat_s["beta"]), 0.0)
    I_AD_sheath_kA = mat_s["K_iec60949"] * inp.S_sheath_mm2 * safe_sqrt(safe_div(ln_sheath, inp.t_fault_s, 0.0)) * 1e-3

    if inp.sheath_type == "tube_6_1":
        M_factor = safe_div(
            (safe_sqrt(m2["sigma"] / m2["rho_th"]) + safe_sqrt(m3["sigma"] / m3["rho_th"])) * inp.F_thermal_contact,
            2.0 * mat_s["sigma_c"] * (inp.delta_sheath_mm * 1e-3),
            0.0,
        )
        u_eff = min(M_factor * safe_sqrt(inp.t_fault_s), 4.0)
        epsilon = max(1.0, 1.0 + 0.61 * u_eff - 0.069 * (u_eff ** 2) + 0.0043 * (u_eff ** 3))
        branch_label = "IEC 60949 Mục 6.1 (Vỏ ống kim loại / Chì / Nhôm gợn sóng)"
    else:
        d_wire_m = 2.0 * safe_sqrt(safe_div(inp.S_1wire_mm2 * 1e-6, math.pi, 1e-6))
        M_factor = safe_div(
            (safe_sqrt(m2["sigma"] / m2["rho_th"]) + safe_sqrt(m3["sigma"] / m3["rho_th"])) * inp.F_thermal_contact,
            mat_s["sigma_c"] * d_wire_m * 1.5,
            0.0,
        )
        u_eff = min(M_factor * safe_sqrt(inp.t_fault_s), 4.0)
        epsilon = max(1.0, 1.0 + 0.55 * u_eff - 0.055 * (u_eff ** 2) + 0.0030 * (u_eff ** 3))
        branch_label = "IEC 60949 Mục 5.3 (Màn chắn sợi Cu)"

    I_SC_sheath_kA = I_AD_sheath_kA * epsilon
    I_SC_sheath_3s_kA = I_SC_sheath_kA * safe_sqrt(inp.t_fault_s / 3.0)
    eps_ref12_diff_pct = safe_div(epsilon - 1.2, 1.2, 0.0) * 100.0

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

    # =========================================================================
    # PL9: GROUNDING CONDUCTOR (ECC) + DYNAMIC CLEAT FORCE (IEC 61914:2021)
    # =========================================================================
    mat_e = IEC_60949_MATERIALS[inp.ecc_material]
    K_e = float(mat_e["K_iec60949"])
    beta_e = float(mat_e["beta"])
    ln_ecc = safe_log((inp.theta_f_ecc_C + beta_e) / (inp.theta_i_ecc_C + beta_e), 0.0)
    I_AD_ecc_kA = K_e * inp.S_ecc_mm2 * safe_sqrt(safe_div(ln_ecc, inp.t_fault_s, 0.0)) * 1e-3
    S_min_ecc_mm2 = _calc_s_min(inp.I_ecc_kA, inp.t_fault_s, K_e, ln_ecc)
    theta_actual_ecc_C = _calc_theta_actual(inp.theta_i_ecc_C, beta_e, inp.I_ecc_kA, inp.t_fault_s, inp.S_ecc_mm2, K_e)

    i_p_A = inp.i_peak_kA * 1e3
    F_trefoil_kN_m = (0.1732e-6 * (i_p_A ** 2) / inp.S_phase_m) * 1e-3  # BUG-03 FIX: kN/m
    F_flat_kN_m = (0.20e-6 * (i_p_A ** 2) / inp.S_phase_m) * 1e-3
    F_design_kN_m = F_trefoil_kN_m if inp.formation == "trefoil" else F_flat_kN_m
    F_per_cleat_kN = F_design_kN_m * inp.cleat_spacing_m
    L_cleat_max_m = safe_div(inp.cleat_rating_kN, F_design_kN_m, 99.0) if F_design_kN_m > 0 else 99.0

    cond_util = safe_div(I_req_cond_kA, I_AD_cond_kA, 999.0 if I_req_cond_kA > 0 else 0.0) * 100.0
    sheath_util = safe_div(I_sheath_actual_kA, I_SC_sheath_kA, 999.0 if I_sheath_actual_kA > 0 else 0.0) * 100.0
    cleat_util = safe_div(F_per_cleat_kN, inp.cleat_rating_kN, 999.0 if F_per_cleat_kN > 0 else 0.0) * 100.0
    ecc_util = safe_div(inp.I_ecc_kA, I_AD_ecc_kA, 999.0 if inp.I_ecc_kA > 0 else 0.0) * 100.0

    route_label = {
        "onshore_cable": "Cáp ngầm bờ (XLPE)",
        "submarine_cable": "Cáp ngầm biển 3 lõi (DNV-RP-F401)",
        "overhead_line": "Đường dây trên không (ACSR / OPGW)",
    }[inp.route_type]

    checks = [
        CheckItem(
            code="WB03-COND",
            name="PL5: Ổn định nhiệt Lõi dẫn (I_AD & θ_actual)",
            value=round(I_req_cond_kA, 3),
            limit=round(I_AD_cond_kA, 3),
            unit="kA",
            utilization_pct=round(cond_util, 1),
            status="PASS" if (cond_util <= 100.0 and theta_actual_cond_C <= inp.theta_f_cond_C) else "FAIL",
            standard="IEC 60949 Table I (β=234.5)",
            message=f"I_req = {I_req_cond_kA:.2f} kA vs I_AD = {I_AD_cond_kA:.3f} kA; θ_actual = {theta_actual_cond_C:.1f}°C (≤ {inp.theta_f_cond_C:.0f}°C), S_min = {S_min_cond_mm2:.1f} mm².",
        ),
        CheckItem(
            code="WB03-SHEATH",
            name=f"PL6: Ổn định nhiệt Màn chắn/Vỏ ({branch_label})",
            value=round(I_sheath_actual_kA, 3),
            limit=round(I_SC_sheath_kA, 3),
            unit="kA",
            utilization_pct=round(sheath_util, 1),
            status="PASS" if sheath_util <= 100.0 else "FAIL",
            standard="IEC 60949 Sec 5.3/6.1 & DNV-RP-F401",
            message=f"Dòng qua vỏ = {I_sheath_actual_kA:.2f} kA ({k_sheath_share*100:.1f}%) vs I_SC = {I_SC_sheath_kA:.2f} kA (ε thực = {epsilon:.3f}, không gán cứng 1.2).",
        ),
        CheckItem(
            code="WB03-CLEAT",
            name=f"PL9: Lực điện động kẹp cáp ({inp.formation.upper()})",
            value=round(F_per_cleat_kN, 2),
            limit=inp.cleat_rating_kN,
            unit="kN",
            utilization_pct=round(cleat_util, 1),
            status="PASS" if cleat_util <= 100.0 else "FAIL",
            standard="IEC 61914:2021 (Fix BUG-03)",
            message=f"F_trefoil = {F_trefoil_kN_m:.2f} kN/m → Lực/kẹp = {F_per_cleat_kN:.2f} kN; L_cleat,max = {L_cleat_max_m:.2f} m.",
        ),
        CheckItem(
            code="WB03-ECC",
            name="PL9: Tiết diện Dây nối đất ECC (IEC 60949 / IEEE 80)",
            value=round(S_min_ecc_mm2, 1),
            limit=round(inp.S_ecc_mm2, 1),
            unit="mm²",
            utilization_pct=round(ecc_util, 1),
            status="PASS" if ecc_util <= 100.0 else "FAIL",
            standard="IEC 60949 / IEEE Std 80",
            message=f"S_ecc chọn = {inp.S_ecc_mm2:.0f} mm² ({inp.ecc_material}) ≥ S_min = {S_min_ecc_mm2:.1f} mm² (I_AD = {I_AD_ecc_kA:.2f} kA @ {inp.t_fault_s}s).",
        ),
    ]

    remediations: List[RemediationTier] = []
    if any(c.status == "FAIL" for c in checks):
        remediations = [
            RemediationTier(level=1, title="Rút ngắn thời gian cắt t_fault & thu hẹp bước kẹp cáp", description="Giảm thời gian cắt bảo vệ xuống ≤ 0.5 s và giảm khoảng cách kẹp cáp L_cleat ≤ L_cleat,max.", action_params={"t_fault_s": min(0.5, inp.t_fault_s * 0.5), "cleat_spacing_m": round(min(0.35, L_cleat_max_m * 0.85), 2)}),
            RemediationTier(level=2, title="Tăng tiết diện Lõi / Màn chắn / Dây nối đất ECC hoặc chọn kẹp chịu lực cao", description="Nâng cấp tiết diện lõi/vỏ/ECC vượt S_min hoặc kẹp hợp kim IEC 61914 ≥ 25 kN.", action_params={"S_sheath_mm2": round(inp.S_sheath_mm2 * 1.5, 0), "S_ecc_mm2": max(inp.S_ecc_mm2, round(S_min_ecc_mm2 * 1.25, 0)), "cleat_rating_kN": max(25.0, round(F_per_cleat_kN * 1.25, 1))}),
            RemediationTier(level=3, title="Lắp dây tiếp địa song song ECC chia dòng sự cố / Xét tổng trở phức Z", description="Đặt dây đồng trần ECC song song mương cáp hoặc xét phân dòng tổng trở phức Z(θ_i) theo DNV-RP-F401.", action_params={"share_mode": "complex_Z"}),
        ]

    formula_trace = [
        FormulaStep(
            step="1. PL5 — Ngắn mạch đoạn nhiệt lõi dẫn (IEC 60949 Bảng I, Cu β=234.5 K)",
            latex=r"I_{AD} = \frac{S \cdot K}{\sqrt{t}}\sqrt{\ln\left(\frac{\theta_f+\beta}{\theta_i+\beta}\right)} \times 10^{-3}, \quad \theta_{\text{actual}} = (\theta_i+\beta)\exp\left[\left(\frac{I_{\text{req}}\cdot 1000\sqrt{t}}{S\cdot K}\right)^2\right]-\beta",
            substituted=rf"I_{{AD}} = \frac{{{inp.S_cond_mm2}\cdot {K_c:.0f}}}{{\sqrt{{{inp.t_fault_s}}}}}\sqrt{{\ln\frac{{{inp.theta_f_cond_C}+{beta_c}}}{{{inp.theta_i_cond_C}+{beta_c}}}}} = {I_AD_cond_kA:.3f}\text{{ kA}}, \ \theta_{{\text{{actual}}}}={theta_actual_cond_C:.1f}^\circ\text{{C}}",
            result=f"I_AD = {I_AD_cond_kA:.3f} kA | θ_actual = {theta_actual_cond_C:.1f}°C | S_min = {S_min_cond_mm2:.1f} mm²",
            standard="IEC 60949:2008/2023 Table I",
        ),
        FormulaStep(
            step=f"2. PL6 — Phi đoạn nhiệt vỏ/màn chắn ({branch_label})",
            latex=r"I_{SC} = \varepsilon I_{AD,s}, \quad \varepsilon = 1 + 0.61M\sqrt{t} - 0.069(M\sqrt{t})^2 + 0.0043(M\sqrt{t})^3",
            substituted=rf"M = {M_factor:.4f}, \ \varepsilon = {epsilon:.4f}, \ I_{{SC}} = {I_SC_sheath_kA:.2f}\text{{ kA}}",
            result=f"I_SC = {I_SC_sheath_kA:.2f} kA (3s: {I_SC_sheath_3s_kA:.2f} kA, ε={epsilon:.3f})",
            standard="IEC 60949 Sec 5.3/6.1 & DNV-RP-F401",
        ),
        FormulaStep(
            step="3. PL9 — Lực điện động kẹp cáp IEC 61914 (kN/m) & Dây nối đất ECC",
            latex=r"F_{\text{trefoil}} = 0.1732\times 10^{-3}\frac{i_p^2}{S_{\text{phase}}}, \quad L_{\text{cleat,max}} = \frac{F_{\text{rating}}}{F}, \quad S_{\min,\text{ECC}} = \frac{I_{\text{ecc}}\cdot 1000\sqrt{t}}{K_e\sqrt{\ln\frac{\theta_f+\beta_e}{\theta_i+\beta_e}}}",
            substituted=rf"F_{{\text{{trefoil}}}} = {F_trefoil_kN_m:.2f}\text{{ kN/m}}, \ L_{{\max}}={L_cleat_max_m:.2f}\text{{ m}}, \ S_{{\min,\text{{ECC}}}}={S_min_ecc_mm2:.1f}\text{{ mm}}^2",
            result=f"F/kẹp = {F_per_cleat_kN:.2f} kN (L_max={L_cleat_max_m:.2f}m) | S_min,ECC = {S_min_ecc_mm2:.1f} mm²",
            standard="IEC 61914:2021 & IEC 60949",
        ),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "FAIL" if any(c.status == "FAIL" for c in checks) else "PASS"
    conclusion = (
        f"[{route_label}] PL5: Lõi dẫn {inp.conductor_material} {inp.S_cond_mm2:.0f} mm² (K={K_c:.0f}, β={beta_c}) có dòng ngắn mạch cho phép I_AD = {I_AD_cond_kA:.3f} kA tại t={inp.t_fault_s}s "
        f"(nhiệt độ thực tế θ_actual = {theta_actual_cond_C:.1f}°C ≤ {inp.theta_f_cond_C:.0f}°C tại I_req = {I_req_cond_kA:.2f} kA; tiết diện tối thiểu S_min = {S_min_cond_mm2:.1f} mm²). "
        f"PL6: Màn chắn/vỏ {inp.sheath_material} đạt I_SC = {I_SC_sheath_kA:.2f} kA (ε thực = {epsilon:.3f}). "
        f"PL9: Dây nối đất ECC {inp.ecc_material} {inp.S_ecc_mm2:.0f} mm² (S_min = {S_min_ecc_mm2:.1f} mm²) & lực kẹp cáp F_trefoil = {F_trefoil_kN_m:.2f} kN/m (L_cleat,max = {L_cleat_max_m:.2f} m). "
        + ("KẾT LUẬN: ĐẠT toàn bộ tiêu chuẩn ổn định nhiệt (IEC 60949) và ổn định động (IEC 61914)." if overall == "PASS" else "KẾT LUẬN: KHÔNG ĐẠT — xem chi tiết hạng mục FAIL và áp dụng Gợi ý khắc phục 3 cấp.")
    )

    return ModuleCalcResponse(
        module_id="M03", wb_id="WB03", module_name="Ngắn mạch Lõi cáp (PL5), Màn chắn (PL6), Dây nối đất & Kẹp cáp (PL9)", overall_status=overall,
        outputs={
            "route_type": inp.route_type,
            "wb_link_source": inp.wb_link_source,
            "K_cond": K_c, "beta_cond": beta_c,
            "I_req_cond_kA": round(I_req_cond_kA, 3),
            "I_AD_cond_kA": round(I_AD_cond_kA, 3),
            "I_AD_cond_3s_kA": round(I_AD_cond_3s_kA, 3),
            "theta_actual_cond_C": round(theta_actual_cond_C, 1),
            "S_min_cond_mm2": round(S_min_cond_mm2, 1),
            "t_over_S_cond": round(t_over_S_cond, 4),
            "adiabatic_ok": adiabatic_ok,
            "d_c_est_mm": round(d_c_est_mm, 1),
            "pl5_time_table": pl5_time_table,
            "I_AD_sheath_kA": round(I_AD_sheath_kA, 3),
            "M_factor": round(M_factor, 4),
            "epsilon_non_adiabatic": round(epsilon, 4),
            "epsilon_ref12_diff_pct": round(eps_ref12_diff_pct, 1),
            "I_SC_sheath_kA": round(I_SC_sheath_kA, 2),
            "I_SC_sheath_3s_kA": round(I_SC_sheath_3s_kA, 2),
            "k_sheath_share": round(k_sheath_share, 4),
            "k_armour_share": round(k_armour_share, 4),
            "I_sheath_actual_kA": round(I_sheath_actual_kA, 3),
            "I_AD_ecc_kA": round(I_AD_ecc_kA, 3),
            "S_min_ecc_mm2": round(S_min_ecc_mm2, 1),
            "theta_actual_ecc_C": round(theta_actual_ecc_C, 1),
            "F_trefoil_kN_m": round(F_trefoil_kN_m, 2),
            "F_flat_kN_m": round(F_flat_kN_m, 2),
            "F_per_cleat_kN": round(F_per_cleat_kN, 2),
            "L_cleat_max_m": round(L_cleat_max_m, 2),
        },
        checks=checks, formula_trace=formula_trace, remediations=remediations, warnings=warnings,
        conclusion_vi=conclusion,
        downstream_exports={
            "route_type": inp.route_type,
            "k_r_sheath_share": round(k_sheath_share, 4),
            "I_SC_sheath_kA": round(I_SC_sheath_kA, 2),
            "S_min_ecc_mm2": round(S_min_ecc_mm2, 1),
        },
    )


def sweep_m03(req: SweepRequest) -> SweepResponse:
    base = M03Input(**req.base_inputs)
    I_req_base = max(base.Isc_3p_kA, base.Isc_1p_kA, base.Ik2E_kA)

    # Chart 1: PL5 I_AD(t) & PL6 I_SC(t) vs sweep parameter (default t_fault_s 0.1..3.0 s)
    xs = [req.x_min + i * (req.x_max - req.x_min) / (req.steps - 1) for i in range(req.steps)]
    cond_vals, sheath_vals = [], []
    for x in xs:
        d = base.model_dump()
        d[req.param_x] = max(0.05, x)
        r = calculate_m03(M03Input(**d))
        cond_vals.append(r.outputs["I_AD_cond_kA"])
        sheath_vals.append(r.outputs["I_SC_sheath_kA"])

    # Chart 2: PL5 Actual Conductor Temperature theta_actual(I_req) vs red limit theta_f (250°C)
    mat_c = IEC_60949_MATERIALS[base.conductor_material]
    base_res = calculate_m03(base)
    i_max_chart = max(I_req_base * 1.4, float(base_res.outputs["I_AD_cond_kA"]) * 1.15, 10.0)
    i_grid = [round(i_max_chart * k / 16.0, 2) for k in range(1, 17)]
    theta_curve = [
        round(
            _calc_theta_actual(
                base.theta_i_cond_C,
                float(mat_c["beta"]),
                iv,
                base.t_fault_s,
                base.S_cond_mm2,
                float(mat_c["K_iec60949"]),
            ),
            1,
        )
        for iv in i_grid
    ]

    # Chart 3: PL9 Dynamic Cleat Force F_cleat (kN) vs i_peak (kA)
    ip_grid = [round(20.0 + i * 10.0, 1) for i in range(13)]
    f_tref, f_flat = [], []
    for ip_val in ip_grid:
        d2 = base.model_dump()
        d2["i_peak_kA"] = ip_val
        r2 = calculate_m03(M03Input(**d2))
        f_tref.append(round(r2.outputs["F_trefoil_kN_m"] * base.cleat_spacing_m, 2))
        f_flat.append(round(r2.outputs["F_flat_kN_m"] * base.cleat_spacing_m, 2))

    return SweepResponse(
        module_id="M03",
        chart_title=f"1. PL5/PL6: Đường cong Ổn định nhiệt I_AD(t) & I_SC(t) theo {req.param_x} (IEC 60949)",
        x_label=req.param_x,
        y_label="Dòng chịu đựng (kA)",
        x_values=[round(x, 3) for x in xs],
        series=[
            SweepSeries(name="Lõi dẫn I_AD (kA)", unit="kA", data=cond_vals, color="#2563eb"),
            SweepSeries(name="Vỏ/Màn chắn I_SC (kA)", unit="kA", data=sheath_vals, color="#0ea5e9"),
        ],
        thresholds=[
            SweepThreshold(name=f"I_req ({I_req_base:.2f} kA)", value=I_req_base, unit="kA", color="#ef4444"),
            SweepThreshold(name=f"Isc chạm đất ({base.Isc_earth_kA:.2f} kA)", value=base.Isc_earth_kA, unit="kA", color="#f59e0b"),
        ],
        extra_charts=[
            {
                "title": f"2. PL5: Nhiệt độ thực tế lõi dẫn θ_actual(I_req) tại t={base.t_fault_s}s (vạch đỏ {base.theta_f_cond_C:.0f}°C)",
                "x_label": "Dòng ngắn mạch I_req (kA)",
                "y_label": "Nhiệt độ lõi (°C)",
                "x_values": i_grid,
                "series": [
                    {"name": f"θ_actual ({base.conductor_material} {base.S_cond_mm2:.0f}mm²)", "data": theta_curve, "color": "#dc2626"},
                ],
                "thresholds": [
                    {"name": f"Giới hạn θ_f = {base.theta_f_cond_C:.0f}°C (XLPE)", "value": base.theta_f_cond_C, "unit": "°C", "color": "#b91c1c"},
                ],
            },
            {
                "title": f"3. PL9: Lực điện động trên 1 Kẹp cáp F_cleat (kN) theo i_p (L_kẹp={base.cleat_spacing_m}m)",
                "x_label": "i_p (kA)",
                "y_label": "Lực / kẹp (kN)",
                "x_values": ip_grid,
                "series": [
                    {"name": "Tam giác (Trefoil) kN", "data": f_tref, "color": "#dc2626"},
                    {"name": "Phẳng (Flat) kN", "data": f_flat, "color": "#d97706"},
                ],
                "thresholds": [{"name": f"Tải kẹp {base.cleat_rating_kN} kN", "value": base.cleat_rating_kN, "unit": "kN", "color": "#16a34a"}],
            },
        ],
    )
