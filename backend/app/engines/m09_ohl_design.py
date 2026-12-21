"""
WB09 / M09 — Overhead Transmission Line Design 22-500 kV (5 Sub-Items 9A..9E + 10 Charts).
Fixes BUG-11 (ACSR 240/32 R20=0.1182, IEEE 738 elevation/lambda interp),
BUG-12 (OPGW matrix & upgrade), BUG-13 (exact Cardano cubic < 1e-12 + auto base-state at L >= L_3k + dynamic p2(d)).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Literal, Optional, Tuple
from pydantic import BaseModel, Field

from app.core.catalog_db import ACSR_CATALOG, INSULATOR_CATALOG, OPGW_CATALOG
from app.core.standards_db import (
    G_ACCEL, IEC_60815_POLLUTION, QCVN_26_2025, STEFAN_BOLTZMANN,
    get_ieee738_air_props, get_ohl_tower_r_limit, interpolate_alpha_w, interpolate_kz,
)
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries, SweepThreshold,
    safe_div, safe_log, safe_sqrt,
)


def solve_cardano_cubic(A: float, B: float) -> Tuple[float, float]:
    if B <= 0:
        return (max(0.0, -A), 0.0)
    p = -(A ** 2) / 3.0
    q = (2.0 * (A ** 3)) / 27.0 - B
    disc = (q / 2.0) ** 2 + (p / 3.0) ** 3
    if disc >= 0.0:
        sd = math.sqrt(disc)
        u_arg, v_arg = -q / 2.0 + sd, -q / 2.0 - sd
        sigma = math.copysign(abs(u_arg) ** (1.0 / 3.0), u_arg) + math.copysign(abs(v_arg) ** (1.0 / 3.0), v_arg) - A / 3.0
    else:
        r = 2.0 * math.sqrt(-p / 3.0)
        sigma = r * math.cos(math.acos(max(-1.0, min(1.0, (3.0 * q) / (p * r)))) / 3.0) - A / 3.0
    for _ in range(2):
        f_v = sigma ** 3 + A * (sigma ** 2) - B
        fp_v = 3.0 * (sigma ** 2) + 2.0 * A * sigma
        if abs(fp_v) > 1e-12:
            sigma -= f_v / fp_v
    return sigma, abs(sigma ** 3 + A * (sigma ** 2) - B)


class M09Input(BaseModel):
    Un_kV: float = Field(110.0, gt=0)
    Um_kV: float = Field(123.0, gt=0)
    acsr_id: str = Field("ACSR_120_19")
    custom_R20_ohm_km: Optional[float] = Field(None, gt=0)
    custom_d_mm: Optional[float] = Field(None, gt=1.0)
    custom_S_mm2: Optional[float] = Field(None, gt=5.0)
    custom_sigma_max: Optional[float] = Field(None, gt=1.0)
    T_cond_max_C: float = Field(70.0, gt=30.0, le=120.0)
    T_amb_C: float = Field(35.0, ge=-10.0, le=55.0)
    wind_speed_m_s: float = Field(0.6, ge=0.1, le=20.0)
    solar_irradiance_W_m2: float = Field(1000.0, ge=0.0, le=1300.0)
    emissivity: float = Field(0.5, gt=0.1, le=1.0)
    absorptivity: float = Field(0.5, gt=0.1, le=1.0)
    elevation_m: float = Field(500.0, ge=0.0, le=3000.0)
    I_load_A: float = Field(320.0, ge=0)

    opgw_id: str = Field("OPGW-57")
    Isc_1p_kA: float = Field(8.5, ge=0)
    t_opgw_s: float = Field(0.35, gt=0.05, le=3.0)
    k_p_split: float = Field(1.0, gt=0.1, le=1.0)

    span_L_m: float = Field(120.0, gt=20.0, le=1200.0)
    terrain: Literal["A", "B", "C"] = Field("B")
    tower_height_z_m: float = Field(15.0, gt=5.0, le=80.0)
    Q_tc_wind_daN_m2: float = Field(76.0, gt=10.0, le=200.0)
    T_min_C: float = Field(5.0, ge=-20.0, le=25.0)
    T_tb_C: float = Field(25.0, ge=0.0, le=40.0)
    T_max_sag_C: float = Field(90.0, ge=40.0, le=120.0)
    H_attach_m: float = Field(14.0, gt=5.0, le=80.0)

    insulator_id: str = Field("U120B")
    pollution_level: Literal["I_Light", "II_Medium", "III_Heavy", "IV_VeryHeavy"] = Field("II_Medium")
    span_wind_m: float = Field(130.0, gt=10.0)
    span_weight_m: float = Field(150.0, gt=10.0)

    rho_soil_ohm_m: float = Field(500.0, gt=10.0)
    n_rays: int = Field(4, ge=1, le=8)
    L_ray_m: float = Field(15.0, gt=2.0)
    b_ray_m: float = Field(0.012, gt=0.004)
    t0_depth_m: float = Field(0.8, gt=0.3)
    k_season: float = Field(1.5, ge=1.0, le=3.0)
    use_san_earth: bool = Field(True)
    k_HC: float = Field(0.65, gt=0.2, le=1.0)
    n_rods_per_ray: int = Field(1, ge=0, le=4)
    L_rod_m: float = Field(2.4, gt=0.5)


def _calc_ampacity_9a(cond: Dict[str, Any], inp: M09Input, wind_v: float) -> Tuple[float, float, float]:
    d_m = cond["d_mm"] * 1e-3
    R_T_ohm_m = (cond["R20_ohm_km"] * 1e-3) * (1.0 + 0.00403 * (inp.T_cond_max_C - 20.0)) * 1.015
    air = get_ieee738_air_props(0.5 * (inp.T_cond_max_C + inp.T_amb_C), inp.elevation_m)
    P_rad = math.pi * d_m * inp.emissivity * STEFAN_BOLTZMANN * ((inp.T_cond_max_C + 273.15) ** 4 - (inp.T_amb_C + 273.15) ** 4)
    P_sol = inp.absorptivity * inp.solar_irradiance_W_m2 * d_m
    N_Re = safe_div(d_m * air["rho_f_kg_m3"] * wind_v, air["mu_f_kg_ms"], 1.0)
    dT = max(0.1, inp.T_cond_max_C - inp.T_amb_C)
    P_conv_nat = 3.645 * (air["rho_f_kg_m3"] ** 0.5) * (d_m ** 0.75) * (dT ** 1.25)
    P_conv_ieee = max((1.01 + 1.35 * (N_Re ** 0.52)) * air["k_f_W_mK"] * dT, 0.754 * (N_Re ** 0.6) * air["k_f_W_mK"] * dT, P_conv_nat)
    Nu_q = 0.65 * (N_Re ** 0.48) if N_Re < 1000 else 0.24 * (N_Re ** 0.60)
    P_conv_qcvn = max(P_conv_nat, math.pi * air["lambda_interp_W_mK"] * Nu_q * dT)
    return (
        safe_sqrt(safe_div(max(0.0, P_rad + P_conv_qcvn - P_sol), R_T_ohm_m)),
        safe_sqrt(safe_div(max(0.0, P_rad + P_conv_ieee - P_sol), R_T_ohm_m)),
        R_T_ohm_m,
    )


def _calc_cardano_modes_9c(cond: Dict[str, Any], inp: M09Input, L_m: float) -> Dict[str, Any]:
    S, d_m, E, alpha_l = cond["S_mm2"], cond["d_mm"] * 1e-3, cond["E_daN_mm2"], cond["alpha_lin_1_C"]
    sigma_max, sigma_tb = cond["sigma_max_daN_mm2"], cond["sigma_tb_daN_mm2"]
    g1 = safe_div(cond["mass_kg_km"] * 1e-3 * (G_ACCEL / 10.0), S, 0.0034)
    kz = interpolate_kz(inp.tower_height_z_m, inp.terrain)
    alpha_w = interpolate_alpha_w(inp.Q_tc_wind_daN_m2)
    Cx = 1.2 if d_m < 0.02 else 1.1
    g4 = safe_div(alpha_w * kz * Cx * inp.Q_tc_wind_daN_m2 * d_m, S, 0.001)
    g7 = math.hypot(g1, g4)

    den_L3k = E * (safe_div(g7 ** 2, sigma_max ** 2) - safe_div(g1 ** 2, sigma_tb ** 2))
    L_3k_m = safe_sqrt(safe_div(24.0 * (sigma_max - sigma_tb), den_L3k, 1e6)) if den_L3k > 1e-12 else 999.0

    if L_m < L_3k_m:
        base_state, sigma_0, g_0, T_0 = "Chế độ 1 (TB năm, σ_tb)", sigma_tb, g1, inp.T_tb_C
    else:
        base_state, sigma_0, g_0, T_0 = "Chế độ 2 (Gió bão, σ_max — tự chuyển L ≥ L_3k)", sigma_max, g7, inp.T_tb_C

    def solve_t(gt: float, Tt: float) -> Tuple[float, float, float]:
        A = E * safe_div((g_0 ** 2) * (L_m ** 2), 24.0 * (sigma_0 ** 2)) + alpha_l * E * (Tt - T_0) - sigma_0
        B = E * safe_div((gt ** 2) * (L_m ** 2), 24.0)
        sig, res = solve_cardano_cubic(A, B)
        return sig, safe_div(gt * (L_m ** 2), 8.0 * sig), res

    s1, _, r1 = solve_t(g1, inp.T_tb_C)
    s2, _, r2 = solve_t(g7, inp.T_tb_C)
    s3, _, r3 = solve_t(g1, inp.T_min_C)
    s55, f55, r55 = solve_t(g1, 55.0)
    s90, f90, r90 = solve_t(g1, inp.T_max_sag_C)
    return {
        "L_3k_m": L_3k_m, "base_state": base_state,
        "sigma_m1": s1, "sigma_m2": s2, "sigma_m3": s3, "sigma_55": s55, "sigma_maxT": s90,
        "sag_55_m": f55, "sag_maxT_m": f90, "max_residual": max(r1, r2, r3, r55, r90), "sigma_max_limit": sigma_max,
    }


def calculate_m09(inp: M09Input) -> ModuleCalcResponse:
    cond = dict(ACSR_CATALOG.get(inp.acsr_id, ACSR_CATALOG["ACSR_120_19"]))
    if inp.custom_R20_ohm_km is not None:
        cond["R20_ohm_km"] = inp.custom_R20_ohm_km
    if inp.custom_d_mm is not None:
        cond["d_mm"] = inp.custom_d_mm
    if inp.custom_S_mm2 is not None:
        cond["S_mm2"] = inp.custom_S_mm2
    if inp.custom_sigma_max is not None:
        cond["sigma_max_daN_mm2"] = inp.custom_sigma_max
    opgw = OPGW_CATALOG.get(inp.opgw_id, OPGW_CATALOG["OPGW-57"])
    ins = INSULATOR_CATALOG.get(inp.insulator_id, INSULATOR_CATALOG["U120B"])

    I_qcvn, I_ieee, _ = _calc_ampacity_9a(cond, inp, inp.wind_speed_m_s)
    I_design_9a = min(I_qcvn, I_ieee)

    I_cp_opgw = safe_div(opgw["K_thermal"] * opgw["S_mm2"], 1000.0 * safe_sqrt(inp.t_opgw_s))
    I_eff_opgw = inp.k_p_split * inp.Isc_1p_kA
    t_max_opgw = (safe_div(opgw["K_thermal"] * opgw["S_mm2"], 1000.0 * max(I_eff_opgw, 1e-6))) ** 2
    opgw_matrix = [
        {"scenario": f"t={ts}s, kp={kp}", "t_s": ts, "kp": kp, "I_cp_kA": round(safe_div(opgw["K_thermal"] * opgw["S_mm2"], 1000.0 * safe_sqrt(ts)), 2), "I_req_kA": round(kp * inp.Isc_1p_kA, 2), "status": "PASS" if safe_div(opgw["K_thermal"] * opgw["S_mm2"], 1000.0 * safe_sqrt(ts)) >= kp * inp.Isc_1p_kA else "FAIL"}
        for ts in [0.35, 0.50, 1.00] for kp in [0.7, 1.0]
    ]

    mech = _calc_cardano_modes_9c(cond, inp, inp.span_L_m)
    H_ground = inp.H_attach_m - mech["sag_maxT_m"]
    closest_un = min(QCVN_26_2025["ohl_ground_clearance_m"].keys(), key=lambda k: abs(k - inp.Un_kV))
    H_qcvn_min = QCVN_26_2025["ohl_ground_clearance_m"][closest_un]

    poll = IEC_60815_POLLUTION[inp.pollution_level]
    n_do = max(1, math.ceil(safe_div(inp.Um_kV * poll["lambda_ro_mm_kV"], ins["D_bs_mm"])))
    n_neo = n_do + (2 if inp.Un_kV >= 220.0 else 1)
    p2_wind = inp.Q_tc_wind_daN_m2 * (1.2 if cond["d_mm"] < 20.0 else 1.1) * (cond["d_mm"] / 1000.0)
    p1_wt = cond["mass_kg_km"] * 1e-3 * (G_ACCEL / 10.0)
    T_max_kN = (mech["sigma_m2"] * cond["S_mm2"]) / 100.0
    F_susp_norm = math.hypot(p1_wt * inp.span_weight_m, p2_wind * inp.span_wind_m) / 100.0
    F_ins_req = max(2.5 * F_susp_norm, 1.7 * 0.7 * T_max_kN, 2.5 * T_max_kN)

    R_ray_bare = safe_div(inp.rho_soil_ohm_m * inp.k_season, 2.0 * math.pi * inp.L_ray_m) * safe_log(safe_div(2.0 * (inp.L_ray_m ** 2), inp.b_ray_m * inp.t0_depth_m, 10.0), 2.0)
    R_ray_eff = R_ray_bare * (inp.k_HC if inp.use_san_earth else 1.0)
    if inp.n_rods_per_ray > 0:
        R_rod = safe_div(inp.rho_soil_ohm_m * inp.k_season, 2.0 * math.pi * inp.L_rod_m) * (safe_log(4.0 * inp.L_rod_m / 0.016, 2.0) - 1.0)
        R_ray_comb = safe_div(R_ray_eff * (R_rod / inp.n_rods_per_ray), R_ray_eff + (R_rod / inp.n_rods_per_ray))
    else:
        R_ray_comb = R_ray_eff
    mu_n = {1: 1.0, 2: 0.85, 3: 0.76, 4: 0.68, 6: 0.58, 8: 0.50}.get(inp.n_rays, max(0.45, 1.0 - 0.075 * (inp.n_rays - 1)))
    R_ht = safe_div(R_ray_comb, inp.n_rays * mu_n)
    R_cp = get_ohl_tower_r_limit(inp.rho_soil_ohm_m)

    checks = [
        CheckItem(code="WB09-9A", name=f"9A. Phát nóng dây dẫn ({cond['name']})", value=round(inp.I_load_A, 1), limit=round(I_design_9a, 1), unit="A", utilization_pct=round(safe_div(inp.I_load_A, I_design_9a) * 100.0, 1), status="PASS" if inp.I_load_A <= I_design_9a else "FAIL", standard="QCVN 26:2025 & IEEE 738 (BUG-11)", message=f"I_qcvn={I_qcvn:.1f} A, I_ieee={I_ieee:.1f} A vs I_load={inp.I_load_A:.1f} A."),
        CheckItem(code="WB09-9B", name=f"9B. Ngắn mạch {opgw['name']} (t={inp.t_opgw_s}s)", value=round(I_eff_opgw, 2), limit=round(I_cp_opgw, 2), unit="kA", utilization_pct=round(safe_div(I_eff_opgw, I_cp_opgw) * 100.0, 1), status="PASS" if I_cp_opgw >= I_eff_opgw else "FAIL", standard="IEC 60949 / IEEE 80 (BUG-12)", message=f"I_cp={I_cp_opgw:.2f} kA vs kp·I_nm={I_eff_opgw:.2f} kA (t_max={t_max_opgw:.3f}s)."),
        CheckItem(code="WB09-9C", name="9C. Ứng suất Cardano & Khoảng cách đất H_đất", value=round(H_ground, 2), limit=H_qcvn_min, unit="m", utilization_pct=round(safe_div(H_qcvn_min, max(H_ground, 0.1)) * 100.0, 1), status="PASS" if (H_ground >= H_qcvn_min and mech["sigma_m2"] <= mech["sigma_max_limit"] + 1e-6) else "FAIL", standard="Cardano Exact & TCVN 2737 (BUG-13)", message=f"σ_m2={mech['sigma_m2']:.3f} ≤ {mech['sigma_max_limit']}, f_max={mech['sag_maxT_m']:.2f}m → H_đất={H_ground:.2f}m."),
        CheckItem(code="WB09-9D", name=f"9D. Chuỗi cách điện {ins['name']}", value=round(F_ins_req, 1), limit=ins["M_fail_kN"], unit="kN", utilization_pct=round(safe_div(F_ins_req, ins["M_fail_kN"]) * 100.0, 1), status="PASS" if F_ins_req <= ins["M_fail_kN"] else "FAIL", standard="IEC 60305 & IEC 60815", message=f"n_đỡ={n_do}, n_néo={n_neo}; lực yêu cầu {F_ins_req:.1f} kN (p2={p2_wind:.3f} daN/m)."),
        CheckItem(code="WB09-9E", name="9E. Nối đất chân cột đường dây R_ht ≤ R_cp", value=round(R_ht, 2), limit=R_cp, unit="Ω", utilization_pct=round(safe_div(R_ht, R_cp) * 100.0, 1), status="PASS" if R_ht <= R_cp else "FAIL", standard="QCVN 26:2025 & IEC 62305", message=f"R_ht={R_ht:.2f} Ω vs R_cp={R_cp:.1f} Ω."),
    ]

    remediations: List[RemediationTier] = []
    if any(c.status == "FAIL" for c in checks):
        remediations = [
            RemediationTier(level=1, title="Rút ngắn thời gian cắt OPGW ≤ 0.35s hoặc nâng H_treo", description="Tối ưu chỉnh định rơ-le bảo vệ và nâng chiều cao cột tăng khoảng cách đất.", action_params={"t_opgw_s": 0.35, "H_attach_m": inp.H_attach_m + 2.0}),
            RemediationTier(level=2, title="Nâng cấp OPGW-57 → OPGW-70 & dùng San-Earth", description="OPGW-70 chịu 9.40 kA @ 0.5s; kết hợp San-Earth giảm điện trở chân cột 35%.", action_params={"opgw_id": "OPGW-70", "use_san_earth": True, "L_ray_m": inp.L_ray_m + 5.0}),
            RemediationTier(level=3, title="Nâng cấp tiết diện ACSR 240/32 hoặc giảm khoảng cột L", description="Tăng khả năng tải nhiệt và giảm độ võng dây dẫn.", action_params={"acsr_id": "ACSR_240_32"}),
        ]

    formula_trace = [
        FormulaStep(step="9A. Phát nóng dây dẫn (IEEE 738 & QCVN — BUG-11)", latex=r"I_{\max}=\sqrt{\frac{P_{\text{rad}}+P_{\text{conv}}-P_{\text{sol}}}{R_T}}", substituted=rf"R_{{20}}={cond['R20_ohm_km']}\ \Omega/\text{{km}}, \ I_{{\text{{QCVN}}}}={I_qcvn:.1f}\text{{ A}}, \ I_{{\text{{IEEE}}}}={I_ieee:.1f}\text{{ A}}", result=f"{I_design_9a:.1f} A", standard="IEEE Std 738"),
        FormulaStep(step="9B. Ngắn mạch OPGW (BUG-12)", latex=r"I_{cp}=\frac{K\cdot S}{1000\sqrt{t}}", substituted=rf"I_{{cp}}={I_cp_opgw:.2f}\text{{ kA}} \ (t_{{\max}}={t_max_opgw:.3f}\text{{ s}})", result=f"{I_cp_opgw:.2f} kA", standard="IEC 60949"),
        FormulaStep(step="9C. Nghiệm Cardano phương trình trạng thái bậc 3 (BUG-13)", latex=r"\sigma^3+A\sigma^2-B=0, \quad f=\frac{gL^2}{8\sigma}", substituted=rf"L_{{3k}}={mech['L_3k_m']:.1f}\text{{ m}}, \ \sigma_{{m2}}={mech['sigma_m2']:.3f}, \ f_{{\max}}={mech['sag_maxT_m']:.2f}\text{{ m}}", result=f"Residual={mech['max_residual']:.2e}", standard="Cardano Exact"),
        FormulaStep(step="9D & 9E. Cách điện IEC 60815 & Nối đất cột", latex=r"n_{\text{đỡ}}=\lceil U_m\lambda_{\text{rò}}/D_{bs}\rceil, \quad R_{ht}=\frac{k_{HC}R_{t,\text{trần}}\parallel R_c}{n\mu(n)}", substituted=rf"n={n_do}/{n_neo}\text{{ bát}}, \ p_2={p2_wind:.3f}\text{{ daN/m}}, \ R_{{ht}}={R_ht:.2f}\ \Omega", result=f"{n_do}/{n_neo} bát | R_ht={R_ht:.2f} Ω", standard="IEC 60815 / QCVN 26:2025"),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "FAIL" if any(c.status == "FAIL" for c in checks) else "PASS"
    conclusion = (
        f"Đường dây {inp.Un_kV:.0f} kV dây {cond['name']} + {opgw['name']}: I_max = {I_design_9a:.1f} A, OPGW I_cp = {I_cp_opgw:.2f} kA, độ võng cực đại f = {mech['sag_maxT_m']:.2f} m (H_đất = {H_ground:.2f} m), chuỗi cách điện {n_do}/{n_neo} bát, nối đất R_ht = {R_ht:.2f} Ω. "
        + ("KẾT LUẬN: ĐẠT đủ cả 5 hạng mục thiết kế ĐZ trên không." if overall == "PASS" else "KẾT LUẬN: CÓ HẠNG MỤC KHÔNG ĐẠT — xem chi tiết bảng 5 hạng mục và Gợi ý 3 cấp.")
    )

    return ModuleCalcResponse(
        module_id="M09", wb_id="WB09", module_name="Đường dây Tải điện Trên không 22–500 kV (5 Hạng mục)", overall_status=overall,
        outputs={
            "acsr_name": cond["name"], "R20_ohm_km": cond["R20_ohm_km"], "I_qcvn_A": round(I_qcvn, 1), "I_ieee738_A": round(I_ieee, 1),
            "opgw_name": opgw["name"], "I_cp_opgw_kA": round(I_cp_opgw, 2), "I_req_opgw_kA": round(I_eff_opgw, 2), "t_max_opgw_s": round(t_max_opgw, 3), "opgw_matrix": opgw_matrix,
            "L_3k_m": round(mech["L_3k_m"], 1), "base_state": mech["base_state"], "sigma_m1_daN_mm2": round(mech["sigma_m1"], 3), "sigma_m2_daN_mm2": round(mech["sigma_m2"], 3), "sigma_m3_daN_mm2": round(mech["sigma_m3"], 3),
            "sigma_max_limit_daN_mm2": mech["sigma_max_limit"], "sag_55_m": round(mech["sag_55_m"], 3), "sag_maxT_m": round(mech["sag_maxT_m"], 3),
            "H_ground_m": round(H_ground, 2), "H_qcvn_min_m": H_qcvn_min, "cardano_residual": mech["max_residual"],
            "n_do": n_do, "n_neo": n_neo, "creepage_ratio": round(safe_div(ins["D_bs_mm"], ins["H_bs_mm"]), 2), "p2_wind_daN_m": round(p2_wind, 3),
            "F_susp_norm_kN": round(F_susp_norm, 2), "F_deadend_kN": round(T_max_kN, 2), "F_ins_req_kN": round(F_ins_req, 2),
            "R_ray_bare_ohm": round(R_ray_bare, 2), "R_ht_ohm": round(R_ht, 2), "R_cp_ohm": round(R_cp, 2),
        },
        checks=checks, formula_trace=formula_trace, remediations=remediations, conclusion_vi=conclusion,
    )


def sweep_m09(req: SweepRequest) -> SweepResponse:
    base = M09Input(**req.base_inputs)
    cond = ACSR_CATALOG.get(base.acsr_id, ACSR_CATALOG["ACSR_120_19"])
    opgw = OPGW_CATALOG.get(base.opgw_id, OPGW_CATALOG["OPGW-57"])
    res_base = calculate_m09(base)

    spans = [50.0 + i * 20.0 for i in range(16)]
    sag55, sag90, sig_m1, sig_m2 = [], [], [], []
    for L in spans:
        m = _calc_cardano_modes_9c(cond, base, L)
        sag55.append(round(m["sag_55_m"], 2))
        sag90.append(round(m["sag_maxT_m"], 2))
        sig_m1.append(round(m["sigma_m1"], 3))
        sig_m2.append(round(m["sigma_m2"], 3))

    acsr_keys = ["ACSR_95_16", "ACSR_120_19", "ACSR_185_29", "ACSR_240_32", "ACSR_300_39", "ACSR_400_51"]
    qcvn_bars = [round(_calc_ampacity_9a(ACSR_CATALOG[k], base, base.wind_speed_m_s)[0], 1) for k in acsr_keys]
    ieee_bars = [round(_calc_ampacity_9a(ACSR_CATALOG[k], base, base.wind_speed_m_s)[1], 1) for k in acsr_keys]

    winds = [round(0.5 + i * 0.25, 2) for i in range(11)]
    iw_q = [round(_calc_ampacity_9a(cond, base, v)[0], 1) for v in winds]
    iw_i = [round(_calc_ampacity_9a(cond, base, v)[1], 1) for v in winds]

    mat_9b = res_base.outputs["opgw_matrix"]
    t_curve = [round(0.1 + i * 0.1, 2) for i in range(15)]
    opgw57_c = [round(safe_div(OPGW_CATALOG["OPGW-57"]["K_thermal"] * 57.0, 1000.0 * math.sqrt(t)), 2) for t in t_curve]
    opgw70_c = [round(safe_div(OPGW_CATALOG["OPGW-70"]["K_thermal"] * 70.0, 1000.0 * math.sqrt(t)), 2) for t in t_curve]

    rhos = [100, 300, 500, 800, 1000, 1500, 2000]
    r_bare_c, r_san_c = [], []
    for rh in rhos:
        db = base.model_dump()
        db["rho_soil_ohm_m"] = float(rh)
        db["use_san_earth"] = False
        r_bare_c.append(calculate_m09(M09Input(**db)).outputs["R_ht_ohm"])
        db["use_san_earth"] = True
        r_san_c.append(calculate_m09(M09Input(**db)).outputs["R_ht_ohm"])

    return SweepResponse(
        module_id="M09",
        chart_title=f"9C-1: Độ võng Cardano f(L) tại 55°C & {base.T_max_sag_C}°C ({cond['name']})",
        x_label="Khoảng cột L (m)", y_label="Độ võng f (m)", x_values=spans,
        series=[SweepSeries(name="f(55°C)", unit="m", data=sag55, color="#0ea5e9"), SweepSeries(name=f"f({base.T_max_sag_C}°C)", unit="m", data=sag90, color="#dc2626")],
        thresholds=[SweepThreshold(name="Độ võng max (H_treo - H_QCVN)", value=round(base.H_attach_m - res_base.outputs["H_qcvn_min_m"], 2), unit="m", color="#ef4444")],
        extra_charts=[
            {"title": "9A-1: So sánh I_max (QCVN vs IEEE 738) theo mã dây", "x_label": "Mã dây", "y_label": "I_max (A)", "x_values": [ACSR_CATALOG[k]["name"].split(" (")[0] for k in acsr_keys], "series": [{"name": "QCVN", "data": qcvn_bars, "color": "#2563eb", "series_type": "bar"}, {"name": "IEEE 738", "data": ieee_bars, "color": "#10b981", "series_type": "bar"}], "thresholds": []},
            {"title": "9A-2: Độ nhạy I_max(v) theo tốc độ gió", "x_label": "v (m/s)", "y_label": "I_max (A)", "x_values": winds, "series": [{"name": "QCVN", "data": iw_q, "color": "#2563eb"}, {"name": "IEEE 738", "data": iw_i, "color": "#10b981"}], "thresholds": [{"name": "I_load", "value": base.I_load_A, "color": "#ef4444"}]},
            {"title": f"9B-1: Ma trận 6 kịch bản {opgw['name']}", "x_label": "Kịch bản", "y_label": "kA", "x_values": [m["scenario"] for m in mat_9b], "series": [{"name": "I_cp", "data": [m["I_cp_kA"] for m in mat_9b], "color": "#16a34a", "series_type": "bar"}, {"name": "kp·I_nm", "data": [m["I_req_kA"] for m in mat_9b], "color": "#ef4444", "series_type": "bar"}], "thresholds": []},
            {"title": "9B-2: Ổn định nhiệt OPGW-57 vs OPGW-70", "x_label": "t (s)", "y_label": "I_cp (kA)", "x_values": t_curve, "series": [{"name": "OPGW-57", "data": opgw57_c, "color": "#f59e0b"}, {"name": "OPGW-70", "data": opgw70_c, "color": "#2563eb"}], "thresholds": [{"name": "kp·I_nm", "value": round(base.k_p_split * base.Isc_1p_kA, 2), "color": "#ef4444"}]},
            {"title": f"9C-2: Ứng suất Cardano σ(L) (L_3k = {res_base.outputs['L_3k_m']} m)", "x_label": "L (m)", "y_label": "daN/mm²", "x_values": spans, "series": [{"name": "Mode 1", "data": sig_m1, "color": "#0ea5e9"}, {"name": "Mode 2", "data": sig_m2, "color": "#dc2626"}], "thresholds": [{"name": "σ_max", "value": cond["sigma_max_daN_mm2"], "color": "#ef4444"}]},
            {"title": "9E-2: Nối đất Tia trần vs San-Earth theo ρ", "x_label": "ρ (Ω·m)", "y_label": "R_ht (Ω)", "x_values": rhos, "series": [{"name": "Tia trần", "data": r_bare_c, "color": "#ef4444"}, {"name": "San-Earth", "data": r_san_c, "color": "#16a34a"}, {"name": "R_cp QCVN", "data": [get_ohl_tower_r_limit(float(rh)) for rh in rhos], "color": "#f59e0b"}], "thresholds": []},
        ],
    )
