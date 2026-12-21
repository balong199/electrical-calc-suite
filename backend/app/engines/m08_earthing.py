"""
WB08 / M08 (v3.1) — Comprehensive Wind Turbine (Onshore / Nearshore / Offshore) & Substation Earthing Design
Standards: IEC 61400-24:2019, IEEE Std 80-2013, IEEE Std 81, DNV-RP-B401, QCVN 26:2025/BCT.
Preserves BUG-09 & BUG-10 fixes and adds full 5-Tab multi-environment physics:
  1. Wenner 4-Pin 2-Layer Soil Model (Sunde/Stefanescu)
  2. Onshore: Foundation Ring + Square Grid with Schwarz Mutual Resistance R_m (IEEE 80 Eq. 53) + Rods/Deep Wells
  3. Nearshore / Intertidal: High Pile Cap (RC Concrete / Steel Pipe) at Low Tide (h=0) & High Tide + Galvanic Guard
  4. Offshore: Monopile / Jacket with Coating Breakdown f_bare (DNV-RP-B401) + Sea GPR + GACP + Eq. 37 Bonding
  5. Substation IEEE 80-2013 & Multi-Site Summary
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.core.standards_db import QCVN_26_2025
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries, SweepThreshold,
    safe_div, safe_log, safe_sqrt,
)


def _wenner_apparent_rho(a_m: float, rho1: float, rho2: float, h1: float) -> float:
    """IEEE Std 81 / Sunde 2-layer apparent resistivity for Wenner 4-pin spacing a (m)."""
    if a_m <= 0 or h1 <= 0:
        return rho1
    K = safe_div(rho2 - rho1, rho2 + rho1, 0.0)
    K = max(-0.98, min(0.98, K))
    series_sum = 0.0
    for n in range(1, 13):
        ratio = 2.0 * n * h1 / a_m
        term = (1.0 / math.sqrt(1.0 + ratio * ratio)) - (1.0 / math.sqrt(4.0 + ratio * ratio))
        series_sum += (K ** n) * term
    return max(0.1, rho1 * (1.0 + 4.0 * series_sum))


def _ieee80_eq37_amin_mm2(I_fault_kA: float, t_c_s: float, T_m_C: float = 1083.0, T_a_C: float = 40.0) -> float:
    """IEEE Std 80-2013 Eq. 37 minimum copper conductor cross-section (mm²) for thermal stability."""
    if I_fault_kA <= 0 or t_c_s <= 0:
        return 0.0
    # Soft-drawn annealed copper (IEEE 80 Table 1): alpha_r=0.00393, rho_r=1.7241 uOhm-cm, K0=234, TCAP=3.42 J/(cm3*C)
    alpha_r = 0.00393
    rho_r = 1.7241
    K_0 = 234.0
    tcap = 3.42
    denom = safe_log(1.0 + safe_div(T_m_C - T_a_C, K_0 + T_a_C, 1.0), 0.5)
    k_factor = safe_sqrt(safe_div(t_c_s * alpha_r * rho_r * 1e4 / tcap, denom, 1.0))
    # I_fault in kA -> Eq. 37 gives A in mm² directly when using kA with factor 1/1.974 (~5.07 mm²/kA·√s for Cu 1083°C)
    return max(0.0, I_fault_kA * k_factor)


class EarthingSiteItem(BaseModel):
    site_id: str = Field("TB2")
    design_mode: Literal[
        "wtg_foundation",
        "onshore_ring_square_grid",
        "nearshore_high_pile",
        "offshore_monopile_jacket",
        "substation_grid",
        "substation_ieee80",
    ] = Field("onshore_ring_square_grid")
    geology_id: str = Field("GEO-TB2")
    rho_1_ohm_m: float = Field(180.0, gt=0)
    rho_2_ohm_m: float = Field(260.0, gt=0)
    h_layer1_m: float = Field(4.0, gt=0.2)
    L_x_m: float = Field(22.0, gt=1.0)
    L_y_m: float = Field(22.0, gt=1.0)
    D_spacing_m: float = Field(4.4, gt=0.5)
    n_rods: int = Field(12, ge=0)
    n_deep_wells: int = Field(1, ge=0)
    L_well_m: float = Field(30.0, gt=1.0)
    I_fault_kA: float = Field(8.47, ge=0)
    S_f: float = Field(0.60, gt=0.05, le=1.0)
    t_s_s: float = Field(0.5, gt=0.05, le=5.0)


class M08Input(BaseModel):
    design_mode: Literal[
        "wtg_foundation",
        "onshore_ring_square_grid",
        "nearshore_high_pile",
        "offshore_monopile_jacket",
        "substation_grid",
        "substation_ieee80",
    ] = Field("wtg_foundation")
    turbine_id: str = Field("TB1")
    geology_id: str = Field("GEO-TB1-2Layer")

    # Tab 1: Wenner 4-Pin 2-Layer Soil
    rho_1_ohm_m: float = Field(147.0, gt=0)
    rho_2_ohm_m: float = Field(220.0, gt=0)
    h_layer1_m: float = Field(4.0, gt=0.2)
    wenner_spacings_m: List[float] = Field(default_factory=lambda: [1.0, 2.0, 4.0, 8.0, 16.0, 32.0])
    wenner_rho_measured: List[float] = Field(default_factory=lambda: [148.0, 152.0, 164.0, 185.0, 204.0, 214.0])

    # Tab 2: Onshore Ring + Square Grid + Rods + Deep Wells
    include_foundation_ring: bool = Field(True)
    r_ring_m: float = Field(9.0, gt=1.0, le=30.0)
    include_square_grid: bool = Field(True)
    rho_s_surface_ohm_m: float = Field(3000.0, gt=0)
    h_s_surface_m: float = Field(0.08, ge=0.0, le=1.0)
    L_x_m: float = Field(22.0, gt=1.0)
    L_y_m: float = Field(22.0, gt=1.0)
    D_spacing_m: float = Field(4.4, gt=0.5)
    h_depth_m: float = Field(0.8, gt=0.2, le=5.0)
    d_cond_m: float = Field(0.012, gt=0.002, le=0.05)
    n_rods: int = Field(12, ge=0)
    L_rod_m: float = Field(2.4, gt=0.5)
    d_rod_m: float = Field(0.016, gt=0.005)
    n_deep_wells: int = Field(1, ge=0)
    L_well_m: float = Field(30.0, gt=1.0)
    d_well_m: float = Field(0.11, gt=0.02)

    # Fault & Human Safety Parameters (Shared across Onshore / Nearshore / Offshore / TBA)
    I_fault_kA: float = Field(8.47, ge=0)
    S_f: float = Field(0.60, gt=0.05, le=1.0)
    D_f: float = Field(1.02, ge=1.0, le=1.6)
    t_s_s: float = Field(1.0, gt=0.05, le=5.0)
    body_weight_kg: Literal[50, 70] = Field(50)

    # Tab 3: Nearshore / Intertidal High Pile Cap (BTCT / Steel Pipe)
    nearshore_pile_type: Literal["rc_concrete", "steel_pipe"] = Field("rc_concrete")
    nearshore_n_piles: int = Field(12, ge=1, le=64)
    nearshore_D_pile_m: float = Field(1.2, gt=0.1, le=5.0)
    nearshore_D_rebar_m: float = Field(1.0, gt=0.05, le=4.8)
    nearshore_L_emb_m: float = Field(35.0, gt=1.0, le=100.0)
    nearshore_rho_mud_ohm_m: float = Field(25.0, gt=0.5)
    nearshore_rho_conc_ohm_m: float = Field(200.0, gt=10.0)
    nearshore_rho_sw_ohm_m: float = Field(0.5, gt=0.05)
    nearshore_h_tide_max_m: float = Field(4.0, ge=0.0, le=20.0)
    nearshore_eta_group: float = Field(0.65, gt=0.1, le=1.0)
    nearshore_material: Literal["galvanized_steel", "ss316l", "bare_copper"] = Field("galvanized_steel")

    # Tab 4: Offshore Monopile / Jacket (DNV-RP-B401)
    offshore_type: Literal["monopile", "jacket"] = Field("monopile")
    offshore_D_m: float = Field(7.0, gt=0.5, le=16.0)
    offshore_n_legs: int = Field(4, ge=1, le=8)
    offshore_eta_leg: float = Field(0.75, gt=0.2, le=1.0)
    offshore_h_water_m: float = Field(25.0, ge=0.0, le=120.0)
    offshore_L_emb_m: float = Field(30.0, gt=1.0, le=90.0)
    offshore_rho_sw_ohm_m: float = Field(0.25, gt=0.05)
    offshore_rho_sb_ohm_m: float = Field(10.0, gt=0.2)
    offshore_f_bare: float = Field(0.15, ge=0.05, le=1.0)
    offshore_k_mut: float = Field(1.10, ge=1.0, le=1.5)
    offshore_gacp_compatible: bool = Field(True)

    # Multi-Site Custom List (TB2..TBn, TBA)
    extra_sites: List[EarthingSiteItem] = Field(default_factory=list)


def _compute_nearshore(inp: M08Input, I_G_A: float, h_override: Optional[float] = None, rho_mud_override: Optional[float] = None) -> Dict[str, Any]:
    h_tide = inp.nearshore_h_tide_max_m if h_override is None else max(0.0, h_override)
    rho_mud = inp.nearshore_rho_mud_ohm_m if rho_mud_override is None else max(0.5, rho_mud_override)
    L_emb = inp.nearshore_L_emb_m
    D_p = inp.nearshore_D_pile_m
    D_reb = min(D_p * 0.96, inp.nearshore_D_rebar_m)

    # Low tide (h_0 = 0 m — worst case, fully in mud)
    term_mud = max(0.5, safe_log(8.0 * L_emb / D_p, 2.0) - 1.0)
    R_sb_1 = safe_div(rho_mud, 2.0 * math.pi * L_emb) * term_mud
    R_conc_1 = 0.0
    if inp.nearshore_pile_type == "rc_concrete":
        R_conc_1 = safe_div(inp.nearshore_rho_conc_ohm_m, 2.0 * math.pi * L_emb) * safe_log(max(1.02, D_p / D_reb), 0.02)
    R_1_low = R_sb_1 + R_conc_1
    R_low_tide = safe_div(R_1_low, inp.nearshore_n_piles * inp.nearshore_eta_group, R_1_low)

    # High tide (h_0 = h_tide >= 0.2 m)
    if h_tide >= 0.2:
        R_sw_1 = safe_div(inp.nearshore_rho_sw_ohm_m, 2.0 * math.pi * h_tide) * safe_log(max(1.2, 4.0 * h_tide / D_p), 0.2)
        R_1_high = safe_div(R_sw_1 * R_1_low, R_sw_1 + R_1_low, R_1_low)
    else:
        R_sw_1 = None
        R_1_high = R_1_low
    R_high_tide = safe_div(R_1_high, inp.nearshore_n_piles * inp.nearshore_eta_group, R_1_high)
    gpr_low = I_G_A * R_low_tide
    gpr_high = I_G_A * R_high_tide
    galvanic_alert = inp.nearshore_material == "bare_copper"

    return {
        "pile_type": inp.nearshore_pile_type,
        "R_sb_1_ohm": round(R_sb_1, 4),
        "R_conc_1_ohm": round(R_conc_1, 4),
        "R_1_low_ohm": round(R_1_low, 4),
        "R_sw_1_ohm": round(R_sw_1, 4) if R_sw_1 is not None else None,
        "R_low_tide_ohm": round(R_low_tide, 4),
        "R_high_tide_ohm": round(R_high_tide, 4),
        "GPR_low_tide_V": round(gpr_low, 1),
        "GPR_high_tide_V": round(gpr_high, 1),
        "galvanic_alert": galvanic_alert,
        "material": inp.nearshore_material,
    }


def _compute_offshore(inp: M08Input, I_G_A: float, A_min_mm2: float, h_override: Optional[float] = None, f_bare_override: Optional[float] = None) -> Dict[str, Any]:
    h_w = inp.offshore_h_water_m if h_override is None else max(0.0, h_override)
    f_bare = inp.offshore_f_bare if f_bare_override is None else max(0.05, min(1.0, f_bare_override))
    D = inp.offshore_D_m
    L_emb = inp.offshore_L_emb_m

    term_sb = max(0.5, safe_log(max(2.0, 8.0 * L_emb / D), 1.5) - 1.0)
    R_sb = safe_div(inp.offshore_rho_sb_ohm_m, 2.0 * math.pi * L_emb) * term_sb

    if h_w >= 0.2:
        R_sw = safe_div(inp.offshore_rho_sw_ohm_m, 2.0 * math.pi * h_w * f_bare) * safe_log(max(1.2, 4.0 * h_w / D), 0.2)
        R_mp_leg = safe_div(1.0, safe_div(1.0, R_sw) + safe_div(1.0, R_sb), R_sb) * inp.offshore_k_mut
    else:
        R_sw = None
        R_mp_leg = R_sb * inp.offshore_k_mut

    if inp.offshore_type == "jacket":
        R_offshore = safe_div(R_mp_leg, inp.offshore_n_legs * inp.offshore_eta_leg, R_mp_leg)
    else:
        R_offshore = R_mp_leg

    gpr_sea = I_G_A * R_offshore
    return {
        "offshore_type": inp.offshore_type,
        "R_sw_ohm": round(R_sw, 5) if R_sw is not None else None,
        "R_sb_ohm": round(R_sb, 5),
        "R_mp_leg_ohm": round(R_mp_leg, 5),
        "R_offshore_ohm": round(R_offshore, 5),
        "GPR_sea_V": round(gpr_sea, 1),
        "A_min_bonding_mm2": round(A_min_mm2, 1),
        "f_bare": round(f_bare, 3),
        "gacp_compatible": inp.offshore_gacp_compatible,
    }


def calculate_m08(inp: M08Input) -> ModuleCalcResponse:
    warnings: List[str] = []

    # 1. Wenner 2-Layer Soil Model (Tab 1)
    spacings = inp.wenner_spacings_m or [1.0, 2.0, 4.0, 8.0, 16.0, 32.0]
    measured = inp.wenner_rho_measured or [inp.rho_1_ohm_m] * len(spacings)
    n_pts = min(len(spacings), len(measured))
    wenner_model = [round(_wenner_apparent_rho(spacings[i], inp.rho_1_ohm_m, inp.rho_2_ohm_m, inp.h_layer1_m), 2) for i in range(n_pts)]
    sq_err = [((wenner_model[i] - measured[i]) / max(1.0, measured[i])) ** 2 for i in range(n_pts)]
    wenner_rms_pct = round(safe_sqrt(sum(sq_err) / max(1, n_pts)) * 100.0, 2)
    reflection_K = round(safe_div(inp.rho_2_ohm_m - inp.rho_1_ohm_m, inp.rho_2_ohm_m + inp.rho_1_ohm_m), 4)

    # 2. Onshore Ring + Square Grid + Rods + Deep Wells (Tab 2 & Tab 5 TBA)
    A_m2 = inp.L_x_m * inp.L_y_m
    L_p_m = 2.0 * (inp.L_x_m + inp.L_y_m)
    w1 = min(1.0, inp.h_layer1_m / max(safe_sqrt(A_m2 / math.pi), 0.5))
    rho_eff = w1 * inp.rho_1_ohm_m + (1.0 - w1) * inp.rho_2_ohm_m

    C_s = max(0.2, min(1.0, 1.0 - safe_div(0.09 * (1.0 - safe_div(inp.rho_1_ohm_m, inp.rho_s_surface_ohm_m)), 2.0 * inp.h_s_surface_m + 0.09))) if inp.h_s_surface_m > 0 else 1.0
    k_body = 0.116 if inp.body_weight_kg == 50 else 0.157
    U_tx_V = (1000.0 + 1.5 * C_s * inp.rho_s_surface_ohm_m) * safe_div(k_body, safe_sqrt(inp.t_s_s))
    U_b_V = (1000.0 + 6.0 * C_s * inp.rho_s_surface_ohm_m) * safe_div(k_body, safe_sqrt(inp.t_s_s))

    # Conductor sizing (IEEE 80 Eq. 37)
    A_min_mm2 = _ieee80_eq37_amin_mm2(inp.I_fault_kA, inp.t_s_s)

    nx = max(2, int(round(inp.L_x_m / inp.D_spacing_m)) + 1)
    ny = max(2, int(round(inp.L_y_m / inp.D_spacing_m)) + 1)
    L_ring_m = (2.0 * math.pi * inp.r_ring_m) if inp.include_foundation_ring else 0.0
    L_grid_m = (nx * inp.L_y_m + ny * inp.L_x_m) if inp.include_square_grid else 0.0
    L_c_m = max(10.0, L_ring_m + L_grid_m)
    L_R_m = inp.n_rods * inp.L_rod_m
    L_T_m = L_c_m + L_R_m

    R_grid_sverak = rho_eff * (safe_div(1.0, L_T_m) + safe_div(1.0, safe_sqrt(20.0 * A_m2)) * (1.0 + safe_div(1.0, 1.0 + inp.h_depth_m * safe_sqrt(20.0 / A_m2))))

    # Schwarz Eq. 53 with Mutual Resistance R_m (BUG-09 FIX: k2 = -0.15*(L/W) + 5.5)
    L_max, W_min = max(inp.L_x_m, inp.L_y_m), min(inp.L_x_m, inp.L_y_m)
    k1_schwarz = 1.43 - 0.04 * (L_max / W_min)
    k2_schwarz = -0.15 * (L_max / W_min) + 5.5
    a_prime = safe_sqrt(inp.d_cond_m * 2.0 * inp.h_depth_m)
    R_1_schwarz = max(0.1, (rho_eff / (math.pi * L_c_m)) * (safe_log(2.0 * L_c_m / a_prime, 1.0) + k1_schwarz * safe_div(L_c_m, safe_sqrt(A_m2)) - k2_schwarz))

    R_2_schwarz = None
    R_m_schwarz = 0.0
    R_schwarz_combined = R_1_schwarz
    if inp.n_rods > 0:
        b_rod = inp.d_rod_m / 2.0
        term_r2 = max(0.5, safe_log(4.0 * inp.L_rod_m / b_rod, 2.0) - 1.0 + safe_div(2.0 * k1_schwarz * inp.L_rod_m, safe_sqrt(A_m2)) * ((safe_sqrt(float(inp.n_rods)) - 1.0) ** 2))
        R_2_schwarz = max(0.1, safe_div(rho_eff, 2.0 * math.pi * inp.n_rods * inp.L_rod_m) * term_r2)
        R_m_schwarz = max(0.0, (rho_eff / (math.pi * L_c_m)) * (safe_log(2.0 * L_c_m / inp.L_rod_m, 1.0) + k1_schwarz * safe_div(L_c_m, safe_sqrt(A_m2)) - k2_schwarz + 1.0))
        R_m_schwarz = min(R_m_schwarz, 0.92 * min(R_1_schwarz, R_2_schwarz))
        denom_sch = R_1_schwarz + R_2_schwarz - 2.0 * R_m_schwarz
        if denom_sch > 1e-6:
            R_schwarz_combined = max(0.05, (R_1_schwarz * R_2_schwarz - R_m_schwarz ** 2) / denom_sch)

    R_well_single = R_well_buggy = None
    well_red_pct = 0.0
    R_onshore = min(R_grid_sverak, R_schwarz_combined) if inp.n_rods > 0 else R_grid_sverak
    if inp.n_deep_wells > 0:
        # BUG-09 FIX: ln(8*L/d) - 1 (NOT ln((8*L/d)-1))
        term_ok = max(0.5, safe_log(8.0 * inp.L_well_m / inp.d_well_m, 2.0) - 1.0)
        term_bad = max(0.5, safe_log(8.0 * inp.L_well_m / inp.d_well_m - 1.0, 2.0))
        R_well_single = safe_div(inp.rho_2_ohm_m, 2.0 * math.pi * inp.L_well_m) * term_ok
        R_well_buggy = safe_div(inp.rho_2_ohm_m, 2.0 * math.pi * inp.L_well_m) * term_bad
        well_red_pct = safe_div(R_well_buggy - R_well_single, R_well_buggy) * 100.0
        R_wp = R_well_single / inp.n_deep_wells
        R_onshore = safe_div(R_onshore * R_wp, R_onshore + R_wp, R_onshore)
        warnings.append("Lưu ý (BUG-09): Bỏ qua tương hỗ giữa giếng khoan sâu và lưới móng có thể gây sai số 15–30%; cần đối chiếu mô phỏng 3D ở bước BVTC.")

    # BUG-10 FIX: h_0 = 1.0m, Ki = 0.644 + 0.148*n, explicit Sf * Df
    I_G_A = inp.I_fault_kA * 1e3 * inp.S_f * inp.D_f
    GPR_onshore_V = I_G_A * R_onshore
    n_eff = max(2.0, (2.0 * L_c_m / L_p_m) * safe_sqrt(L_p_m / (4.0 * safe_sqrt(A_m2))))
    h_0 = 1.0
    K_i = 0.644 + 0.148 * n_eff
    K_h = safe_sqrt(1.0 + inp.h_depth_m / h_0)
    K_ii = 1.0 if inp.n_rods > 0 else safe_div(1.0, (2.0 * n_eff) ** (2.0 / n_eff), 1.0)

    Km = max(0.15, (1.0 / (2.0 * math.pi)) * (safe_log((inp.D_spacing_m ** 2) / (16.0 * inp.h_depth_m * inp.d_cond_m) + ((inp.D_spacing_m + 2.0 * inp.h_depth_m) ** 2) / (8.0 * inp.D_spacing_m * inp.d_cond_m) - inp.h_depth_m / (4.0 * inp.d_cond_m), 1.0) + (K_ii / K_h) * safe_log(8.0 / (math.pi * (2.0 * n_eff - 1.0)), 0.1)))
    Ks = max(0.10, (1.0 / math.pi) * (safe_div(1.0, 2.0 * inp.h_depth_m) + safe_div(1.0, inp.D_spacing_m + inp.h_depth_m) + safe_div(1.0 - 0.5 ** (n_eff - 2.0), inp.D_spacing_m)))

    L_M_m = L_c_m + (1.55 + 1.22 * safe_div(inp.L_rod_m, safe_sqrt(inp.L_x_m ** 2 + inp.L_y_m ** 2))) * L_R_m if L_R_m > 0 else L_c_m
    L_S_m = 0.75 * L_c_m + 0.85 * L_R_m
    E_m_V = safe_div(rho_eff * Km * K_i * I_G_A, L_M_m)
    E_s_V = safe_div(rho_eff * Ks * K_i * I_G_A, L_S_m)

    # 3. Nearshore / Intertidal (Tab 3)
    nearshore = _compute_nearshore(inp, I_G_A)
    if nearshore["galvanic_alert"]:
        warnings.insert(0, "CẢNH BÁO ĐỎ ĂN MÒN GALVANIC (DNV-RP-B401): CẤM dùng Đồng trần (Bare Copper) nối chung cọc thép trong nước mặn/bãi triều! Đổi sang Thép mạ kẽm nhúng nóng hoặc Inox 316L.")

    # 4. Offshore Monopile / Jacket (Tab 4)
    offshore = _compute_offshore(inp, I_G_A, A_min_mm2)

    # Select active primary R_total, GPR, checks based on design_mode
    is_substation = inp.design_mode in ("substation_grid", "substation_ieee80")
    is_nearshore = inp.design_mode == "nearshore_high_pile"
    is_offshore = inp.design_mode == "offshore_monopile_jacket"

    if is_nearshore:
        R_total = nearshore["R_low_tide_ohm"]
        GPR_V = nearshore["GPR_low_tide_V"]
        checks = [
            CheckItem(code="WB08-NS-LOW", name="Gần bờ: R_đất Triều kiệt (h=0m, xấu nhất)", value=nearshore["R_low_tide_ohm"], limit=4.0, unit="Ω", utilization_pct=round(safe_div(nearshore["R_low_tide_ohm"], 4.0) * 100.0, 1), status="PASS" if nearshore["R_low_tide_ohm"] <= 4.0 else "FAIL", standard="IEC 61400-24 / QCVN 26:2025", message=f"Triều kiệt R = {nearshore['R_low_tide_ohm']} Ω (Triều cường {nearshore['R_high_tide_ohm']} Ω)."),
            CheckItem(code="WB08-NS-HIGH", name="Gần bờ: R_đất Triều cường (ngâm nước)", value=nearshore["R_high_tide_ohm"], limit=4.0, unit="Ω", utilization_pct=round(safe_div(nearshore["R_high_tide_ohm"], 4.0) * 100.0, 1), status="PASS" if nearshore["R_high_tide_ohm"] <= 4.0 else "FAIL", standard="IEC 61400-24", message=f"Mực triều h_max = {inp.nearshore_h_tide_max_m} m."),
            CheckItem(code="WB08-GALVANIC", name="Tương thích chống ăn mòn Galvanic (Nước mặn)", value=0.0 if nearshore["galvanic_alert"] else 1.0, limit=1.0, unit="OK", utilization_pct=100.0 if not nearshore["galvanic_alert"] else 200.0, status="FAIL" if nearshore["galvanic_alert"] else "PASS", standard="DNV-RP-B401", message="CẤM đồng trần trong nước mặn!" if nearshore["galvanic_alert"] else f"Vật liệu {inp.nearshore_material} tương thích tốt."),
            CheckItem(code="WB08-AMIN", name="Tiết diện dây đẳng thế tối thiểu (Eq. 37)", value=round(A_min_mm2, 1), limit=round(math.pi * ((inp.d_cond_m * 1000.0) / 2.0) ** 2, 1), unit="mm²", utilization_pct=round(safe_div(A_min_mm2, max(1.0, math.pi * ((inp.d_cond_m * 1000.0) / 2.0) ** 2)) * 100.0, 1), status="PASS" if A_min_mm2 <= math.pi * ((inp.d_cond_m * 1000.0) / 2.0) ** 2 else "WARN", standard="IEEE Std 80 Eq. 37", message=f"A_min = {A_min_mm2:.1f} mm²."),
        ]
    elif is_offshore:
        R_total = offshore["R_offshore_ohm"]
        GPR_V = offshore["GPR_sea_V"]
        checks = [
            CheckItem(code="WB08-OFF-R", name=f"Ngoài khơi ({inp.offshore_type.upper()}): Điện trở nối đất", value=offshore["R_offshore_ohm"], limit=4.0, unit="Ω", utilization_pct=round(safe_div(offshore["R_offshore_ohm"], 4.0) * 100.0, 1), status="PASS" if offshore["R_offshore_ohm"] <= 4.0 else "FAIL", standard="IEC 61400-24 / DNV-RP-B401", message=f"R_offshore = {offshore['R_offshore_ohm']} Ω (f_bare={inp.offshore_f_bare})."),
            CheckItem(code="WB08-OFF-GPR", name="GPR bề mặt biển (An toàn tàu CTV & Thợ lặn)", value=offshore["GPR_sea_V"], limit=500.0, unit="V", utilization_pct=round(safe_div(offshore["GPR_sea_V"], 500.0) * 100.0, 1), status="PASS" if offshore["GPR_sea_V"] <= 500.0 else "WARN", standard="DNV-RP-B401 / IEC 61400-24", message=f"GPR_sea = {offshore['GPR_sea_V']} V @ I_G = {I_G_A:.0f} A."),
            CheckItem(code="WB08-OFF-GACP", name="Phối hợp Anode hy sinh GACP (DNV-RP-B401)", value=1.0 if inp.offshore_gacp_compatible else 0.0, limit=1.0, unit="OK", utilization_pct=100.0 if inp.offshore_gacp_compatible else 200.0, status="PASS" if inp.offshore_gacp_compatible else "FAIL", standard="DNV-RP-B401", message="Đạt phối hợp GACP." if inp.offshore_gacp_compatible else "Cần tách điện hóa / kiểm tra tương thích GACP."),
            CheckItem(code="WB08-AMIN", name="Tiết diện dây đẳng thế sàn TP (Eq. 37)", value=round(A_min_mm2, 1), limit=round(math.pi * ((inp.d_cond_m * 1000.0) / 2.0) ** 2, 1), unit="mm²", utilization_pct=round(safe_div(A_min_mm2, max(1.0, math.pi * ((inp.d_cond_m * 1000.0) / 2.0) ** 2)) * 100.0, 1), status="PASS" if A_min_mm2 <= math.pi * ((inp.d_cond_m * 1000.0) / 2.0) ** 2 else "WARN", standard="IEEE Std 80 Eq. 37", message=f"A_min = {A_min_mm2:.1f} mm²."),
        ]
    else:
        R_total = R_onshore
        GPR_V = GPR_onshore_V
        r_lim = QCVN_26_2025["earthing_substation_ohm"] if is_substation else QCVN_26_2025["earthing_oem_wtg_ohm"]
        checks = [
            CheckItem(code="WB08-R-OEM", name="Điện trở nối đất TBA (≤ 0.5 Ω)" if is_substation else "Điện trở nối đất R_g vs OEM (≤ 10 Ω)", value=round(R_total, 3), limit=r_lim, unit="Ω", utilization_pct=round(safe_div(R_total, r_lim) * 100.0, 1), status="PASS" if R_total <= r_lim else "FAIL", standard="IEC 61400-24 / QCVN 26:2025", message=f"R_g ({inp.turbine_id}) = {R_total:.3f} Ω (Schwarz R_m={R_m_schwarz:.3f} Ω)."),
        ]
        if not is_substation:
            checks.append(CheckItem(code="WB08-R-4OHM", name="Mục tiêu nội bộ Tuabin (< 4.0 Ω)", value=round(R_total, 3), limit=4.0, unit="Ω", utilization_pct=round(safe_div(R_total, 4.0) * 100.0, 1), status="PASS" if R_total < 4.0 else "WARN", standard="Mục tiêu Thiết kế ĐG", message=f"R_g = {R_total:.3f} Ω vs < 4.0 Ω."))
        checks.extend([
            CheckItem(code="WB08-EM", name="Điện áp tiếp xúc Em vs Cho phép U_tx", value=round(E_m_V, 1), limit=round(U_tx_V, 1), unit="V", utilization_pct=round(safe_div(E_m_V, U_tx_V) * 100.0, 1), status="PASS" if E_m_V <= U_tx_V else "FAIL", standard="IEEE Std 80-2013 (BUG-10)", message=f"Em = {E_m_V:.1f} V vs U_tx,{inp.body_weight_kg} = {U_tx_V:.1f} V."),
            CheckItem(code="WB08-ES", name="Điện áp bước Es vs Cho phép U_b", value=round(E_s_V, 1), limit=round(U_b_V, 1), unit="V", utilization_pct=round(safe_div(E_s_V, U_b_V) * 100.0, 1), status="PASS" if E_s_V <= U_b_V else "FAIL", standard="IEEE Std 80-2013", message=f"Es = {E_s_V:.1f} V vs U_b,{inp.body_weight_kg} = {U_b_V:.1f} V."),
        ])
        if nearshore["galvanic_alert"]:
            checks.append(CheckItem(code="WB08-GALVANIC", name="Cảnh báo Ăn mòn Đồng–Thép bãi triều", value=0.0, limit=1.0, unit="OK", utilization_pct=200.0, status="FAIL", standard="DNV-RP-B401", message="CẤM đồng trần trong nước mặn!"))

    remediations: List[RemediationTier] = []
    if any(c.status == "FAIL" for c in checks) or nearshore["galvanic_alert"]:
        if nearshore["galvanic_alert"]:
            remediations = [
                RemediationTier(level=1, title="Đổi vật liệu tiếp địa bãi triều sang Inox 316L / Thép mạ kẽm", description="Loại bỏ nguy cơ ăn mòn Galvanic Đồng–Thép trong nước mặn theo DNV-RP-B401.", action_params={"nearshore_material": "ss316l"}),
                RemediationTier(level=2, title="Tăng số cọc hoặc chiều dài ngàm cọc bãi triều", description="Hạ điện trở tại kịch bản Triều kiệt h_0 = 0 m.", action_params={"nearshore_L_emb_m": inp.nearshore_L_emb_m + 5.0}),
                RemediationTier(level=3, title="Bổ sung bảo vệ Catốt (Anode hy sinh GACP)", description="Phối hợp điện hóa cho kết cấu đài cọc cao vùng ven biển.", action_params={"offshore_gacp_compatible": True}),
            ]
        else:
            remediations = [
                RemediationTier(level=1, title="Rút ngắn thời gian cắt t_s ≤ 0.35 s & cập nhật S_f qua màn chắn cáp", description="Giảm t_s từ 1.0s xuống 0.35s nâng ngưỡng U_tx/U_b lên 1.69 lần.", action_params={"t_s_s": 0.35, "S_f": max(0.35, round(inp.S_f * 0.75, 2))}),
                RemediationTier(level=2, title="Tăng mật độ ô lưới (D = 2.0 m) & rải lớp đá dăm h_s = 0.15 m", description="Thu hẹp ô lưới và rải lớp đá dăm 3000 Ω·m dày 15 cm giảm mạnh Em.", action_params={"D_spacing_m": 2.0, "h_s_surface_m": 0.15}),
                RemediationTier(level=3, title="Bổ sung giếng khoan sâu & liên kết vòng móng + lưới vuông", description="Khoan thêm giếng sâu kèm GEM/San-Earth và nối đẳng thế.", action_params={"n_deep_wells": inp.n_deep_wells + 2, "include_foundation_ring": True}),
            ]

    formula_trace = [
        FormulaStep(step="1. Ngưỡng an toàn IEEE Std 80-2013 & Cỡ dây Eq. 37", latex=r"U_{tx}=(1000+1.5 C_s\rho_s)\frac{k}{\sqrt{t_s}}, \quad A_{\min}=I_f\sqrt{\frac{t_c\alpha_r\rho_r 10^4/\text{TCAP}}{\ln(1+\frac{T_m-T_a}{K_0+T_a})}}", substituted=rf"U_{{tx}}={U_tx_V:.1f}\text{{ V}}, \ U_b={U_b_V:.1f}\text{{ V}}, \ A_{{\min}}={A_min_mm2:.1f}\text{{ mm}}^2", result=f"U_tx={U_tx_V:.1f} V | A_min={A_min_mm2:.1f} mm²", standard="IEEE Std 80-2013"),
        FormulaStep(step="2. Onshore: Vòng móng + Lưới vuông có tương hỗ Rm (Schwarz Eq. 53)", latex=r"R_{\text{tot}}=\frac{R_1 R_2 - R_m^2}{R_1+R_2-2R_m}, \quad R_{\text{well}}=\frac{\rho_2}{2\pi L_w}\left[\ln\left(\frac{8L_w}{d_w}\right)-1\right]", substituted=rf"R_1={R_1_schwarz:.3f}\ \Omega, \ R_m={R_m_schwarz:.3f}\ \Omega, \ R_{{\text{{onshore}}}}={R_onshore:.3f}\ \Omega", result=f"R_onshore = {R_onshore:.3f} Ω", standard="IEEE 80 Eq. 53 / Fix BUG-09"),
        FormulaStep(step="3. Nearshore (Triều kiệt/cường) & Offshore Monopile/Jacket (DNV-RP-B401)", latex=r"R_{\text{near}}=\frac{R_{sb,1}\parallel R_{sw,1}}{N_p\eta_p}, \quad R_{\text{off}}=\left(\frac{1}{R_{sw}(f_{\text{bare}})}+\frac{1}{R_{sb}}\right)^{-1}\frac{k_{\text{mut}}}{N_{\text{leg}}\eta_{\text{leg}}}", substituted=rf"R_{{\text{{kiệt}}}}={nearshore['R_low_tide_ohm']}\ \Omega, \ R_{{\text{{cường}}}}={nearshore['R_high_tide_ohm']}\ \Omega, \ R_{{\text{{off}}}}={offshore['R_offshore_ohm']}\ \Omega", result=f"Nearshore={nearshore['R_low_tide_ohm']} Ω | Offshore={offshore['R_offshore_ohm']} Ω", standard="IEC 61400-24 / DNV-RP-B401"),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "FAIL" if any(c.status == "FAIL" for c in checks) else ("WARN" if any(c.status == "WARN" for c in checks) else "PASS")

    # Multi-site summary (primary + any user-added extra WTG / TBA sites)
    sites_summary: List[Dict[str, Any]] = [
        {
            "site_id": inp.turbine_id,
            "design_mode": inp.design_mode,
            "geology_id": inp.geology_id,
            "rho_1_ohm_m": inp.rho_1_ohm_m,
            "rho_2_ohm_m": inp.rho_2_ohm_m,
            "R_total_ohm": round(R_total, 4),
            "E_m_V": round(E_m_V, 1),
            "U_tx_V": round(U_tx_V, 1),
            "E_s_V": round(E_s_V, 1),
            "U_b_V": round(U_b_V, 1),
            "status": overall,
        }
    ]
    for es in inp.extra_sites:
        sub_inp = inp.model_copy(update={
            "turbine_id": es.site_id, "design_mode": es.design_mode, "geology_id": es.geology_id,
            "rho_1_ohm_m": es.rho_1_ohm_m, "rho_2_ohm_m": es.rho_2_ohm_m, "h_layer1_m": es.h_layer1_m,
            "L_x_m": es.L_x_m, "L_y_m": es.L_y_m, "D_spacing_m": es.D_spacing_m,
            "n_rods": es.n_rods, "n_deep_wells": es.n_deep_wells, "L_well_m": es.L_well_m,
            "I_fault_kA": es.I_fault_kA, "S_f": es.S_f, "t_s_s": es.t_s_s, "extra_sites": [],
        })
        sub_r = calculate_m08(sub_inp)
        sites_summary.append({
            "site_id": es.site_id, "design_mode": es.design_mode, "geology_id": es.geology_id,
            "rho_1_ohm_m": es.rho_1_ohm_m, "rho_2_ohm_m": es.rho_2_ohm_m,
            "R_total_ohm": sub_r.outputs["R_total_ohm"], "E_m_V": sub_r.outputs["E_m_V"],
            "U_tx_V": sub_r.outputs["U_tx_V"], "E_s_V": sub_r.outputs["E_s_V"],
            "U_b_V": sub_r.outputs["U_b_V"], "status": sub_r.overall_status,
        })

    mode_label = {
        "wtg_foundation": "Tuabin Trên bờ (Vòng móng + Lưới vuông)",
        "onshore_ring_square_grid": "Tuabin Trên bờ (Vòng móng + Lưới vuông)",
        "nearshore_high_pile": "Tuabin Gần bờ / Bãi triều (Đài cọc cao)",
        "offshore_monopile_jacket": f"Tuabin Ngoài khơi ({inp.offshore_type.upper()} — DNV-RP-B401)",
        "substation_grid": "Trạm biến áp (IEEE Std 80-2013)",
        "substation_ieee80": "Trạm biến áp (IEEE Std 80-2013)",
    }.get(inp.design_mode, inp.design_mode)

    conclusion = (
        f"[{mode_label}] Vị trí {inp.turbine_id}: R_g = {R_total:.3f} Ω (Onshore={R_onshore:.3f} Ω · Nearshore Triều kiệt={nearshore['R_low_tide_ohm']} Ω / Triều cường={nearshore['R_high_tide_ohm']} Ω · Offshore={offshore['R_offshore_ohm']} Ω), "
        f"Em = {E_m_V:.1f} V (U_tx = {U_tx_V:.1f} V), Es = {E_s_V:.1f} V (U_b = {U_b_V:.1f} V), A_min = {A_min_mm2:.1f} mm². "
        + ("KẾT LUẬN: ĐẠT an toàn IEEE Std 80-2013, IEC 61400-24 & DNV-RP-B401." if overall != "FAIL" else "KẾT LUẬN: CÓ HẠNG MỤC KHÔNG ĐẠT / CẢNH BÁO — xem chi tiết và áp dụng Gợi ý khắc phục 3 cấp.")
    )

    return ModuleCalcResponse(
        module_id="M08", wb_id="WB08", module_name="Tiếp địa Tuabin Gió (Trên bờ / Gần bờ / Ngoài khơi) & TBA", overall_status=overall,
        outputs={
            "design_mode": inp.design_mode,
            "turbine_id": inp.turbine_id, "geology_id": inp.geology_id, "rho_eff_ohm_m": round(rho_eff, 2),
            "C_s": round(C_s, 4), "U_tx_V": round(U_tx_V, 1), "U_b_V": round(U_b_V, 1),
            "A_min_mm2": round(A_min_mm2, 1),
            "L_ring_m": round(L_ring_m, 1), "L_grid_m": round(L_grid_m, 1), "L_c_m": round(L_c_m, 1),
            "R_grid_sverak_ohm": round(R_grid_sverak, 3), "R_1_schwarz_ohm": round(R_1_schwarz, 3),
            "R_2_schwarz_ohm": round(R_2_schwarz, 3) if R_2_schwarz is not None else None,
            "R_m_schwarz_ohm": round(R_m_schwarz, 3), "R_schwarz_combined_ohm": round(R_schwarz_combined, 3),
            "k2_schwarz": round(k2_schwarz, 4),
            "R_well_single_ohm": round(R_well_single, 3) if R_well_single else None,
            "R_well_buggy_ohm": round(R_well_buggy, 3) if R_well_buggy else None,
            "well_bug_reduction_pct": round(well_red_pct, 2),
            "R_onshore_ohm": round(R_onshore, 3),
            "R_total_ohm": round(R_total, 4),
            "I_G_A": round(I_G_A, 1), "GPR_V": round(GPR_V, 1), "K_i": round(K_i, 3),
            "E_m_V": round(E_m_V, 1), "E_s_V": round(E_s_V, 1),
            "wenner": {
                "spacings_m": spacings[:n_pts],
                "measured_ohm_m": measured[:n_pts],
                "model_ohm_m": wenner_model,
                "rms_error_pct": wenner_rms_pct,
                "reflection_K": reflection_K,
            },
            "nearshore": nearshore,
            "offshore": offshore,
            "sites_summary": sites_summary,
        },
        checks=checks, formula_trace=formula_trace, remediations=remediations, warnings=warnings,
        conclusion_vi=conclusion,
    )


def sweep_m08(req: SweepRequest) -> SweepResponse:
    base = M08Input(**req.base_inputs)
    base_res = calculate_m08(base)
    bo = base_res.outputs
    xs = [req.x_min + i * (req.x_max - req.x_min) / (req.steps - 1) for i in range(req.steps)]
    em_vals, utx_vals, es_vals, ub_vals = [], [], [], []
    for x in xs:
        d = base.model_dump()
        d[req.param_x] = max(0.05, x)
        r = calculate_m08(M08Input(**d))
        em_vals.append(r.outputs["E_m_V"])
        utx_vals.append(r.outputs["U_tx_V"])
        es_vals.append(r.outputs["E_s_V"])
        ub_vals.append(r.outputs["U_b_V"])
    x_r = [round(x, 3) for x in xs]

    # Chart 2: Onshore Em & Es vs Grid Spacing D (2..8 m)
    d_grid = [2.0, 2.5, 3.0, 3.5, 4.0, 4.4, 5.0, 6.0, 7.0, 8.0]
    em_d, es_d = [], []
    for dv in d_grid:
        dd = base.model_dump()
        dd["D_spacing_m"] = dv
        rd = calculate_m08(M08Input(**dd))
        em_d.append(rd.outputs["E_m_V"])
        es_d.append(rd.outputs["E_s_V"])

    # Chart 3: Nearshore R vs Tide Depth h_0 (0..10 m) for 3 mud resistivities
    h_tides = [0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0]
    I_G_A = base.I_fault_kA * 1e3 * base.S_f * base.D_f
    ns_r15 = [_compute_nearshore(base, I_G_A, h_override=hv, rho_mud_override=15.0)["R_high_tide_ohm"] for hv in h_tides]
    ns_r_cur = [_compute_nearshore(base, I_G_A, h_override=hv)["R_high_tide_ohm"] for hv in h_tides]
    ns_r60 = [_compute_nearshore(base, I_G_A, h_override=hv, rho_mud_override=60.0)["R_high_tide_ohm"] for hv in h_tides]

    # Chart 4: Offshore R vs Water Depth h_0 (5..50 m) for 3 f_bare levels
    h_off = [5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 40.0, 50.0]
    A_min = _ieee80_eq37_amin_mm2(base.I_fault_kA, base.t_s_s)
    off_f15 = [_compute_offshore(base, I_G_A, A_min, h_override=hv, f_bare_override=0.15)["R_offshore_ohm"] for hv in h_off]
    off_f50 = [_compute_offshore(base, I_G_A, A_min, h_override=hv, f_bare_override=0.50)["R_offshore_ohm"] for hv in h_off]
    off_f100 = [_compute_offshore(base, I_G_A, A_min, h_override=hv, f_bare_override=1.00)["R_offshore_ohm"] for hv in h_off]

    # Chart 5: Wenner 2-Layer Measured vs Model
    wen = bo["wenner"]
    sites = bo.get("sites_summary", [])

    extra = [
        {
            "title": "2. Onshore: Áp tiếp xúc Em & bước Es theo bước lưới D (2–8 m)",
            "x_label": "Bước ô lưới D (m)", "y_label": "Điện áp (V)", "x_values": d_grid,
            "series": [
                {"name": "Em (V)", "data": em_d, "color": "#dc2626"},
                {"name": "Es (V)", "data": es_d, "color": "#ea580c"},
            ],
            "thresholds": [
                {"name": "U_tx cho phép", "value": bo["U_tx_V"], "unit": "V", "color": "#16a34a"},
            ],
        },
        {
            "title": "3. Nearshore: Điện trở R theo mực thủy triều h0 (0–10 m — Cực đại tại Triều kiệt h=0)",
            "x_label": "Mực triều h0 (m)", "y_label": "R_nearshore (Ω)", "x_values": h_tides,
            "series": [
                {"name": "ρ_bùn = 15 Ω·m", "data": ns_r15, "color": "#16a34a"},
                {"name": f"ρ_bùn = {base.nearshore_rho_mud_ohm_m} Ω·m (Hiện tại)", "data": ns_r_cur, "color": "#2563eb"},
                {"name": "ρ_bùn = 60 Ω·m", "data": ns_r60, "color": "#dc2626"},
            ],
            "thresholds": [{"name": "Ngưỡng 4.0 Ω", "value": 4.0, "unit": "Ω", "color": "#f59e0b"}],
        },
        {
            "title": "4. Offshore: Điện trở Monopile/Jacket theo chiều sâu nước h0 & hệ số sơn f_bare (DNV-RP-B401)",
            "x_label": "Độ sâu nước h0 (m)", "y_label": "R_offshore (Ω)", "x_values": h_off,
            "series": [
                {"name": "Sơn tốt f_bare=0.15", "data": off_f15, "color": "#dc2626"},
                {"name": "Hư hại 50% f_bare=0.50", "data": off_f50, "color": "#d97706"},
                {"name": "Thép trần f_bare=1.00", "data": off_f100, "color": "#16a34a"},
            ],
            "thresholds": [],
        },
        {
            "title": f"5. Đường cong Wenner 4 cọc: Đo thực tế vs Mô hình 2 lớp (RMS={wen['rms_error_pct']}%)",
            "x_label": "Khoảng cách cọc a (m)", "y_label": "ρ_a (Ω·m)", "x_values": wen["spacings_m"],
            "series": [
                {"name": "Đo thực tế (Ω·m)", "data": wen["measured_ohm_m"], "color": "#2563eb"},
                {"name": "Mô hình 2 lớp (Ω·m)", "data": wen["model_ohm_m"], "color": "#10b981"},
            ],
            "thresholds": [],
        },
        {
            "title": "6. So sánh Điện trở nối đất R_g (Ω) tại các Vị trí Tuabin & TBA",
            "x_label": "Vị trí", "y_label": "R_g (Ω)",
            "x_values": [s["site_id"] for s in sites],
            "series": [{"name": "R_g tổng hợp (Ω)", "data": [s["R_total_ohm"] for s in sites], "color": "#7c3aed", "series_type": "bar"}],
            "thresholds": [{"name": "Ngưỡng < 4 Ω", "value": 4.0, "unit": "Ω", "color": "#dc2626"}],
        },
    ]
    return SweepResponse(
        module_id="M08", chart_title=f"1. Điện áp tiếp xúc Em vs Ngưỡng U_tx theo {req.param_x} (IEEE 80-2013)",
        x_label=req.param_x, y_label="Điện áp (V)", x_values=x_r,
        series=[SweepSeries(name="Áp tiếp xúc thực tế Em (V)", unit="V", data=em_vals, color="#dc2626"), SweepSeries(name="Ngưỡng cho phép U_tx (V)", unit="V", data=utx_vals, color="#16a34a")],
        thresholds=[],
        extra_charts=extra,
    )
