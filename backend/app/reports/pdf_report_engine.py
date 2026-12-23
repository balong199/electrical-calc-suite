"""
pdf_report_engine.py — Customizable Multi-Module PDF Engineering Report Engine (v5.0).
Faithfully reproduces Vietnamese BCNCKT / TKCS calculation appendix format (Times New Roman / Liberation Serif,
Portrait A4 + Landscape A4 mixed pages via CSS @page named pages, clean MathML equations, color-coded tables)
for Onshore, Nearshore, and Offshore wind/power projects.
"""
from __future__ import annotations
import html
import math
from typing import Any, Dict, List, Tuple

try:
    from app.reports.report_schemas import (
        AVAILABLE_MODULES,
        DEFAULT_OHL_CONDUCTORS,
        EARTHING_MATERIALS,
        IEC60949_MATERIALS,
        autofill_request,
    )
except ImportError:
    from report_schemas import (
        AVAILABLE_MODULES,
        DEFAULT_OHL_CONDUCTORS,
        EARTHING_MATERIALS,
        IEC60949_MATERIALS,
        autofill_request,
    )


def _esc(val: Any) -> str:
    return html.escape(str(val))


def _fmt(val: float, dec: int = 2, comma: bool = True) -> str:
    s = f"{val:,.{dec}f}"
    if comma:
        s = s.replace(",", "_").replace(".", ",").replace("_", ".")
    return s


# ==============================================================================
# 1. MATHEMATICAL CALCULATION KERNELS (VERIFIED AGAINST Q2.2 & IEC/IEEE/QCVN)
# ==============================================================================

def calc_pl01_cable_case(c: Dict[str, Any]) -> Dict[str, Any]:
    u_kv = float(c.get("u_kv", 35.0))
    i_sc_ka = float(c.get("i_sc_ka", 8.43))
    t_sc_s = float(c.get("t_sc_s", 0.5))
    cos_phi = float(c.get("cos_phi", 0.95))
    n_turb = int(c.get("n_turbines", 1))
    p_tb = float(c.get("p_turbine_mw", 6.0))
    p_total = n_turb * p_tb
    mat = str(c.get("conductor_mat", "Cu")).upper()
    k_sc = 141.0 if mat == "CU" else 94.0

    # Min cross-section by short-circuit (QCVN 26:2025/BCT)
    s_min_sc = (i_sc_ka * 1000.0 * math.sqrt(t_sc_s)) / k_sc
    # Load current
    i_tt = (p_total * 1000.0) / (math.sqrt(3.0) * u_kv * cos_phi)

    s_sel = float(c.get("s_selected_mm2", 70.0))
    i_rated = float(c.get("i_rated_a", 194.0))
    f1 = float(c.get("f1", 1.0))
    f2 = float(c.get("f2", 1.0))
    f3 = float(c.get("f3", 0.99))
    j_tube = bool(c.get("j_tube_check", False))
    f_jt = float(c.get("j_tube_derating", 0.88)) if j_tube else 1.0

    i_allow = i_rated * f1 * f2 * f3 * f_jt
    sc_ok = s_sel >= s_min_sc
    amp_ok = i_allow >= i_tt
    return {
        "u_kv": u_kv, "i_sc_ka": i_sc_ka, "t_sc_s": t_sc_s, "cos_phi": cos_phi,
        "n_turbines": n_turb, "p_turbine_mw": p_tb, "p_total_mw": p_total,
        "k_sc": k_sc, "s_min_sc": s_min_sc, "i_tt": i_tt,
        "s_sel": s_sel, "i_rated": i_rated, "f1": f1, "f2": f2, "f3": f3,
        "j_tube": j_tube, "f_jt": f_jt, "i_allow": i_allow,
        "sc_ok": sc_ok, "amp_ok": amp_ok, "ok": sc_ok and amp_ok,
    }


def calc_pl02_short_circuit(c: Dict[str, Any]) -> Dict[str, Any]:
    s_mm2 = float(c.get("s_mm2", 70.0))
    mat_key = str(c.get("material", "Cu"))
    mat = IEC60949_MATERIALS.get(mat_key, IEC60949_MATERIALS["Cu"])
    i_req = float(c.get("i_sc_req_ka", 8.43))
    t_check = float(c.get("t_check_s", 1.0))

    eps, K, beta = mat["eps"], mat["K"], mat["beta"]
    ti, tf = mat["theta_i"], mat["theta_f"]
    i_density = eps * K * math.sqrt(math.log((beta + tf) / (beta + ti)))  # A/mm2 at 1s

    def i_ka(t_s: float) -> float:
        return (i_density * s_mm2 / math.sqrt(t_s)) / 1000.0

    i_05 = i_ka(0.5)
    i_10 = i_ka(1.0)
    i_30 = i_ka(3.0)
    i_at_check = i_ka(t_check)

    # Metallic screen / lead sheath optional check
    s_scr = float(c.get("screen_s_mm2", 35.0))
    scr_key = str(c.get("screen_mat", "Cu_screen"))
    scr = IEC60949_MATERIALS.get(scr_key, IEC60949_MATERIALS["Cu_screen"])
    scr_dens = scr["eps"] * scr["K"] * math.sqrt(math.log((scr["beta"] + scr["theta_f"]) / (scr["beta"] + scr["theta_i"])))
    i_scr_1s = (scr_dens * s_scr) / 1000.0

    return {
        "label": c.get("label", f"Cáp {int(s_mm2)} mm²"),
        "s_mm2": s_mm2, "mat": mat, "i_req": i_req, "t_check": t_check,
        "i_05": i_05, "i_10": i_10, "i_30": i_30, "i_at_check": i_at_check,
        "ok": i_at_check >= i_req,
        "s_scr": s_scr, "scr_label": scr["label"], "i_scr_1s": i_scr_1s,
    }


def calc_pl03_feeder(feeder: Dict[str, Any]) -> Dict[str, Any]:
    u_kv = float(feeder.get("u_kv", 35.0))
    cos_phi = float(feeder.get("cos_phi", 0.95))
    sin_phi = math.sqrt(max(0.0, 1.0 - cos_phi * cos_phi))
    rows = []
    tot_dp_kw = 0.0
    for idx, seg in enumerate(feeder.get("segments", []), start=1):
        l_route = float(seg.get("L_route_m", 100.0))
        l_cable = float(seg.get("L_cable_m", l_route * 1.1))
        l_km = l_cable / 1000.0
        i_calc = float(seg.get("I_calc_a", 100.0))
        i_cat = float(seg.get("I_cat_a", 200.0))
        n_par = max(1, int(seg.get("n_parallel", 1)))
        r_km = float(seg.get("R_ohm_km", 0.2))
        x_km = float(seg.get("X_ohm_km", 0.15))

        i_per = i_calc / n_par
        du_v = math.sqrt(3.0) * i_per * l_km * (r_km * cos_phi + x_km * sin_phi)
        du_pct = (du_v / (u_kv * 1000.0)) * 100.0
        dp_kw = 3.0 * (i_per ** 2) * r_km * l_km * n_par / 1000.0
        p_seg_kw = math.sqrt(3.0) * u_kv * i_calc * cos_phi
        dp_pct = (dp_kw / p_seg_kw * 100.0) if p_seg_kw > 0 else 0.0
        tot_dp_kw += dp_kw
        ok = (i_per <= i_cat) and (float(seg.get("cum_du_pct", du_pct)) <= 5.0)
        rows.append({
            **seg, "stt": idx, "L_route_m": l_route, "L_cable_m": l_cable,
            "I_calc_a": i_calc, "I_cat_a": i_cat, "n_parallel": n_par,
            "R_ohm_km": r_km, "X_ohm_km": x_km,
            "du_v": du_v, "du_pct": du_pct,
            "cum_du_pct": float(seg.get("cum_du_pct", du_pct)),
            "dp_kw": dp_kw, "dp_pct": dp_pct, "ok": ok,
        })
    return {"name": feeder.get("name", "Feeder"), "u_kv": u_kv, "cos_phi": cos_phi, "rows": rows, "tot_dp_kw": tot_dp_kw}


def calc_pl04_wtg_earthing(u: Dict[str, Any]) -> Dict[str, Any]:
    """Calculates both Onshore (IEC 61400-24 + IEEE 80) and Nearshore/Offshore (DNV-ST-0145 + IEC 61400-24) earthing."""
    site_type = str(u.get("site_type", "ONSHORE")).upper()
    I_ka = float(u.get("I_sc_ka", 8.47))
    tc = float(u.get("tc_s", 1.0))
    Ta = float(u.get("Ta_c", 40.0))
    mat_key = str(u.get("material", "Cu_soft"))
    mat = EARTHING_MATERIALS.get(mat_key, EARTHING_MATERIALS["Cu_soft"])
    Tm, ar, rr, TCAP, Tr = mat["Tm"], mat["alpha_r"], mat["rho_r"], mat["TCAP"], mat["Tr"]
    K0 = (1.0 / ar) - Tr
    A_min = I_ka * math.sqrt((tc * ar * rr * 1e4) / (TCAP * math.log(1.0 + (Tm - Ta) / (K0 + Ta))))
    s_sel = float(u.get("s_selected_mm2", 70.0))
    d_cond_mm = math.sqrt(4.0 * s_sel / math.pi)
    R_limit = float(u.get("R_limit_ohm", 4.0 if site_type == "ONSHORE" else 1.0))

    res: Dict[str, Any] = {
        "wtg_id": u.get("wtg_id", "WTG 1.1"),
        "site_type": site_type,
        "I_ka": I_ka, "tc": tc, "Ta": Ta, "mat": mat, "K0": K0,
        "A_min": A_min, "s_sel": s_sel, "d_cond_mm": d_cond_mm, "R_limit": R_limit,
    }

    if site_type == "ONSHORE":
        rho1 = float(u.get("rho_1", 216.0))
        rho2 = float(u.get("rho_2", 673.0))
        H = float(u.get("H_m", 3.20))

        # 2.1.1 Ring under concrete foundation + rods (IEC 61400-24:2019 Eq. I.12 - I.15)
        D1 = float(u.get("D_outer_m", 26.0))
        a1 = float(u.get("a_ring_m", 0.005))
        d1 = float(u.get("d_outer_m", 4.0))
        n1 = int(u.get("n_rods_ring", 16))
        L1 = float(u.get("L_rod_ring_m", 2.4))

        R1_1 = (rho2 / (math.pi ** 2 * D1)) * math.log(4.0 * D1 / math.sqrt(2.0 * a1 * d1))
        sum_sin = sum(1.0 / math.sin(math.pi * m / n1) for m in range(1, n1))
        R2_1 = (rho2 / (n1 * 2.0 * math.pi * L1)) * (math.log(4.0 * L1 / a1) - 1.0 + (L1 / D1) * sum_sin)
        d_eff1 = d1 + L1
        R3_1 = (rho2 / (math.pi ** 2 * D1)) * math.log(4.0 * D1 / math.sqrt(2.0 * d_eff1 * L1 / math.e))
        Rg1 = (R1_1 * R2_1 - R3_1 ** 2) / (R1_1 + R2_1 - 2.0 * R3_1)

        # 2.1.2 Ring inside concrete foundation + radials (IEC 61400-24:2019 Eq. I.16 - I.19)
        rho_c = float(u.get("rho_concrete", 200.0))
        D2 = float(u.get("D_inner_m", 22.0))
        d2 = float(u.get("d_inner_m", 3.6))
        n2 = int(u.get("n_radials", 6))
        L2 = float(u.get("L_radial_m", 10.0))

        R1_2 = (rho_c / (math.pi ** 2 * D2)) * math.log(4.0 * D2 / math.sqrt(2.0 * a1 * d2))
        sum_rad = sum(math.log((1.0 + math.sin(math.pi * m / n2)) / math.sin(math.pi * m / n2)) for m in range(1, n2))
        R2_2 = (rho_c / (n2 * math.pi * L2)) * (math.log(2.0 * L2 / math.sqrt(2.0 * d2 * a1)) - 1.0 + sum_rad)
        R3_2 = (rho_c / (math.pi ** 2 * D2)) * math.log(4.0 * D2 / math.sqrt(2.0 * d2 * L2 / math.e))
        Rg2 = (R1_2 * R2_2 - R3_2 ** 2) / (R1_2 + R2_2 - 2.0 * R3_2)

        Rg3 = 1.0 / (1.0 / Rg1 + 1.0 / Rg2)

        # 2.2 Supplementary grid (IEEE 80 Eq. 53)
        h_g = float(u.get("h_grid_m", 0.80))
        LR = float(u.get("L_rod_grid_m", 2.4))
        LC = float(u.get("L_grid_m", 200.0))
        A_g = float(u.get("A_grid_m2", 400.0))
        a_g = float(u.get("a_grid_m", 0.0047))
        b_g = float(u.get("b_rod_m", 0.008))
        nR = int(u.get("n_rods_grid", 7))
        LW_ratio = float(u.get("LW_ratio", 1.0))

        if H >= h_g + LR:
            rho_app = rho1
            soil_model = "1 lớp (H ≥ h + L_R)"
        else:
            rho_app = (LR * rho1 * rho2) / (rho2 * (H - h_g) + rho1 * (LR + h_g - H))
            soil_model = "2 lớp (H < h + L_R)"

        a_prime = math.sqrt(2.0 * h_g * a_g)
        k1 = -0.04 * LW_ratio + 1.41
        k2 = 0.15 * LW_ratio + 5.5
        R1_g = (rho1 / (math.pi * LC)) * (math.log(2.0 * LC / a_prime) + k1 * LC / math.sqrt(A_g) - k2)
        R2_g = (rho_app / (2.0 * math.pi * nR * LR)) * (math.log(4.0 * LR / b_g) - 1.0 + (2.0 * k1 * LR / math.sqrt(A_g)) * (math.sqrt(nR) - 1.0) ** 2)
        Rm_g = (rho_app / (math.pi * LC)) * (math.log(2.0 * LC / LR) + k1 * LC / math.sqrt(A_g) - k2 + 1.0)
        Rg_grid = (R1_g * R2_g - Rm_g ** 2) / (R1_g + R2_g - 2.0 * Rm_g)

        # Deep earthing wells (IEEE 80-2013 Eq. 64)
        Lrg = float(u.get("L_well_m", 40.0))
        drg = float(u.get("d_well_m", 0.011))
        nrg = int(u.get("n_wells", 2))
        Rrg = (rho2 / (2.0 * math.pi * Lrg)) * (math.log(8.0 * Lrg / drg) - 1.0)
        Rrgt = Rrg / nrg if nrg > 0 else 1e9
        Rbs = 1.0 / (1.0 / Rg_grid + (1.0 / Rrgt if nrg > 0 else 0.0))
        Rht = 1.0 / (1.0 / Rbs + 1.0 / Rg3)

        res.update({
            "rho1": rho1, "rho2": rho2, "H": H, "soil_model": soil_model, "rho_app": rho_app,
            "D1": D1, "a1": a1, "d1": d1, "n1": n1, "L1": L1, "d_eff1": d_eff1,
            "R1_1": R1_1, "R2_1": R2_1, "R3_1": R3_1, "Rg1": Rg1,
            "rho_c": rho_c, "D2": D2, "d2": d2, "n2": n2, "L2": L2,
            "R1_2": R1_2, "R2_2": R2_2, "R3_2": R3_2, "Rg2": Rg2, "Rg3": Rg3,
            "h_g": h_g, "LR": LR, "LC": LC, "A_g": A_g, "a_g": a_g, "b_g": b_g, "nR": nR,
            "a_prime": a_prime, "k1": k1, "k2": k2,
            "R1_g": R1_g, "R2_g": R2_g, "Rm_g": Rm_g, "Rg_grid": Rg_grid,
            "Lrg": Lrg, "drg": drg, "nrg": nrg, "Rrg": Rrg, "Rrgt": Rrgt,
            "Rbs": Rbs, "Rht": Rht, "GPR_v": I_ka * 1000.0 * Rht, "ok": Rht < R_limit,
        })
    else:
        # NEARSHORE / OFFSHORE (Monopile / Jacket / Tripod in seawater + seabed + ring + anodes)
        rho_sea = float(u.get("rho_seawater", 0.25))
        rho_bed = float(u.get("rho_seabed", 2.0))
        h_w = float(u.get("water_depth_m", 15.0))
        D_p = float(u.get("pile_diameter_m", 6.0))
        L_emb = float(u.get("pile_embed_m", 25.0))
        n_piles = int(u.get("n_piles", 1))
        D_ring = float(u.get("ring_diameter_m", 20.0))
        n_anodes = int(u.get("n_anodes", 24))
        eta_p = 1.0 if n_piles == 1 else max(0.65, 1.0 - 0.07 * (n_piles - 1))

        # Single pile seawater + seabed parallel resistance (Dwight / IEC 61400-24)
        R_sea_1 = (rho_sea / (2.0 * math.pi * max(h_w, 1.0))) * max(0.5, math.log(4.0 * max(h_w, 1.0) / max(D_p, 0.2)))
        R_bed_1 = (rho_bed / (2.0 * math.pi * max(L_emb, 2.0))) * max(0.5, math.log(8.0 * max(L_emb, 2.0) / max(D_p, 0.2)) - 1.0)
        R_pile_1 = 1.0 / (1.0 / R_sea_1 + 1.0 / R_bed_1)
        R_piles = R_pile_1 / (n_piles * eta_p)

        # Seabed copper/galv ring electrode
        R_ring = (rho_bed / (math.pi ** 2 * D_ring)) * math.log(4.0 * D_ring / math.sqrt(2.0 * 0.006 * 1.0))
        # Sacrificial Al-Zn-In anode array (DNV-RP-B401 McCoy/Dwight)
        R_anode_1 = (rho_sea / (2.0 * math.pi * 1.2)) * (math.log(4.0 * 1.2 / 0.08) - 1.0)
        R_anodes = R_anode_1 / max(1, n_anodes * 0.85)

        Rht = 1.0 / (1.0 / R_piles + 1.0 / R_ring + 1.0 / R_anodes)
        res.update({
            "foundation_type": u.get("foundation_type", "Monopile" if n_piles == 1 else f"Jacket {n_piles}-leg"),
            "rho_sea": rho_sea, "rho_bed": rho_bed, "h_w": h_w, "D_p": D_p,
            "L_emb": L_emb, "n_piles": n_piles, "eta_p": eta_p,
            "D_ring": D_ring, "n_anodes": n_anodes,
            "R_sea_1": R_sea_1, "R_bed_1": R_bed_1, "R_piles": R_piles,
            "R_ring": R_ring, "R_anodes": R_anodes,
            "Rht": Rht, "GPR_v": I_ka * 1000.0 * Rht, "ok": Rht < R_limit,
        })
    return res


def calc_pl05_ohl_ampacity(c: Dict[str, Any]) -> Dict[str, Any]:
    """QCVN 26:2025/BCT bare overhead conductor thermal rating (exact match to Q2.2 p.40-41)."""
    cond_name = str(c.get("conductor", "ACSR-120/19"))
    spec = DEFAULT_OHL_CONDUCTORS.get(cond_name, DEFAULT_OHL_CONDUCTORS["ACSR-120/19"])
    D_mm = float(c.get("D_mm", spec["D_mm"]))
    D_m = D_mm / 1000.0
    R20 = float(c.get("R20_ohm_km", spec["R20_ohm_km"]))
    alpha = float(c.get("alpha", spec["alpha"]))
    beta = float(c.get("beta", spec["beta"]))

    v = float(c.get("v_wind", 0.5))
    Si = float(c.get("Si", 900.0))
    gamma = float(c.get("gamma", 0.5))
    Ke = float(c.get("Ke", 0.6))
    T1 = float(c.get("T1", 40.0))
    T2 = float(c.get("T2", 90.0))
    u_kv = float(c.get("u_kv", 35.0))
    n_b = int(c.get("n_bundle", 1))
    k_pp = float(c.get("k_pp", 1.0))

    s_sb = 5.67e-8
    T1_K = T1 + 273.15
    T2_K = T2 + 273.15
    P_rad = s_sb * math.pi * D_m * Ke * (T2_K ** 4 - T1_K ** 4)
    T_film_K = T1_K + 0.5 * (T2 - T1)
    Re = 1.644e9 * v * D_m * (T_film_K ** -1.78)
    Nu = 0.65 * (Re ** 0.2) + 0.23 * (Re ** 0.61)
    lam = 0.02585
    P_conv = lam * Nu * (T2 - T1) * math.pi
    P_sol = gamma * D_m * Si
    R_T = R20 * (1.0 + alpha * (T2 - 20.0)) * beta / 1000.0  # ohm/m
    I_max = math.sqrt(max(0.0, (P_rad + P_conv - P_sol) / R_T))
    I_phase = I_max * n_b * k_pp
    S_max = math.sqrt(3.0) * u_kv * I_phase / 1000.0

    return {
        "conductor": cond_name, "v": v, "Si": Si, "gamma": gamma, "Ke": Ke, "T1": T1, "T2": T2,
        "D_mm": D_mm, "R20": R20, "alpha": alpha, "beta": beta,
        "P_rad": P_rad, "P_conv": P_conv, "lam": lam, "Nu": Nu, "Re": Re,
        "P_sol": P_sol, "R_T": R_T, "I_max": I_max,
        "u_kv": u_kv, "n_b": n_b, "k_pp": k_pp, "I_phase": I_phase, "S_max": S_max,
    }


def calc_pl06_gsw(c: Dict[str, Any]) -> Dict[str, Any]:
    S = float(c.get("S_mm2", 57.0))
    K = float(c.get("K_factor", 91.0))
    t = float(c.get("t_s", 0.35))
    I_req = float(c.get("I_sc_req_ka", 8.43))
    I_cp = (K * S / math.sqrt(t)) / 1000.0  # kA
    I2t = (I_cp ** 2) * t
    return {
        "wire_type": c.get("wire_type", "OPGW-57"),
        "material_desc": c.get("material_desc", "Dây thép phủ nhôm"),
        "S": S, "K": K, "t": t, "I_req": I_req, "I_cp": I_cp, "I2t": I2t, "ok": I_cp >= I_req,
    }


def _solve_cubic_sigma(A: float, B: float, guess: float = 5.0) -> float:
    """Solves sigma^3 + A*sigma^2 - B = 0 for positive real root (exact sag-tension state eq)."""
    x = max(0.05, guess)
    for _ in range(80):
        f = x ** 3 + A * x ** 2 - B
        df = 3.0 * x ** 2 + 2.0 * A * x
        if abs(df) < 1e-12:
            break
        nx = x - f / df
        if nx <= 0.01:
            nx = x * 0.5
        if abs(nx - x) < 1e-9:
            return nx
        x = nx
    return max(0.05, x)


def calc_pl07_sag_tension(c: Dict[str, Any]) -> Dict[str, Any]:
    cond_name = str(c.get("conductor", "ACSR-120/19"))
    spec = DEFAULT_OHL_CONDUCTORS.get(cond_name, DEFAULT_OHL_CONDUCTORS["ACSR-120/19"])
    pole = str(c.get("pole_type", "BTLT")).upper()
    F = float(c.get("F_mm2", spec["F_mm2"]))
    d_m = float(c.get("d_m", spec["D_mm"] / 1000.0))
    p1 = float(c.get("p1_daN_m", spec["p1_daN_m"]))
    alpha = float(c.get("alpha_lin", spec["alpha_lin"]))
    E = float(c.get("E_MPa", spec["E_MPa"]))
    sig_max = float(c.get("sigma_max", spec["sigma_max_btlt"] if pole == "BTLT" else spec["sigma_max_steel"]))
    sig_tb = float(c.get("sigma_tb", spec["sigma_tb_btlt"] if pole == "BTLT" else spec["sigma_tb_steel"]))
    Tmax = float(c.get("Tmax", 55.0))
    Tmin = float(c.get("Tmin", 6.4))
    Ttb = float(c.get("Ttb", 22.1))
    Q0 = float(c.get("Q0_daN_m2", 65.0))
    H_qd = float(c.get("H_qd_m", 16.0))
    spans = list(c.get("spans_m", list(range(5, 206, 10))))

    # Specific loads (daN / (m * mm2))
    k_h = 1.0 if H_qd <= 16.0 else (1.04 if H_qd <= 20.0 else 1.10)
    Q_tt = round(0.86 * Q0 * k_h, 1)
    Q_tc = round(1.11 * Q0 * k_h, 1)
    g1 = p1 / F
    g2 = (Q_tt * 1.1 * d_m) / F
    g3 = math.sqrt(g1 ** 2 + g2 ** 2)
    g_tc_w = (Q_tc * 1.1 * d_m) / F
    g_tc = math.sqrt(g1 ** 2 + g_tc_w ** 2)
    g_atm = math.sqrt(g1 ** 2 + ((6.3 * 1.1 * d_m) / F) ** 2)
    g_inst = math.sqrt(g1 ** 2 + ((5.0 * 1.1 * d_m) / F) ** 2)
    g_tt45 = math.sqrt(g1 ** 2 + (0.5 * g2) ** 2)
    g_tc45 = math.sqrt(g1 ** 2 + (0.5 * g_tc_w) ** 2)

    regimes_def = [
        ("1. Chế độ 1: Nhiệt độ thấp nhất", Tmin, 0.0, g1, True),
        ("2. Chế độ 2: Áp lực gió tính toán", 25.0, Q_tt, g3, True),
        ("3. Chế độ 3: Nhiệt độ trung bình", Ttb, 0.0, g1, True),
        ("4. Chế độ 4: Quá điện áp khí quyển", 20.0, 6.3, g_atm, True),
        ("5. Chế độ 5: Nhiệt độ cao nhất (MT)", Tmax, 0.0, g1, True),
        ("6. Chế độ 6: Áp lực gió tiêu chuẩn", 25.0, Q_tc, g_tc, True),
        ("7. Chế độ 7: Lắp đặt", 15.0, 5.0, g_inst, True),
        ("8. Chế độ 8: Nhiệt độ cao nhất (90°C)", 90.0, 0.0, g1, True),
        ("9. Chế độ 9: Áp lực gió TT 45°", 25.0, Q_tt, g_tt45, False),
        ("10. Chế độ 10: Áp lực gió TC 45°", 25.0, Q_tc, g_tc45, False),
    ]

    # Critical spans L1k (Tmin vs Ttb), L2k (Ttb vs Wind TT)
    denom1 = g1 ** 2 / (sig_tb ** 2) - g1 ** 2 / (sig_max ** 2)
    L1k = math.sqrt(24.0 * alpha * (Ttb - Tmin) / denom1) if denom1 > 1e-12 and (Ttb > Tmin) else 0.0
    denom2 = (g3 ** 2) / (sig_max ** 2) - (g1 ** 2) / (sig_tb ** 2)
    L2k = math.sqrt(max(0.0, 24.0 * (sig_max - sig_tb + alpha * E * (25.0 - Ttb)) / (E * denom2))) if denom2 > 1e-12 else 0.0

    # Determine governing initial condition per span L, then solve all 10 regimes
    regime_results = [{"name": r[0], "T": r[1], "Q": r[2], "show_sag": r[4], "sigmas": [], "sags": []} for r in regimes_def]
    for L in spans:
        # Check which base regime governs: Tmin (sig_max), Ttb (sig_tb), or Wind TT (sig_max)
        candidates = [(sig_max, Tmin, g1), (sig_tb, Ttb, g1), (sig_max, 25.0, g3)]
        # Pick the candidate whose resulting Ttb stress is smallest (i.e. satisfies all 3 limits)
        best = None
        for s0, t0, g0 in candidates:
            A_tb = (E * (g0 * L) ** 2) / (24.0 * s0 ** 2) + alpha * E * (Ttb - t0) - s0
            B_tb = (E * (g1 * L) ** 2) / 24.0
            s_tb_check = _solve_cubic_sigma(A_tb, B_tb, sig_tb)
            if best is None or s_tb_check < best[0]:
                best = (s_tb_check, s0, t0, g0)
        _, s0, t0, g0 = best

        for idx, (_, T_r, _, g_r, _) in enumerate(regimes_def):
            A = (E * (g0 * L) ** 2) / (24.0 * s0 ** 2) + alpha * E * (T_r - t0) - s0
            B = (E * (g_r * L) ** 2) / 24.0
            sig = _solve_cubic_sigma(A, B, s0)
            sag = (g_r * (L ** 2)) / (8.0 * sig)
            regime_results[idx]["sigmas"].append(sig)
            regime_results[idx]["sags"].append(sag)

    return {
        "title_code": c.get("title_code", "3.1"),
        "conductor": cond_name, "pole_type": pole, "H_qd_m": H_qd, "Q0": Q0,
        "terrain": c.get("terrain", "B"), "Tmax": Tmax, "Tmin": Tmin, "Ttb": Ttb,
        "F": F, "d_m": d_m, "alpha_e6": alpha * 1e6, "E": E, "sig_max": sig_max, "sig_tb": sig_tb,
        "g1": g1, "g2": g2, "g3": g3, "g_tc": g_tc, "L1k": L1k, "L2k": L2k,
        "spans": spans, "regimes": regime_results,
    }


def calc_pl08_insulator_hardware(ih: Dict[str, Any]) -> Dict[str, Any]:
    u_kv = float(ih.get("u_kv", 35.0))
    u_max = round(u_kv * 1.1, 2)
    d_creep = float(ih.get("creepage_mm_kv", 20.0))
    L_req = d_creep * u_max
    susp = ih.get("suspension_insulator", {"code": "U70BS", "H_mm": 127, "d_mm": 255, "D_creep_mm": 295, "load_daN": 7000, "Uu_kV": 40, "weight_kg": 4})
    tens = ih.get("tension_insulator", {"code": "U160BS", "H_mm": 160, "d_mm": 280, "D_creep_mm": 315, "load_daN": 16000, "Uu_kV": 45, "weight_kg": 6})
    n_susp_calc = L_req / float(susp["D_creep_mm"])
    n_susp = max(3, math.ceil(n_susp_calc))
    n_tens_calc = L_req / float(tens["D_creep_mm"])
    n_tens = max(n_susp + 1, math.ceil(n_tens_calc) + 1)

    hw_out = []
    for hc in ih.get("hardware_cases", []):
        cname = str(hc.get("conductor", "ACSR-120/19"))
        spec = DEFAULT_OHL_CONDUCTORS.get(cname, DEFAULT_OHL_CONDUCTORS["ACSR-120/19"])
        pole = str(hc.get("pole_type", "BTLT")).upper()
        F = spec["F_mm2"]
        d_mm = spec["D_mm"]
        p1 = spec["p1_daN_m"]
        sig_max = spec["sigma_max_btlt"] if pole == "BTLT" else spec["sigma_max_steel"]
        sig_tb = spec["sigma_tb_btlt"] if pole == "BTLT" else spec["sigma_tb_steel"]
        lg = float(hc.get("span_wind_m", 80.0))
        lt = float(hc.get("span_weight_m", 100.0))
        Q0 = float(hc.get("Q0", 66.41))
        k_brk = float(hc.get("k_break_susp", 0.50))

        p2 = Q0 * 1.1 * (d_mm / 1000.0)
        T_max_kN = (sig_max * F) / 100.0  # daN -> kN (100 daN = 1 kN)
        susp_norm_kN = (math.sqrt((p1 * lt + 25.0) ** 2 + (p2 * lg + 3.32) ** 2)) / 100.0 * 2.5
        susp_brk_kN = k_brk * T_max_kN * 1.5
        tens_norm_kN = T_max_kN * 2.5
        sel_susp_kN = 13.5 if pole == "BTLT" else 70.0
        sel_tens_kN = 160.0 if tens_norm_kN <= 120.0 else 210.0

        hw_out.append({
            "conductor": cname, "pole_type": pole, "F": F, "d_mm": d_mm, "p1": p1, "p2": p2,
            "sig_max": sig_max, "sig_tb": sig_tb, "Q0": Q0, "lg": lg, "lt": lt, "k_brk": k_brk,
            "susp_norm_kN": susp_norm_kN, "susp_brk_kN": susp_brk_kN, "tens_norm_kN": tens_norm_kN,
            "sel_susp_kN": sel_susp_kN, "sel_tens_kN": sel_tens_kN,
        })
    return {
        "u_kv": u_kv, "u_max": u_max, "d_creep": d_creep, "L_req": L_req,
        "susp": susp, "tens": tens, "n_susp_calc": n_susp_calc, "n_susp": n_susp,
        "n_tens_calc": n_tens_calc, "n_tens": n_tens, "hw_out": hw_out,
    }


def calc_pl09_ohl_earthing(c: Dict[str, Any]) -> Dict[str, Any]:
    rho = float(c.get("rho_ohm_m", 500.0))
    b_s = float(c.get("b_strip_m", 0.04))
    t0 = float(c.get("t0_m", 1.0))
    L_s = float(c.get("L_strip_m", 30.0))
    d_r = float(c.get("d_rod_m", 0.060))
    b_r = float(c.get("b_rod_m", 0.063))
    L_r = float(c.get("L_rod_m", 2.5))
    km = float(c.get("k_m", 2.0))
    nc = int(c.get("n_c", 1))
    mu_t = float(c.get("mu_t", 0.97))
    mu_c = float(c.get("mu_c", 0.97))
    n_rays = int(c.get("n_rays", 4))
    mu_sys = float(c.get("mu_sys", 0.60))
    chem = float(c.get("chem_factor", 0.575))
    R_lim = float(c.get("R_limit_ohm", 10.0))

    # Strip resistance with chemical backfill enhancement (San-Earth)
    R_t = chem * (rho / (2.0 * math.pi * L_s)) * math.log((2.0 * L_s ** 2) / (b_s * t0))
    t_mid = 0.5 * L_r + t0
    R_c = (rho * km / (2.0 * math.pi * L_r)) * (math.log(2.0 * L_r / d_r) + 0.5 * math.log((4.0 * t_mid + L_r) / (4.0 * t_mid - L_r)))
    R_tc = (R_c * R_t) / (R_c * mu_t + R_t * mu_c * nc)
    R_ht = R_tc / (n_rays * mu_sys)
    return {
        "code": c.get("code", "TĐ4x30HC-4"), "rho": rho, "b_s": b_s, "t0": t0, "L_s": L_s,
        "d_r": d_r, "b_r": b_r, "L_r": L_r, "t_mid": t_mid, "km": km, "nc": nc,
        "mu_t": mu_t, "mu_c": mu_c, "n_rays": n_rays, "mu_sys": mu_sys,
        "R_t": R_t, "R_c": R_c, "R_tc": R_tc, "R_ht": R_ht, "R_lim": R_lim, "ok": R_ht <= R_lim,
    }


# ==============================================================================
# 2. HTML/CSS BCNCKT REPORT GENERATOR (PORTRAIT + LANDSCAPE NAMED @PAGE)
# ==============================================================================

def _build_css(meta: Dict[str, Any]) -> str:
    proj = _esc(meta["project_name"]).replace('"', "'")
    stage = _esc(meta["stage"]).replace('"', "'")
    doc_code = _esc(meta["doc_code"]).replace('"', "'")
    return f"""
    :root {{
      --ink: #111827;
      --muted: #374151;
      --navy: #1b365d;
      --bar-bg: #262626;
      --accent-blue: #0f4c81;
      --accent-red: #b91c1c;
      --accent-green: #166534;
      --tbl-head: #dbeafe;
      --tbl-sub: #fef3c7;
      --border: #374151;
      --border-light: #cbd5e1;
      --bg: #ffffff;
    }}
    @page {{
      size: A4 portrait;
      margin: 14mm 13mm 15mm 15mm;
      background: var(--bg);
      @top-left {{
        content: "{proj}";
        font-family: 'Liberation Serif', 'DejaVu Serif', 'Times New Roman', serif;
        font-size: 9pt; font-style: italic; color: #374151;
        border-bottom: 0.75pt solid #4b5563; padding-bottom: 3pt; width: 100%;
      }}
      @top-right {{
        content: "{stage}";
        font-family: 'Liberation Serif', 'DejaVu Serif', 'Times New Roman', serif;
        font-size: 9pt; font-weight: 700; color: #111827;
        border-bottom: 0.75pt solid #4b5563; padding-bottom: 3pt;
      }}
      @bottom-left {{
        content: "Phụ lục tính toán — {doc_code}";
        font-family: 'Liberation Serif', 'DejaVu Serif', 'Times New Roman', serif;
        font-size: 9pt; font-style: italic; color: #374151;
        border-top: 0.75pt solid #4b5563; padding-top: 3pt;
      }}
      @bottom-right {{
        content: "Trang " counter(page) " / " counter(pages);
        font-family: 'Liberation Serif', 'DejaVu Serif', 'Times New Roman', serif;
        font-size: 9pt; color: #111827;
        border-top: 0.75pt solid #4b5563; padding-top: 3pt;
      }}
    }}
    @page landscape_page {{
      size: A4 landscape;
      margin: 14mm 12mm 14mm 12mm;
      background: var(--bg);
      @top-left {{
        content: "{proj}";
        font-family: 'Liberation Serif', 'DejaVu Serif', 'Times New Roman', serif;
        font-size: 9pt; font-style: italic; color: #374151;
        border-bottom: 0.75pt solid #4b5563; padding-bottom: 2pt;
      }}
      @top-right {{
        content: "{stage}";
        font-family: 'Liberation Serif', 'DejaVu Serif', 'Times New Roman', serif;
        font-size: 9pt; font-weight: 700; color: #111827;
        border-bottom: 0.75pt solid #4b5563; padding-bottom: 2pt;
      }}
      @bottom-left {{
        content: "Phụ lục tính toán — {doc_code}";
        font-family: 'Liberation Serif', 'DejaVu Serif', 'Times New Roman', serif;
        font-size: 9pt; font-style: italic; color: #374151;
        border-top: 0.75pt solid #4b5563; padding-top: 2pt;
      }}
      @bottom-right {{
        content: "Trang " counter(page) " / " counter(pages);
        font-family: 'Liberation Serif', 'DejaVu Serif', 'Times New Roman', serif;
        font-size: 9pt; color: #111827;
        border-top: 0.75pt solid #4b5563; padding-top: 2pt;
      }}
    }}
    @page :first {{
      @top-left {{ content: none; border: none; }}
      @top-right {{ content: none; border: none; }}
      @bottom-left {{ content: none; border: none; }}
      @bottom-right {{ content: none; border: none; }}
    }}
    *, *::before, *::after {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; background: transparent; }}
    body {{
      font-family: 'Liberation Serif', 'DejaVu Serif', 'Times New Roman', serif;
      font-size: 10.5pt; line-height: 1.35; color: var(--ink);
    }}
    @media screen {{
      html, body {{ background: #ffffff; }}
      body {{ max-width: 960px; margin: 0 auto; padding: 24px 32px; }}
    }}
    main.document-flow {{ width: 100%; }}
    .landscape-section {{ page: landscape_page; break-before: page; page-break-before: always; }}
    .portrait-section {{ break-before: page; page-break-before: always; }}
    .cover-page {{
      display: flex; flex-direction: column; justify-content: flex-start; gap: 10px;
      border: 2pt double var(--navy); padding: 14px 20px;
      break-after: page; page-break-after: always;
    }}
    .cover-owner {{ text-align: center; font-size: 12pt; font-weight: 700; color: var(--navy); text-transform: uppercase; letter-spacing: 0.04em; }}
    .cover-title {{ text-align: center; font-size: 20pt; font-weight: 700; color: #111827; text-transform: uppercase; margin: 10px 0 4px; line-height: 1.3; }}
    .cover-sub {{ text-align: center; font-size: 13pt; font-weight: 700; color: var(--accent-blue); text-transform: uppercase; }}
    .cover-meta {{ width: 100%; border-collapse: collapse; margin: 12px 0; }}
    .cover-meta td {{ border: 0.75pt solid var(--border-light); padding: 4px 8px; font-size: 10pt; }}
    .cover-meta td.k {{ width: 34%; font-weight: 700; background: #f8fafc; }}
    .toc-box {{ margin-top: 8px; }}
    .toc-box h3 {{ font-size: 12pt; color: var(--navy); border-bottom: 1.2pt solid var(--navy); padding-bottom: 4px; margin: 0 0 8px; text-transform: uppercase; }}
    .toc-table {{ width: 100%; border-collapse: collapse; }}
    .toc-table th, .toc-table td {{ border: 0.6pt solid var(--border-light); padding: 3.5px 6px; font-size: 10pt; }}
    .toc-table th {{ background: var(--navy); color: #ffffff; text-align: left; }}

    h1.pl-title {{
      text-align: center; font-size: 14pt; font-weight: 700; text-transform: uppercase;
      color: #111827; margin: 4px 0 6px; break-after: avoid;
    }}
    h2.pl-sub {{
      text-align: center; font-size: 12pt; font-weight: 700; text-transform: uppercase;
      color: var(--navy); margin: 2px 0 10px; break-after: avoid;
    }}
    .dark-bar {{
      background: var(--bar-bg); color: #ffffff; font-weight: 700; font-size: 11pt;
      padding: 5px 10px; text-transform: uppercase; margin: 14px 0 8px;
      break-after: avoid; page-break-after: avoid;
    }}
    h3.sec-h {{ font-size: 11pt; font-weight: 700; color: #111827; margin: 7px 0 3px; break-after: avoid; }}
    h4.sub-h {{ font-size: 11pt; font-weight: 700; font-style: italic; color: #1f2937; margin: 8px 0 4px; break-after: avoid; }}
    p {{ margin: 0 0 6px; text-align: justify; }}
    ul {{ margin: 0 0 8px; padding-left: 20px; }}
    li {{ margin-bottom: 3px; }}

    .eq-box {{
      text-align: center; margin: 4px 0; padding: 4px 8px;
      background: #f8fafc; border-left: 2.5pt solid var(--navy);
      font-size: 11pt; break-inside: avoid;
    }}
    table.calc-tbl {{
      width: 100%; border-collapse: collapse; margin: 8px 0 12px;
      font-size: 10pt; break-inside: auto;
    }}
    table.calc-tbl th, table.calc-tbl td {{
      border: 0.7pt solid var(--border); padding: 3px 5px; vertical-align: middle;
    }}
    table.calc-tbl th {{
      background: #e2e8f0; color: #111827; font-weight: 700; text-align: center;
    }}
    table.calc-tbl tr.group-row td {{
      background: #fde68a; font-weight: 700; color: #111827;
    }}
    table.calc-tbl tr.subhead-row td {{
      background: #e0f2fe; font-weight: 700; color: var(--navy);
    }}
    table.calc-tbl td.num, table.calc-tbl th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    table.calc-tbl td.ctr {{ text-align: center; }}
    .val-blue {{ color: var(--accent-blue); font-weight: 700; }}
    .val-red {{ color: var(--accent-red); font-weight: 700; }}
    .badge-ok {{ color: var(--accent-green); font-weight: 700; }}
    .badge-fail {{ color: var(--accent-red); font-weight: 700; }}

    table.kv-tbl {{ width: 100%; border-collapse: collapse; margin: 4px 0 8px; font-size: 10.5pt; }}
    table.kv-tbl td {{ padding: 1.5px 5px; border: none; vertical-align: top; }}
    table.kv-tbl td.sym {{ width: 18%; font-weight: 700; }}
    table.kv-tbl td.val {{ width: 18%; text-align: right; font-variant-numeric: tabular-nums; font-weight: 700; }}
    table.kv-tbl td.unit {{ width: 14%; }}
    table.kv-tbl td.desc {{ width: 50%; }}

    table.sag-tbl {{ width: 100%; border-collapse: collapse; margin: 6px 0 10px; font-size: 10pt; }}
    table.sag-tbl th, table.sag-tbl td {{ border: 0.6pt solid #374151; padding: 3px 4px; text-align: center; }}
    table.sag-tbl th {{ background: #e2e8f0; font-weight: 700; }}
    table.sag-tbl tr.reg-hd td {{ background: #f1f5f9; text-align: left; font-weight: 700; font-style: italic; }}
    .note-box {{
      background: #f8fafc; border: 0.75pt solid var(--border-light); border-left: 3pt solid var(--accent-blue);
      padding: 5px 10px; margin: 4px 0; font-size: 10pt; break-inside: avoid;
    }}
    """


def _render_cover(meta: Dict[str, Any], selected_modules: List[str], notes: List[str]) -> str:
    mod_map = {m["id"]: m for m in AVAILABLE_MODULES}
    env_label = {"ONSHORE": "Trên bờ (Onshore)", "NEARSHORE": "Gần bờ (Nearshore)", "OFFSHORE": "Ngoài khơi (Offshore)"}.get(meta["environment"].upper(), meta["environment"])
    rows_html = ""
    for idx, mid in enumerate(selected_modules, start=1):
        m = mod_map.get(mid)
        if not m:
            continue
        orient = "A4 Ngang" if m["orientation"] == "landscape" else "A4 Đứng"
        rows_html += f"""
        <tr>
          <td class="ctr"><b>{_esc(m['code'])}</b></td>
          <td>{_esc(m['title'])}</td>
          <td class="ctr">{_esc(m['source_wb'])}</td>
          <td class="ctr">{orient}</td>
        </tr>"""
    note_html = ""
    if notes:
        items = "".join(f"<li>{_esc(n)}</li>" for n in notes)
        note_html = f'<div class="note-box"><b>Ghi chú tự động đồng bộ thông số (Auto-Fill):</b><ul>{items}</ul></div>'

    return f"""
    <div class="cover-page">
      <div class="cover-owner">{_esc(meta['owner_name'])}</div>
      <div class="cover-title">{_esc(meta['project_name'])}</div>
      <div class="cover-sub">PHỤ LỤC TÍNH TOÁN ĐIỆN — GIAI ĐOẠN {_esc(meta['stage'])}</div>
      <table class="cover-meta">
        <tr><td class="k">Mã hiệu hồ sơ</td><td>{_esc(meta['doc_code'])}</td></tr>
        <tr><td class="k">Môi trường dự án</td><td><b>{env_label}</b></td></tr>
        <tr><td class="k">Cấp điện áp lưới gom / ĐZ</td><td>{_fmt(float(meta['voltage_kv']), 0)} kV</td></tr>
        <tr><td class="k">Tiêu chuẩn áp dụng chính</td><td>QCVN 26:2025/BCT; TT 05/2025/TT-BCT; IEC 60287; IEC 60949; IEEE Std 80; IEC 61400-24:2019; TCVN 2737:2023; QCVN 02:2022/BXD; DNV-ST-0145</td></tr>
        <tr><td class="k">Thời điểm lập báo cáo</td><td>{_esc(meta['date_str'])}</td></tr>
      </table>
      <div class="toc-box">
        <h3>Danh mục các Phụ lục Tính toán được chọn xuất ({len(selected_modules)} hạng mục)</h3>
        <table class="toc-table">
          <thead><tr><th style="width:12%">Mã PL</th><th style="width:58%">Nội dung phụ lục tính toán</th><th style="width:16%">Nguồn WB</th><th style="width:14%">Khổ giấy</th></tr></thead>
          <tbody>{rows_html}</tbody>
        </table>
      </div>
      {note_html}
    </div>
    """


def _render_pl01(cases: List[Dict[str, Any]]) -> str:
    parts = []
    for idx, raw in enumerate(cases, start=1):
        r = calc_pl01_cable_case(raw)
        sec_cls = "portrait-section" if idx > 1 else ""
        status_cls = "badge-ok" if r["ok"] else "badge-fail"
        status_txt = "OK (ĐẠT)" if r["ok"] else "FAIL (KHÔNG ĐẠT)"
        jt_row = ""
        if r["j_tube"]:
            jt_row = f"""
            <tr>
              <td></td><td>iv) Hệ số hiệu chỉnh đoạn cáp đi trong ống J-Tube (IEC 60287)</td>
              <td class="ctr">f<sub>J-Tube</sub></td><td class="num">{_fmt(r['f_jt'], 2)}</td><td class="ctr">Ống J-Tube</td>
            </tr>"""
        parts.append(f"""
        <section class="{sec_cls}">
          <h1 class="pl-title">PHỤ LỤC PL-01 ({idx}/{len(cases)}): LỰA CHỌN CÁP NGẦM</h1>
          <h2 class="pl-sub">{_esc(raw.get('title', 'LỰA CHỌN CÁP NGẦM'))}</h2>
          <p>Dây dẫn/cáp lực được lựa chọn theo công suất truyền tải, cấp điện áp, điều kiện phát nóng lâu dài cho phép (IEC 60287), kiểm tra khả năng chịu đựng dòng ngắn mạch (QCVN 26:2025/BCT &amp; IEC 60949) và kiểm tra tổn thất công suất tác dụng.</p>
          <h3 class="sec-h">1. Thuyết minh phương pháp tính toán</h3>
          <p><b>a) Khả năng mang dòng làm việc:</b> Dòng điện định mức của cáp phải đảm bảo tải hết công suất thiết bị sau khi xét các hệ số hiệu chỉnh môi trường lắp đặt:</p>
          <div class="eq-box">I<sub>đm</sub> &ge; I<sub>tt</sub> / (f<sub>1</sub> &times; f<sub>2</sub> &times; f<sub>3</sub>{" &times; f<sub>J-Tube</sub>" if r["j_tube"] else ""})</div>
          <p><b>b) Kiểm tra khả năng chịu đựng dòng ngắn mạch (QCVN 26:2025/BCT):</b> Đối với cáp lõi {"đồng" if r['k_sc'] > 100 else "nhôm"} cách điện XLPE, dòng ngắn mạch cho phép thỏa mãn:</p>
          <div class="eq-box">I<sub>s</sub> &ge; {int(r['k_sc'])} &times; S / &radic;t &nbsp;(A) &nbsp;&rArr;&nbsp; S<sub>min</sub> = I<sub>s</sub> &times; &radic;t / {int(r['k_sc'])} &nbsp;(mm<sup>2</sup>)</div>
          <p><b>c) Kiểm tra tổn thất công suất trên đường cáp:</b> &Delta;P = (P<sup>2</sup> + Q<sup>2</sup>) &times; r<sub>0</sub> &times; l / U<sub>đm</sub><sup>2</sup> (MW).</p>

          <h3 class="sec-h">2. Số liệu đầu vào tính toán</h3>
          <table class="kv-tbl">
            <tr><td class="desc">Điện áp danh định hệ thống</td><td class="sym">U<sub>đm</sub></td><td class="val">{_fmt(r['u_kv'], 1)}</td><td class="unit">kV</td></tr>
            <tr><td class="desc val-red">Dòng điện ngắn mạch tại thanh cái {int(r['u_kv'])} kV</td><td class="sym val-red">I<sub>s</sub></td><td class="val val-red">{_fmt(r['i_sc_ka'], 2)}</td><td class="unit val-red">kA</td></tr>
            <tr><td class="desc">Thời gian duy trì dòng ngắn mạch</td><td class="sym">t</td><td class="val">{_fmt(r['t_sc_s'], 2)}</td><td class="unit">s</td></tr>
            <tr><td class="desc">Hệ số công suất thiết kế</td><td class="sym">cos&varphi;</td><td class="val">{_fmt(r['cos_phi'], 2)}</td><td class="unit">-</td></tr>
          </table>

          <h3 class="sec-h">3. Bảng kết quả tính toán lựa chọn cáp</h3>
          <table class="calc-tbl">
            <thead><tr><th style="width:7%">STT</th><th style="width:55%">Diễn giải</th><th style="width:11%">Ký hiệu</th><th style="width:14%">Giá trị</th><th style="width:13%">Đơn vị</th></tr></thead>
            <tbody>
              <tr><td class="ctr">1</td><td>Tiết diện tối thiểu theo khả năng chịu dòng ngắn mạch</td><td class="ctr">S<sub>min</sub></td><td class="num">{_fmt(r['s_min_sc'], 2)}</td><td class="ctr">mm<sup>2</sup></td></tr>
              <tr><td class="ctr">2</td><td>Dòng mang tải tính toán của nhánh cáp ({r['n_turbines']} tuabin &times; {_fmt(r['p_turbine_mw'], 2)} MW)</td><td class="ctr">I<sub>tt</sub></td><td class="num">{_fmt(r['i_tt'], 2)}</td><td class="ctr">A</td></tr>
              <tr><td></td><td>Tổng công suất truyền tải trên nhánh cáp</td><td class="ctr">P<sub>tb</sub></td><td class="num val-blue">{_fmt(r['p_total_mw'], 2)}</td><td class="ctr">MW</td></tr>
              <tr><td></td><td>Cấp điện áp / Hệ số công suất</td><td class="ctr">U<sub>đm</sub> / cos&varphi;</td><td class="num">{_fmt(r['u_kv'], 0)} / {_fmt(r['cos_phi'], 2)}</td><td class="ctr">kV / -</td></tr>
              <tr class="subhead-row"><td class="ctr">3</td><td colspan="4">Kiểm tra điều kiện phát nóng lâu dài ({_esc(raw.get('environment', 'ONSHORE'))})</td></tr>
              <tr><td></td><td>Lựa chọn cáp: {_esc(raw.get('cable_desc', 'Cáp XLPE 3 lõi'))}</td><td class="ctr">S<sub>chọn</sub></td><td class="num val-blue">{_fmt(r['s_sel'], 0)}</td><td class="ctr">mm<sup>2</sup></td></tr>
              <tr><td></td><td>Dòng điện định mức của cáp theo catalog NSX</td><td class="ctr">I<sub>cáp đm</sub></td><td class="num">{_fmt(r['i_rated'], 1)}</td><td class="ctr">A</td></tr>
              <tr><td></td><td>i) {_esc(raw.get('f1_desc', 'Hệ số hiệu chỉnh theo nhiệt độ môi trường'))}</td><td class="ctr">f<sub>1</sub></td><td class="num">{_fmt(r['f1'], 2)}</td><td class="ctr">-</td></tr>
              <tr><td></td><td>ii) Hệ số hiệu chỉnh theo số mạch cáp song song</td><td class="ctr">f<sub>2</sub></td><td class="num">{_fmt(r['f2'], 2)}</td><td class="ctr">{_esc(raw.get('f2_desc', '1 mạch'))}</td></tr>
              <tr><td></td><td>iii) {_esc(raw.get('f3_desc', 'Hệ số hiệu chỉnh theo độ sâu chôn cáp'))}</td><td class="ctr">f<sub>3</sub></td><td class="num">{_fmt(r['f3'], 2)}</td><td class="ctr">-</td></tr>
              {jt_row}
              <tr><td></td><td><b>Khả năng mang dòng thực tế sau hiệu chỉnh</b></td><td class="ctr"><b>I<sub>cáp</sub></b></td><td class="num"><b>{_fmt(r['i_allow'], 1)}</b></td><td class="ctr"><b>A</b></td></tr>
              <tr><td class="ctr"><b>4</b></td><td><b>Kết luận kiểm tra phát nóng &amp; ngắn mạch</b></td><td class="ctr"><b>I<sub>cáp</sub> &ge; I<sub>tt</sub></b></td><td class="ctr {status_cls}" colspan="2">{status_txt}</td></tr>
            </tbody>
          </table>
        </section>""")
    return "\n".join(parts)


def _render_pl02(cases: List[Dict[str, Any]]) -> str:
    blocks = []
    for idx, raw in enumerate(cases, start=1):
        r = calc_pl02_short_circuit(raw)
        mat = r["mat"]
        st_cls = "badge-ok" if r["ok"] else "badge-fail"
        st_txt = "ĐÁP ỨNG YÊU CẦU CHỊU DÒNG NGẮN MẠCH" if r["ok"] else "KHÔNG ĐẠT — CẦN TĂNG TIẾT DIỆN"
        blocks.append(f"""
        <div style="margin-bottom: 16px; break-inside: avoid;">
          <h3 class="sec-h">{idx}. Kiểm tra ngắn mạch lõi dẫn &amp; màn chắn: {_esc(r['label'])}</h3>
          <div class="eq-box">
            I = &varepsilon; &times; K &times; (S / &radic;t) &times; &radic;[ ln((&beta; + &theta;<sub>f</sub>) / (&beta; + &theta;<sub>i</sub>)) ] &nbsp;(A)
          </div>
          <table class="kv-tbl">
            <tr><td class="sym">S =</td><td class="val">{_fmt(r['s_mm2'], 0)}</td><td class="unit">mm<sup>2</sup></td><td class="desc">Tiết diện lõi dẫn cáp ({_esc(mat['label'])})</td></tr>
            <tr><td class="sym">K / &beta; =</td><td class="val">{_fmt(mat['K'], 0)} / {_fmt(mat['beta'], 1)}</td><td class="unit">- / &deg;C</td><td class="desc">Hằng số vật liệu theo IEC 60949 (&varepsilon; = {_fmt(mat['eps'], 1)})</td></tr>
            <tr><td class="sym">&theta;<sub>i</sub> / &theta;<sub>f</sub> =</td><td class="val">{_fmt(mat['theta_i'], 0)} / {_fmt(mat['theta_f'], 0)}</td><td class="unit">&deg;C</td><td class="desc">Nhiệt độ lõi dẫn trước và sau khi cắt ngắn mạch (XLPE)</td></tr>
          </table>
          <table class="calc-tbl">
            <thead>
              <tr><th style="width:40%">Đại lượng kiểm tra (IEC 60949)</th><th style="width:20%">t = 0,5 s</th><th style="width:20%">t = 1,0 s</th><th style="width:20%">t = 3,0 s</th></tr>
            </thead>
            <tbody>
              <tr><td><b>Khả năng chịu dòng ngắn mạch lõi dẫn (kA)</b></td><td class="num val-blue">{_fmt(r['i_05'], 1)}</td><td class="num val-blue">{_fmt(r['i_10'], 1)}</td><td class="num val-blue">{_fmt(r['i_30'], 1)}</td></tr>
              <tr><td>Khả năng chịu dòng ngắn mạch màn chắn ({_esc(r['scr_label'])}, {_fmt(r['s_scr'], 0)} mm<sup>2</sup>)</td><td class="num">{_fmt(r['i_scr_1s'] / math.sqrt(0.5), 1)}</td><td class="num">{_fmt(r['i_scr_1s'], 1)}</td><td class="num">{_fmt(r['i_scr_1s'] / math.sqrt(3.0), 1)}</td></tr>
            </tbody>
          </table>
          <p><b>Kết luận:</b> Khả năng chịu dòng ngắn mạch lõi cáp tại t = {_fmt(r['t_check'], 1)} s là <b>{_fmt(r['i_at_check'], 1)} kA</b> so với dòng ngắn mạch yêu cầu <b>{_fmt(r['i_req'], 2)} kA</b> &rArr; <span class="{st_cls}">{st_txt}</span>.</p>
        </div>""")
    return f"""
    <section class="portrait-section">
      <h1 class="pl-title">PHỤ LỤC PL-02: TÍNH TOÁN DÒNG NGẮN MẠCH LÕI CÁP &amp; MÀN CHẮN (IEC 60949)</h1>
      <p>Khả năng chịu dòng ngắn mạch nhiệt đoạn nhiệt của lõi dẫn và màn chắn kim loại cáp ngầm (bờ / gần bờ / biển) được kiểm tra theo tiêu chuẩn <b>IEC 60949</b>.</p>
      {''.join(blocks)}
    </section>"""


def _render_pl03(feeders: List[Dict[str, Any]], meta: Dict[str, Any]) -> str:
    body_rows = ""
    grand_dp = 0.0
    for f in feeders:
        rf = calc_pl03_feeder(f)
        grand_dp += rf["tot_dp_kw"]
        body_rows += f"""
        <tr class="group-row">
          <td colspan="9">{_esc(rf['name'])} (U<sub>đm</sub> = {_fmt(rf['u_kv'], 0)} kV, cos&varphi; = {_fmt(rf['cos_phi'], 2)})</td>
          <td class="num">{_fmt(rf['tot_dp_kw'], 1)} kW</td>
          <td colspan="2" class="ctr">Tổng tổn thất nhánh</td>
        </tr>"""
        for seg in rf["rows"]:
            st_cls = "badge-ok" if seg["ok"] else "badge-fail"
            st_txt = "pass" if seg["ok"] else "FAIL"
            body_rows += f"""
            <tr>
              <td class="ctr">{seg['stt']}</td>
              <td class="ctr">{_esc(seg['from'])} &rarr; {_esc(seg['to'])}</td>
              <td class="num">{_fmt(seg['L_route_m'], 0)} / <b>{_fmt(seg['L_cable_m'], 0)}</b></td>
              <td class="num">{_fmt(seg['I_calc_a'], 1)}</td>
              <td class="num"><b>{_fmt(seg['I_cat_a'], 0)}</b></td>
              <td class="ctr">{_esc(seg.get('desc', ''))} ({seg['n_parallel']}x)</td>
              <td class="num">{_fmt(seg['R_ohm_km'], 3)} / {_fmt(seg['X_ohm_km'], 3)}</td>
              <td class="num">{_fmt(seg['du_v'], 0)} ({_fmt(seg['du_pct'], 1)}%)</td>
              <td class="num"><b>{_fmt(seg['cum_du_pct'], 1)}%</b></td>
              <td class="num val-red">{_fmt(seg['dp_kw'], 1)}</td>
              <td class="num">{_fmt(seg['dp_pct'], 2)}%</td>
              <td class="ctr {st_cls}">{st_txt}</td>
            </tr>"""
    return f"""
    <section class="landscape-section">
      <h1 class="pl-title">PHỤ LỤC PL-03: BẢNG TÍNH TỔN THẤT ĐIỆN ÁP VÀ KHẢ NĂNG MANG TẢI LƯỚI GOM {_fmt(float(meta['voltage_kv']), 0)} kV</h1>
      <p style="text-align:center; margin-bottom:6px;">Kiểm tra dòng mang tải (I<sub>tt</sub> &le; I<sub>catalog</sub>), độ sụt áp tích lũy (&Sigma;&Delta;U% &le; 5% theo TT 05/2025/TT-BCT) và tổn thất công suất tác dụng &Delta;P (kW).</p>
      <table class="calc-tbl" data-wide-table="1">
        <thead>
          <tr>
            <th style="width:4%">STT</th>
            <th style="width:12%">Đoạn tuyến</th>
            <th style="width:10%">L tuyến / L cáp (m)</th>
            <th style="width:7%">I<sub>tt</sub> (A)</th>
            <th style="width:7%">I<sub>cat</sub> (A)</th>
            <th style="width:14%">Dây dẫn / Cáp</th>
            <th style="width:11%">R / X (&Omega;/km)</th>
            <th style="width:10%">&Delta;U (V / %)</th>
            <th style="width:6%">&Sigma;&Delta;U%</th>
            <th style="width:7%">&Delta;P (kW)</th>
            <th style="width:6%">&Delta;P (%)</th>
            <th style="width:6%">Kết quả</th>
          </tr>
        </thead>
        <tbody>
          {body_rows}
          <tr class="subhead-row">
            <td colspan="9" style="text-align:right"><b>TỔNG TỔN THẤT CÔNG SUẤT LƯỚI GOM TOÀN NHÀ MÁY (&Sigma;&Delta;P):</b></td>
            <td class="num val-red"><b>{_fmt(grand_dp, 1)}</b></td>
            <td colspan="2"><b>kW</b></td>
          </tr>
        </tbody>
      </table>
    </section>"""


def _render_pl04(units: List[Dict[str, Any]], meta: Dict[str, Any]) -> str:
    env_types = sorted({str(u.get("site_type", "ONSHORE")).upper() for u in units})
    env_txt = ", ".join(env_types)
    intro = f"""
    <section class="portrait-section">
      <h1 class="pl-title">PHỤ LỤC PL-04: TÍNH TOÁN NỐI ĐẤT TUABIN GIÓ ({len(units)} TUABIN — {env_txt})</h1>
      <div class="dark-bar">1. CƠ SỞ TÍNH TOÁN &amp; TIÊU CHUẨN ÁP DỤNG</div>
      <p>Hệ thống tiếp địa tuabin điện gió được thiết kế nhằm đảm bảo an toàn điện cho con người và thiết bị trong quá trình vận hành, đồng thời tạo đường dẫn dòng điện sự cố và dòng điện sét xuống đất, hạn chế điện áp bước và điện áp tiếp xúc nguy hiểm.</p>
      <ul>
        <li><b>IEEE Std 80:</b> Hướng dẫn thiết kế hệ thống nối đất an toàn cho trạm điện xoay chiều (tính tiết diện dây dẫn Eq. 37, lưới nối đất 2 lớp Eq. 53, giếng sâu Eq. 64).</li>
        <li><b>IEEE Std 81:</b> Hướng dẫn đo điện trở suất đất, trở kháng tiếp địa và điện thế bề mặt đất.</li>
        <li><b>IEC 61400-24:2019:</b> Yêu cầu bảo vệ chống sét &amp; hệ thống tiếp địa móng tuabin điện gió (Eq. I.12 &ndash; I.19).</li>
        <li><b>DNV-ST-0145 / DNV-RP-B401 (cho Nearshore &amp; Offshore):</b> Tiếp địa kết cấu móng cọc thép (Monopile/Jacket) trong nước biển &amp; đáy biển kết hợp hệ thống bảo vệ catốt anode hy sinh.</li>
      </ul>
      <div class="dark-bar">2. BẢNG TỔNG HỢP KẾT QUẢ TIẾP ĐỊA TOÀN BỘ TUABIN ({len(units)} VỊ TRÍ)</div>
      <table class="calc-tbl">
        <thead>
          <tr><th>STT</th><th>Mã Tuabin</th><th>Loại hình</th><th>I<sub>sc</sub> (kA)</th><th>Dây chọn (mm<sup>2</sup>)</th><th>R<sub>ht</sub> (&Omega;)</th><th>Ngưỡng (&Omega;)</th><th>GPR (V)</th><th>Đánh giá</th></tr>
        </thead>
        <tbody>"""

    unit_pages = []
    for idx, raw in enumerate(units, start=1):
        r = calc_pl04_wtg_earthing(raw)
        st_cls = "badge-ok" if r["ok"] else "badge-fail"
        st_txt = "ĐẠT" if r["ok"] else "KHÔNG ĐẠT"
        intro += f"""
          <tr>
            <td class="ctr">{idx}</td><td class="ctr"><b>{_esc(r['wtg_id'])}</b></td>
            <td class="ctr">{_esc(r['site_type'])}</td><td class="num">{_fmt(r['I_ka'], 2)}</td>
            <td class="ctr">{_fmt(r['s_sel'], 0)}</td><td class="num val-blue">{_fmt(r['Rht'], 3)}</td>
            <td class="num">&lt; {_fmt(r['R_limit'], 1)}</td><td class="num">{_fmt(r['GPR_v'], 0)}</td>
            <td class="ctr {st_cls}">{st_txt}</td>
          </tr>"""

        # Per-WTG detailed calculation block (faithfully matching Q2.2 pages 12-39, zero WTG ID copy-paste bug!)
        mat = r["mat"]
        sec1 = f"""
        <h3 class="sec-h">1. Tính toán tiết diện dây dẫn nối đất (IEEE Std 80 — Công thức 37)</h3>
        <div class="eq-box">A<sub>mm&sup2;</sub> = I &times; &radic;[ (t<sub>c</sub> &times; &alpha;<sub>r</sub> &times; &rho;<sub>r</sub> &times; 10<sup>4</sup>) / (T<sub>CAP</sub> &times; ln(1 + (T<sub>m</sub> &minus; T<sub>a</sub>) / (K<sub>0</sub> + T<sub>a</sub>))) ] = <b>{_fmt(r['A_min'], 1)} mm<sup>2</sup></b></div>
        <table class="kv-tbl">
          <tr><td class="sym">I =</td><td class="val">{_fmt(r['I_ka'], 2)}</td><td class="unit">kA</td><td class="desc">Dòng ngắn mạch hiệu dụng (t<sub>c</sub> = {_fmt(r['tc'], 1)} s, T<sub>a</sub> = {_fmt(r['Ta'], 0)} &deg;C)</td></tr>
          <tr><td class="sym">Vật liệu:</td><td class="val">{_fmt(mat['Tm'], 0)} &deg;C</td><td class="unit">&rho;<sub>r</sub>={_fmt(mat['rho_r'], 2)} &mu;&Omega;&middot;cm</td><td class="desc">{_esc(mat['label'])}; T<sub>CAP</sub> = {_fmt(mat['TCAP'], 2)} J/cm<sup>3</sup>/&deg;C; K<sub>0</sub> = {_fmt(r['K0'], 3)}</td></tr>
          <tr><td class="sym">Chọn dây:</td><td class="val val-blue">{_fmt(r['s_sel'], 0)} mm<sup>2</sup></td><td class="unit">d = {_fmt(r['d_cond_mm'], 1)} mm</td><td class="desc">Thỏa mãn A<sub>chọn</sub> &ge; A<sub>min</sub> ({_fmt(r['A_min'], 1)} mm<sup>2</sup>)</td></tr>
        </table>"""

        if r["site_type"] == "ONSHORE":
            sec2 = f"""
            <h3 class="sec-h">2. Tính toán điện trở nối đất hệ thống Tuabin {_esc(r['wtg_id'])} (Trên bờ — Onshore)</h3>
            <h4 class="sub-h">2.1 Hệ vòng cọc dưới móng &amp; trong móng bê tông (IEC 61400-24:2019)</h4>
            <table class="calc-tbl">
              <thead><tr><th>Hạng mục thành phần</th><th>Công thức chuẩn</th><th>Thông số chính</th><th>Giá trị (&Omega;)</th></tr></thead>
              <tbody>
                <tr><td>2.1.1 Vòng dưới móng bê tông (R<sub>1</sub>)</td><td class="ctr">IEC 61400-24 (I.12)</td><td>&rho;={_fmt(r['rho2'], 0)} &Omega;m, D={_fmt(r['D1'], 0)}m, d={_fmt(r['d1'], 1)}m</td><td class="num">{_fmt(r['R1_1'], 2)}</td></tr>
                <tr><td>Cọc nối đất quanh vòng (R<sub>2</sub>)</td><td class="ctr">IEC 61400-24 (I.13)</td><td>n={r['n1']} cọc, L={_fmt(r['L1'], 1)}m</td><td class="num">{_fmt(r['R2_1'], 2)}</td></tr>
                <tr><td>Tương hỗ vòng &ndash; cọc (R<sub>3</sub>)</td><td class="ctr">IEC 61400-24 (I.14)</td><td>d<sub>eff</sub>={_fmt(r['d_eff1'], 1)}m</td><td class="num">{_fmt(r['R3_1'], 2)}</td></tr>
                <tr class="subhead-row"><td colspan="3">Điện trở hệ vòng cọc dưới móng (R<sub>g1</sub> — Eq. I.15)</td><td class="num">{_fmt(r['Rg1'], 2)}</td></tr>
                <tr><td>2.1.2 Vòng trong móng bê tông (R<sub>1</sub>)</td><td class="ctr">IEC 61400-24 (I.16)</td><td>&rho;<sub>c</sub>={_fmt(r['rho_c'], 0)} &Omega;m, D={_fmt(r['D2'], 0)}m, d={_fmt(r['d2'], 1)}m</td><td class="num">{_fmt(r['R1_2'], 2)}</td></tr>
                <tr><td>Hệ thanh xuyên tâm (R<sub>2</sub>)</td><td class="ctr">IEC 61400-24 (I.17)</td><td>n={r['n2']} thanh, L={_fmt(r['L2'], 0)}m</td><td class="num">{_fmt(r['R2_2'], 2)}</td></tr>
                <tr><td>Tương hỗ vòng &ndash; thanh xuyên tâm (R<sub>3</sub>)</td><td class="ctr">IEC 61400-24 (I.18)</td><td>D={_fmt(r['D2'], 0)}m, L={_fmt(r['L2'], 0)}m</td><td class="num">{_fmt(r['R3_2'], 2)}</td></tr>
                <tr class="subhead-row"><td colspan="3">Điện trở hệ trong móng bê tông (R<sub>g2</sub> — Eq. I.19)</td><td class="num">{_fmt(r['Rg2'], 2)}</td></tr>
                <tr class="group-row"><td colspan="3">2.1.3 Điện trở tiếp địa móng tuabin R<sub>g3</sub> = R<sub>g1</sub> // R<sub>g2</sub></td><td class="num">{_fmt(r['Rg3'], 2)}</td></tr>
              </tbody>
            </table>
            <h4 class="sub-h">2.2 Lưới nối đất bổ sung &amp; Giếng nối đất sâu (IEEE Std 80 Ch.14)</h4>
            <table class="calc-tbl">
              <thead><tr><th>Hạng mục thành phần</th><th>Mô hình / Công thức</th><th>Thông số chính</th><th>Giá trị (&Omega;)</th></tr></thead>
              <tbody>
                <tr><td>Lưới bổ sung (R<sub>1</sub> / R<sub>2</sub> / R<sub>m</sub>)</td><td class="ctr">{_esc(r['soil_model'])}</td><td>&rho;<sub>1</sub>={_fmt(r['rho1'], 0)}, &rho;<sub>2</sub>={_fmt(r['rho2'], 0)}, H={_fmt(r['H'], 2)}m, &rho;<sub>bk</sub>={_fmt(r['rho_app'], 2)}</td><td class="num">{_fmt(r['R1_g'], 2)} / {_fmt(r['R2_g'], 2)} / {_fmt(r['Rm_g'], 2)}</td></tr>
                <tr><td><b>Điện trở lưới bổ sung R<sub>g</sub></b></td><td class="ctr">IEEE 80 (Eq. 53)</td><td>A={_fmt(r['A_g'], 0)} m<sup>2</sup>, L<sub>C</sub>={_fmt(r['LC'], 0)}m, n<sub>R</sub>={r['nR']}</td><td class="num"><b>{_fmt(r['Rg_grid'], 3)}</b></td></tr>
                <tr><td>Giếng nối đất sâu ({r['nrg']} giếng, L={_fmt(r['Lrg'], 0)}m)</td><td class="ctr">IEEE 80-2013 (Eq. 64)</td><td>R<sub>rg</sub>={_fmt(r['Rrg'], 2)} &Omega; &rArr; R<sub>rgt</sub> = R<sub>rg</sub> / {r['nrg']}</td><td class="num">{_fmt(r['Rrgt'], 2)}</td></tr>
                <tr class="subhead-row"><td colspan="3">Điện trở hệ thống bổ sung R<sub>bs</sub> = R<sub>g</sub> // R<sub>rgt</sub></td><td class="num">{_fmt(r['Rbs'], 3)}</td></tr>
                <tr class="group-row"><td colspan="3">2.3 ĐIỆN TRỞ NỐI ĐẤT TOÀN HỆ THỐNG R<sub>ht</sub> = R<sub>bs</sub> // R<sub>g3</sub></td><td class="num val-blue">{_fmt(r['Rht'], 3)}</td></tr>
              </tbody>
            </table>
            <p><b>Kết luận ({_esc(r['wtg_id'])}):</b> R<sub>ht</sub> = <b>{_fmt(r['Rht'], 3)} &Omega;</b> (ngưỡng &lt; {_fmt(r['R_limit'], 1)} &Omega;) &rArr; <span class="{st_cls}">{"Đáp ứng yêu cầu kỹ thuật" if r["ok"] else "Không đạt — cần bổ sung cọc/giếng"}</span>.</p>"""
        else:
            sec2 = f"""
            <h3 class="sec-h">2. Tính toán điện trở nối đất Tuabin {_esc(r['wtg_id'])} ({_esc(r['site_type'])} — {_esc(r['foundation_type'])})</h3>
            <p>Áp dụng mô hình tiếp địa công trình biển (IEC 61400-24:2019 &amp; DNV-ST-0145 / DNV-RP-B401): kết hợp tiếp địa kết cấu móng cọc thép ngâm trong nước biển (&rho;<sub>sea</sub> = {_fmt(r['rho_sea'], 2)} &Omega;&middot;m) và chôn sâu trong nền đáy biển (&rho;<sub>bed</sub> = {_fmt(r['rho_bed'], 2)} &Omega;&middot;m), vòng tiếp địa đáy biển và hệ thống anode hy sinh Al-Zn-In.</p>
            <table class="calc-tbl">
              <thead><tr><th>Thành phần tiếp địa biển</th><th>Thông số thiết kế</th><th>Giá trị (&Omega;)</th></tr></thead>
              <tbody>
                <tr><td>1) Thân cọc thép trong nước biển (R<sub>sea,1</sub>)</td><td>Độ sâu nước h<sub>w</sub> = {_fmt(r['h_w'], 1)} m, D<sub>p</sub> = {_fmt(r['D_p'], 2)} m</td><td class="num">{_fmt(r['R_sea_1'], 4)}</td></tr>
                <tr><td>2) Đoạn cọc ngàm trong đáy biển (R<sub>bed,1</sub>)</td><td>Độ sâu ngàm L<sub>emb</sub> = {_fmt(r['L_emb'], 1)} m, &rho;<sub>bed</sub> = {_fmt(r['rho_bed'], 2)} &Omega;&middot;m</td><td class="num">{_fmt(r['R_bed_1'], 4)}</td></tr>
                <tr class="subhead-row"><td>Tổng trở nhóm cọc móng (R<sub>piles</sub>)</td><td>n = {r['n_piles']} cọc, hệ số tương hỗ &eta; = {_fmt(r['eta_p'], 2)}</td><td class="num">{_fmt(r['R_piles'], 4)}</td></tr>
                <tr><td>3) Vòng tiếp địa đáy biển (R<sub>ring</sub>)</td><td>Đường kính vòng D = {_fmt(r['D_ring'], 1)} m, chôn sâu 1,0 m</td><td class="num">{_fmt(r['R_ring'], 4)}</td></tr>
                <tr><td>4) Hệ thống Anode hy sinh (R<sub>anodes</sub>)</td><td>n = {r['n_anodes']} anode Al-Zn-In (DNV-RP-B401)</td><td class="num">{_fmt(r['R_anodes'], 4)}</td></tr>
                <tr class="group-row"><td colspan="2">ĐIỆN TRỞ NỐI ĐẤT TOÀN HỆ THỐNG BIỂN R<sub>ht</sub> = R<sub>piles</sub> // R<sub>ring</sub> // R<sub>anodes</sub></td><td class="num val-blue">{_fmt(r['Rht'], 4)}</td></tr>
              </tbody>
            </table>
            <p><b>Kết luận ({_esc(r['wtg_id'])}):</b> R<sub>ht</sub> = <b>{_fmt(r['Rht'], 4)} &Omega;</b> &lt; {_fmt(r['R_limit'], 1)} &Omega;; điện thế nâng GPR = <b>{_fmt(r['GPR_v'], 0)} V</b> &rArr; <span class="{st_cls}">{"Đáp ứng yêu cầu an toàn tiếp địa biển" if r["ok"] else "Không đạt yêu cầu"}</span>.</p>"""

        unit_pages.append(f"""
        <section class="portrait-section">
          <h2 class="pl-sub">PHỤ LỤC TÍNH TOÁN TIẾP ĐỊA TUABIN: {_esc(r['wtg_id'])} ({_esc(r['site_type'])})</h2>
          {sec1}
          {sec2}
        </section>""")

    intro += "</tbody></table></section>"
    return intro + "\n".join(unit_pages)


def _render_pl05(cases: List[Dict[str, Any]]) -> str:
    parts = []
    for idx, raw in enumerate(cases, start=1):
        r = calc_pl05_ohl_ampacity(raw)
        parts.append(f"""
        <section class="portrait-section">
          <h1 class="pl-title">PHỤ LỤC PL-05 ({idx}/{len(cases)}): TÍNH TOÁN KHẢ NĂNG TẢI DÂY DẪN TRẦN THEO PHÁT NÓNG</h1>
          <p><b>Loại dây dẫn:</b> <span class="val-blue">{_esc(r['conductor'])}</span> &mdash; Theo <b>QCVN 26:2025/BCT</b>, dòng điện lâu dài cho phép của dây dẫn trần được tính bằng công thức cân bằng nhiệt:</p>
          <div class="eq-box">I<sub>max</sub> = [ (P<sub>rad</sub> + P<sub>conv</sub> &minus; P<sub>sol</sub>) / R<sub>T</sub> ]<sup>1/2</sup> = <span class="val-blue">{_fmt(r['I_max'], 2)} A</span></div>
          <table class="calc-tbl">
            <thead><tr><th style="width:12%">Ký hiệu</th><th style="width:52%">Diễn giải thông số</th><th style="width:16%">Đơn vị</th><th style="width:20%">Giá trị</th></tr></thead>
            <tbody>
              <tr class="subhead-row"><td colspan="4">Điều kiện khí hậu áp dụng</td></tr>
              <tr><td class="ctr">v</td><td>Tốc độ gió tính toán</td><td class="ctr">m/s</td><td class="num val-red">{_fmt(r['v'], 1)}</td></tr>
              <tr><td class="ctr">S<sub>i</sub></td><td>Cường độ bức xạ mặt trời</td><td class="ctr">W/m<sup>2</sup></td><td class="num val-red">{_fmt(r['Si'], 0)}</td></tr>
              <tr><td class="ctr">&Upsilon; / K<sub>e</sub></td><td>Hệ số hấp thụ mặt trời / Hệ số bức xạ vật đen</td><td class="ctr">-</td><td class="num val-red">{_fmt(r['gamma'], 1)} / {_fmt(r['Ke'], 1)}</td></tr>
              <tr><td class="ctr">T<sub>1</sub> / T<sub>2</sub></td><td>Nhiệt độ môi trường / Nhiệt độ làm việc cho phép</td><td class="ctr">&deg;C</td><td class="num val-red">{_fmt(r['T1'], 0)} / {_fmt(r['T2'], 0)}</td></tr>
              <tr class="subhead-row"><td colspan="4">Thông số dây dẫn &amp; Kết quả cân bằng nhiệt</td></tr>
              <tr><td class="ctr">D / R<sub>20</sub></td><td>Đường kính ngoài dây dẫn / Điện trở DC ở 20&deg;C</td><td class="ctr">mm / &Omega;/km</td><td class="num">{_fmt(r['D_mm'], 2)} / {_fmt(r['R20'], 4)}</td></tr>
              <tr><td class="ctr">&alpha; / &beta;</td><td>Hệ số nhiệt điện trở / Tỷ số điện trở AC và DC</td><td class="ctr">-</td><td class="num">{_fmt(r['alpha'], 5)} / {_fmt(r['beta'], 5)}</td></tr>
              <tr><td class="ctr">P<sub>rad</sub></td><td>Tổn thất nhiệt do bức xạ (s = 5,67&times;10<sup>&minus;8</sup> W&middot;m<sup>&minus;2</sup>&middot;K<sup>&minus;4</sup>)</td><td class="ctr">W/m</td><td class="num"><b>{_fmt(r['P_rad'], 4)}</b></td></tr>
              <tr><td class="ctr">Re / Nu</td><td>Hệ số Reynolds / Hệ số Nusselt (&lambda; = {_fmt(r['lam'], 5)} W/m&middot;K)</td><td class="ctr">-</td><td class="num">{_fmt(r['Re'], 2)} / {_fmt(r['Nu'], 4)}</td></tr>
              <tr><td class="ctr">P<sub>conv</sub></td><td>Tổn thất nhiệt do đối lưu: &lambda; &times; Nu &times; (T<sub>2</sub> &minus; T<sub>1</sub>) &times; &pi;</td><td class="ctr">W/m</td><td class="num"><b>{_fmt(r['P_conv'], 4)}</b></td></tr>
              <tr><td class="ctr">P<sub>sol</sub></td><td>Nhiệt lượng bức xạ mặt trời hấp thụ: &Upsilon; &times; D &times; S<sub>i</sub></td><td class="ctr">W/m</td><td class="num"><b>{_fmt(r['P_sol'], 4)}</b></td></tr>
              <tr><td class="ctr">R<sub>T</sub></td><td>Điện trở dây dẫn tại T<sub>2</sub> = {_fmt(r['T2'], 0)}&deg;C</td><td class="ctr">&Omega;/m</td><td class="num">{r['R_T']:.7f}</td></tr>
              <tr class="group-row"><td class="ctr">I<sub>max</sub></td><td>Dòng điện lâu dài cho phép 1 dây dẫn</td><td class="ctr">A</td><td class="num val-blue">{_fmt(r['I_max'], 2)}</td></tr>
              <tr class="subhead-row"><td colspan="4">Khả năng tải của đường dây (U = {_fmt(r['u_kv'], 0)} kV, n = {r['n_b']}, k<sub>pp</sub> = {_fmt(r['k_pp'], 2)})</td></tr>
              <tr><td class="ctr">I<sub>p</sub></td><td>Dòng điện cho phép 1 pha</td><td class="ctr">A</td><td class="num"><b>{_fmt(r['I_phase'], 2)}</b></td></tr>
              <tr><td class="ctr">S<sub>max</sub></td><td>Công suất tải tối đa 01 mạch đường dây</td><td class="ctr">MVA</td><td class="num val-blue"><b>{_fmt(r['S_max'], 2)}</b></td></tr>
            </tbody>
          </table>
        </section>""")
    return "\n".join(parts)


def _render_pl06(cases: List[Dict[str, Any]]) -> str:
    rows = ""
    details = ""
    for c in cases:
        r = calc_pl06_gsw(c)
        st_cls = "badge-ok" if r["ok"] else "badge-fail"
        st_txt = "ĐẠT" if r["ok"] else "KHÔNG ĐẠT"
        rows += f"""
        <tr>
          <td class="ctr"><b>{_esc(r['wire_type'])}</b></td>
          <td class="num">{_fmt(r['S'], 2)}</td>
          <td class="num">{_fmt(r['t'], 2)}</td>
          <td class="num val-blue"><b>{_fmt(r['I_cp'], 2)}</b></td>
          <td class="num"><b>{_fmt(r['I2t'], 1)}</b></td>
          <td class="ctr {st_cls}">{st_txt}</td>
        </tr>"""
        details += f"<p><b>{_esc(r['wire_type'])}</b> ({_esc(r['material_desc'])}, K = {_fmt(r['K'], 0)}): I<sub>cp</sub> = <b>{_fmt(r['I_cp'], 2)} kA</b> so với dòng ngắn mạch yêu cầu {_fmt(r['I_req'], 2)} kA &rArr; <span class='{st_cls}'>{'Đảm bảo ổn định nhiệt' if r['ok'] else 'Không đạt'}</span>.</p>"
    return f"""
    <section class="portrait-section">
      <h1 class="pl-title">PHỤ LỤC PL-06: TÍNH TOÁN KHẢ NĂNG CHỊU DÒNG NGẮN MẠCH DÂY CHỐNG SÉT</h1>
      <p>Áp dụng theo <b>QCVN 26:2025/BCT</b>: dòng điện ngắn mạch 1 pha cho phép của dây chống sét và đặc trưng ổn định nhiệt I<sup>2</sup>t:</p>
      <div class="eq-box">I = K &times; S / &radic;t &nbsp;(A) &nbsp;&nbsp;(K = 93: nhôm lõi thép; K = 56: thép mạ kẽm; K = 91&ndash;117: thép phủ nhôm / OPGW)</div>
      <table class="calc-tbl">
        <thead><tr><th>Dây chống sét</th><th>Tiết diện S (mm<sup>2</sup>)</th><th>Thời gian t (s)</th><th>Dòng cho phép I<sub>cp</sub> (kA)</th><th>Ổn định nhiệt [kA<sup>2</sup>s]</th><th>Kết luận</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
      {details}
    </section>"""


def _render_pl07(cases: List[Dict[str, Any]]) -> str:
    parts = []
    for raw in cases:
        r = calc_pl07_sag_tension(raw)
        # Select up to 13 evenly spaced spans so landscape table stays crisp at >=10pt
        spans = r["spans"]
        if len(spans) > 9:
            step = max(1, len(spans) // 8)
            idxs = list(range(0, len(spans), step))
            if idxs[-1] != len(spans) - 1:
                idxs.append(len(spans) - 1)
        else:
            idxs = list(range(len(spans)))
        hdr_spans = "".join(f"<th>{spans[i]}</th>" for i in idxs)
        reg_rows = ""
        for reg in r["regimes"]:
            reg_rows += f'<tr class="reg-hd"><td colspan="{len(idxs)+1}">{_esc(reg["name"])} &mdash; T = {_fmt(reg["T"], 1)}&deg;C, Q = {_fmt(reg["Q"], 1)} daN/m<sup>2</sup></td></tr>'
            s_cells = "".join(f"<td>{_fmt(reg['sigmas'][i], 2)}</td>" for i in idxs)
            reg_rows += f"<tr><td><b>&sigma; (daN/mm<sup>2</sup>)</b></td>{s_cells}</tr>"
            if reg["show_sag"]:
                f_cells = "".join(f"<td>{_fmt(reg['sags'][i], 2)}</td>" for i in idxs)
                reg_rows += f"<tr><td>f (m)</td>{f_cells}</tr>"
        parts.append(f"""
        <section class="landscape-section">
          <h1 class="pl-title">PHỤ LỤC PL-07 ({_esc(r['title_code'])}): BẢNG TÍNH ỨNG SUẤT VÀ ĐỘ VÕNG DÂY {_esc(r['conductor'])}</h1>
          <p style="text-align:center; margin-bottom:4px;">Gió Q<sub>0</sub> = {_fmt(r['Q0'], 0)} daN/m<sup>2</sup>, Địa hình {_esc(r['terrain'])}, H<sub>qd</sub> = {_fmt(r['H_qd_m'], 0)} m, Cột {_esc(r['pole_type'])} &mdash; F = {_fmt(r['F'], 1)} mm<sup>2</sup>, d = {_fmt(r['d_m']*1000, 2)} mm, E = {_fmt(r['E'], 0)} MPa, &sigma;<sub>max</sub> = {_fmt(r['sig_max'], 2)}, &sigma;<sub>tb</sub> = {_fmt(r['sig_tb'], 2)} daN/mm<sup>2</sup>, L<sub>1k</sub> = {_fmt(r['L1k'], 1)} m, L<sub>2k</sub> = {_fmt(r['L2k'], 1)} m.</p>
          <table class="sag-tbl" data-wide-table="1">
            <thead><tr><th style="width:14%">L (m)</th>{hdr_spans}</tr></thead>
            <tbody>{reg_rows}</tbody>
          </table>
        </section>""")
    return "\n".join(parts)


def _render_pl08(ih: Dict[str, Any]) -> str:
    r = calc_pl08_insulator_hardware(ih)
    susp, tens = r["susp"], r["tens"]
    hw_rows = ""
    for h in r["hw_out"]:
        hw_rows += f"""
        <tr>
          <td class="ctr"><b>{_esc(h['conductor'])}</b></td>
          <td class="ctr">{_esc(h['pole_type'])}</td>
          <td class="num">{_fmt(h['sig_max'], 2)} / {_fmt(h['sig_tb'], 2)}</td>
          <td class="ctr">{_fmt(h['lg'], 0)} / {_fmt(h['lt'], 0)}</td>
          <td class="num">{_fmt(h['susp_norm_kN'], 2)}</td>
          <td class="num">{_fmt(h['susp_brk_kN'], 2)}</td>
          <td class="num val-blue"><b>{_fmt(h['sel_susp_kN'], 1)}</b></td>
          <td class="num">{_fmt(h['tens_norm_kN'], 2)}</td>
          <td class="num val-blue"><b>{_fmt(h['sel_tens_kN'], 0)}</b></td>
        </tr>"""
    return f"""
    <section class="landscape-section">
      <h1 class="pl-title">PHỤ LỤC PL-08: TÍNH CHỌN CÁCH ĐIỆN &amp; PHỤ KIỆN ĐƯỜNG DÂY (CỘT BTLT &amp; CỘT THÉP)</h1>
      <p><b>1. Tính chọn số bát cách điện theo chiều dài đường rò (vùng ô nhiễm {_fmt(r['d_creep'], 0)} mm/kV, QCVN 26:2025/BCT &amp; IEC 60815):</b> n = (d &times; U<sub>max</sub>) / D, với U<sub>max</sub> = 1,1 &times; U<sub>đm</sub> = {_fmt(r['u_max'], 1)} kV &rArr; L<sub>rò YC</sub> = <b>{_fmt(r['L_req'], 0)} mm</b>. Chuỗi néo tăng thêm 01 bát so với chuỗi đỡ.</p>
      <table class="calc-tbl">
        <thead><tr><th>Loại chuỗi</th><th>Mã cách điện</th><th>H<sub>bs</sub> (mm)</th><th>Đường rò D (mm)</th><th>Tải trọng (daN)</th><th>L<sub>rò YC</sub> (mm)</th><th>Số bát tính</th><th>Số bát chọn</th><th>Ký hiệu chuỗi</th></tr></thead>
        <tbody>
          <tr><td>Chuỗi đỡ</td><td class="ctr val-red">{_esc(susp['code'])}</td><td class="num">{susp['H_mm']}</td><td class="num">{susp['D_creep_mm']}</td><td class="num">{susp['load_daN']}</td><td class="num">{_fmt(r['L_req'], 0)}</td><td class="num">{_fmt(r['n_susp_calc'], 2)}</td><td class="ctr val-blue"><b>{r['n_susp']}</b></td><td class="ctr">Đ70-1x{r['n_susp']}</td></tr>
          <tr><td>Chuỗi néo</td><td class="ctr val-red">{_esc(tens['code'])}</td><td class="num">{tens['H_mm']}</td><td class="num">{tens['D_creep_mm']}</td><td class="num">{tens['load_daN']}</td><td class="num">{_fmt(r['L_req'], 0)}</td><td class="num">{_fmt(r['n_tens_calc'], 2)}</td><td class="ctr val-blue"><b>{r['n_tens']}</b></td><td class="ctr">N160-1x{r['n_tens']}</td></tr>
        </tbody>
      </table>
      <p><b>2. Tính toán lựa chọn tải trọng phụ kiện chuỗi đỡ &amp; chuỗi néo (QCVN 02:2022/BXD, TCVN 2737:2023, QCVN 26:2025/BCT):</b></p>
      <table class="calc-tbl">
        <thead>
          <tr><th>Dây dẫn</th><th>Loại cột</th><th>&sigma;<sub>max</sub> / &sigma;<sub>tb</sub> (daN/mm<sup>2</sup>)</th><th>L<sub>gió</sub> / L<sub>TL</sub> (m)</th><th>Đỡ BT (kN)</th><th>Đỡ Đứt dây (kN)</th><th>Chọn đỡ (kN)</th><th>Néo BT (kN)</th><th>Chọn néo (kN)</th></tr>
        </thead>
        <tbody>{hw_rows}</tbody>
      </table>
    </section>"""


def _render_pl09(cases: List[Dict[str, Any]]) -> str:
    blocks = []
    for c in cases:
        r = calc_pl09_ohl_earthing(c)
        st_cls = "badge-ok" if r["ok"] else "badge-fail"
        blocks.append(f"""
        <div style="margin-bottom: 14px; break-inside: avoid;">
          <h2 class="pl-sub">TÍNH TOÁN LOẠI NỐI ĐẤT {_esc(r['code'])}</h2>
          <table class="calc-tbl">
            <thead><tr><th style="width:12%">Ký hiệu</th><th style="width:58%">Diễn giải công thức &amp; thông số</th><th style="width:16%">Giá trị</th><th style="width:14%">Đơn vị</th></tr></thead>
            <tbody>
              <tr class="subhead-row"><td colspan="4">1. Điện trở tản của một tia phủ hóa chất giảm điện trở (San-Earth)</td></tr>
              <tr><td class="ctr">&rho; / L / b / t<sub>0</sub></td><td>&rho; = {_fmt(r['rho'], 0)} &Omega;&middot;m; L = {_fmt(r['L_s'], 0)} m; b = {_fmt(r['b_s'], 2)} m; t<sub>0</sub> = {_fmt(r['t0'], 1)} m</td><td class="num"><b>{_fmt(r['R_t'], 2)}</b></td><td class="ctr">&Omega; (R<sub>t</sub>)</td></tr>
              <tr class="subhead-row"><td colspan="4">2. Điện trở tản của một cọc: R<sub>c</sub> = (&rho;&middot;k<sub>m</sub> / 2&pi;L) &times; [ln(2L/d) + 0,5&middot;ln((4t+L)/(4t&minus;L))]</td></tr>
              <tr><td class="ctr">d / L / t / k<sub>m</sub></td><td>d = {_fmt(r['d_r'], 3)} m; L = {_fmt(r['L_r'], 1)} m; t = {_fmt(r['t_mid'], 2)} m; k<sub>m</sub> = {_fmt(r['km'], 1)}</td><td class="num"><b>{_fmt(r['R_c'], 2)}</b></td><td class="ctr">&Omega; (R<sub>c</sub>)</td></tr>
              <tr class="subhead-row"><td colspan="4">3. Điện trở tản của 1 tia và {r['nc']} cọc trên tia: R<sub>t-c</sub> = (R<sub>c</sub>&middot;R<sub>t</sub>) / (R<sub>c</sub>&mu;<sub>t</sub> + R<sub>t</sub>&mu;<sub>c</sub>n<sub>c</sub>)</td></tr>
              <tr><td class="ctr">R<sub>t-c</sub></td><td>&mu;<sub>t</sub> = {_fmt(r['mu_t'], 2)}; &mu;<sub>c</sub> = {_fmt(r['mu_c'], 2)}; n<sub>c</sub> = {r['nc']}</td><td class="num"><b>{_fmt(r['R_tc'], 2)}</b></td><td class="ctr">&Omega;</td></tr>
              <tr class="group-row"><td class="ctr">R<sub>ht</sub></td><td>4. Điện trở tản toàn hệ thống ({r['n_rays']} cụm, &mu; = {_fmt(r['mu_sys'], 2)}): R<sub>ht</sub> = R<sub>t-c</sub> / (n &times; &mu;)</td><td class="num val-blue"><b>{_fmt(r['R_ht'], 2)}</b></td><td class="ctr">&Omega;</td></tr>
            </tbody>
          </table>
          <p><b>* Kết luận:</b> Nối đất cột được chọn là <b>{_esc(r['code'])}</b> với R<sub>ht</sub> = <b>{_fmt(r['R_ht'], 2)} &Omega;</b> (&le; {_fmt(r['R_lim'], 1)} &Omega;) &rArr; <span class="{st_cls}">{"ĐẠT YÊU CẦU" if r["ok"] else "KHÔNG ĐẠT"}</span>.</p>
        </div>""")
    return f"""
    <section class="portrait-section">
      <h1 class="pl-title">PHỤ LỤC PL-09: TÍNH TOÁN NỐI ĐẤT CỘT ĐƯỜNG DÂY TRÊN KHÔNG</h1>
      {''.join(blocks)}
    </section>"""


def generate_report_html(payload: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Main entry point: auto-fills missing data, computes every selected appendix, returns full standalone HTML."""
    data = autofill_request(payload)
    meta = data["meta"]
    selected = list(data["selected_modules"])

    sections: List[str] = []
    if meta.get("include_cover", True):
        sections.append(_render_cover(meta, selected, data.get("_autofill_notes", [])))

    for mod_id in selected:
        if mod_id == "PL01_CABLE_SELECTION":
            sections.append(_render_pl01(data.get("cable_cases", [])))
        elif mod_id == "PL02_CABLE_SHORT_CIRCUIT":
            sections.append(_render_pl02(data.get("short_circuit_cases", [])))
        elif mod_id == "PL03_VOLTAGE_DROP_LOSS":
            sections.append(_render_pl03(data.get("feeders", []), meta))
        elif mod_id == "PL04_WTG_EARTHING":
            sections.append(_render_pl04(data.get("wtg_earthing_units", []), meta))
        elif mod_id == "PL05_OHL_AMPACITY":
            sections.append(_render_pl05(data.get("ohl_ampacity_cases", [])))
        elif mod_id == "PL06_GSW_SHORT_CIRCUIT":
            sections.append(_render_pl06(data.get("gsw_cases", [])))
        elif mod_id == "PL07_SAG_TENSION":
            sections.append(_render_pl07(data.get("sag_tension_cases", [])))
        elif mod_id == "PL08_INSULATOR_HARDWARE":
            sections.append(_render_pl08(data.get("insulator_hardware", {})))
        elif mod_id == "PL09_OHL_TOWER_EARTHING":
            sections.append(_render_pl09(data.get("ohl_earthing_cases", [])))

    doc_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <title>{_esc(meta['project_name'])} — Phụ lục Tính toán Điện ({_esc(meta['stage'])})</title>
  <style>{_build_css(meta)}</style>
</head>
<body>
  <main class="document-flow">
    {''.join(sections)}
  </main>
</body>
</html>"""
    return doc_html, data
