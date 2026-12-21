"""
Standards Database v3.0 (IEC / IEEE / QCVN / TCVN / DNV / TT 05/2025 / TT 12/2025 / QĐ 789).
Single source of truth for all engineering constants, limits, and standard tables.
"""
from __future__ import annotations

import math
from typing import Dict, Any, List, Tuple

MU_0: float = 4.0 * math.pi * 1e-7          # H/m
EPS_0: float = 8.8541878128e-12             # F/m
G_ACCEL: float = 9.80665                    # m/s^2
STEFAN_BOLTZMANN: float = 5.670374419e-8    # W/(m^2*K^4)

IEC_60949_MATERIALS: Dict[str, Dict[str, Any]] = {
    "Cu": {
        "name": "Đồng (Copper)",
        "rho_20": 1.7241e-8, "alpha_20": 0.00393, "beta": 234.5,
        "sigma_c": 3.45e6, "K_iec60949": 226.0, "K_standard_90_250": 143.0,
        "standard": "IEC 60949 Table I",
    },
    "Al": {
        "name": "Nhôm (Aluminium)",
        "rho_20": 2.8264e-8, "alpha_20": 0.00403, "beta": 228.0,
        "sigma_c": 2.50e6, "K_iec60949": 148.0, "K_standard_90_250": 94.0,
        "standard": "IEC 60949 Table I",
    },
    "Pb": {
        "name": "Chì hợp kim (Lead alloy sheath)",
        "rho_20": 21.4e-8, "alpha_20": 0.00400, "beta": 230.0,
        "sigma_c": 1.45e6, "K_iec60949": 41.0, "K_standard_90_250": 23.5,
        "standard": "IEC 60949 Table I",
    },
    "Steel": {
        "name": "Thép mạ kẽm (Galvanized steel wire/armour)",
        "rho_20": 13.8e-8, "alpha_20": 0.00450, "beta": 202.0,
        "sigma_c": 3.80e6, "K_iec60949": 78.0, "K_standard_90_250": 51.0,
        "standard": "IEC 60949 Table I",
    },
    "StainlessSteel": {
        "name": "Thép không gỉ (Stainless steel)",
        "rho_20": 72.0e-8, "alpha_20": 0.00100, "beta": 980.0,
        "sigma_c": 3.90e6, "K_iec60949": 61.0, "K_standard_90_250": 30.0,
        "standard": "IEC 60949 Table I",
    },
    "AlCladSteel": {
        "name": "Thép bọc nhôm ACS (OPGW)",
        "rho_20": 8.48e-8, "alpha_20": 0.00360, "beta": 257.8,
        "sigma_c": 3.20e6, "K_iec60949": 102.0, "K_standard_90_250": 68.0,
        "standard": "IEEE Std 80 / IEC 60949",
    },
}

IEC_60949_MEDIA: Dict[str, Dict[str, Any]] = {
    "XLPE": {"name": "XLPE insulation", "sigma": 2.4e6, "rho_th": 3.5, "standard": "IEC 60949 Table II"},
    "EPR": {"name": "EPR insulation", "sigma": 2.0e6, "rho_th": 3.5, "standard": "IEC 60949 Table II"},
    "PVC": {"name": "PVC oversheath / bedding", "sigma": 1.7e6, "rho_th": 5.0, "standard": "IEC 60949 Table II"},
    "PE": {"name": "PE / HDPE oversheath", "sigma": 2.4e6, "rho_th": 3.5, "standard": "IEC 60949 Table II"},
    "PP_YARN": {"name": "Polypropylene yarn bedding (Submarine)", "sigma": 2.0e6, "rho_th": 6.0, "standard": "IEC 60949 / DNV-RP-F401"},
    "SEMI_COND": {"name": "Semiconducting layer / tape", "sigma": 2.4e6, "rho_th": 3.5, "standard": "IEC 60949 Table II"},
    "WATER_BLOCK_TAPE": {"name": "Water-blocking swelling tape", "sigma": 2.0e6, "rho_th": 6.0, "standard": "IEC 60949 / CIGRE TB 490"},
}

IEC_60724_LIMITS: Dict[str, Dict[str, float]] = {
    "XLPE_conductor": {"theta_i_max": 90.0, "theta_f_max": 250.0},
    "PVC_conductor": {"theta_i_max": 70.0, "theta_f_max": 160.0},
    "Cu_screen_PE": {"theta_i_max": 80.0, "theta_f_max": 350.0},
    "Cu_screen_PVC": {"theta_i_max": 80.0, "theta_f_max": 200.0},
    "Pb_sheath": {"theta_i_max": 80.0, "theta_f_max": 200.0},
    "Al_sheath": {"theta_i_max": 80.0, "theta_f_max": 250.0},
    "Steel_armour": {"theta_i_max": 70.0, "theta_f_max": 200.0},
}

IEC_60071_INSULATION: Dict[float, Dict[str, Any]] = {
    22.0: {"Um_kV": 24.0, "LIWL_kV": 125.0, "SIWL_kV": None, "PFWL_kV": 50.0, "standard": "IEC 60071-1"},
    35.0: {"Um_kV": 40.5, "LIWL_kV": 185.0, "SIWL_kV": None, "PFWL_kV": 95.0, "standard": "IEC 60071-1 / QCVN 26:2025"},
    66.0: {"Um_kV": 72.5, "LIWL_kV": 325.0, "SIWL_kV": None, "PFWL_kV": 140.0, "standard": "IEC 60071-1 / DNVGL-ST-0359"},
    110.0: {"Um_kV": 123.0, "LIWL_kV": 550.0, "SIWL_kV": None, "PFWL_kV": 230.0, "standard": "IEC 60071-1"},
    220.0: {"Um_kV": 245.0, "LIWL_kV": 1050.0, "SIWL_kV": 750.0, "PFWL_kV": 460.0, "standard": "IEC 60071-1"},
    500.0: {"Um_kV": 550.0, "LIWL_kV": 1550.0, "SIWL_kV": 1175.0, "PFWL_kV": 680.0, "standard": "IEC 60071-1 / EVN 500kV"},
}

IEC_62271_100_TRV: Dict[float, Dict[str, Any]] = {
    24.0:  {"k_pp": 1.5, "k_af": 1.40, "uc_kV": 41.0,  "t3_us": 88.0,  "rrrv_kV_us": 0.47, "tau_dc_ms": 45.0},
    40.5:  {"k_pp": 1.5, "k_af": 1.40, "uc_kV": 70.0,  "t3_us": 109.0, "rrrv_kV_us": 0.64, "tau_dc_ms": 45.0},
    72.5:  {"k_pp": 1.5, "k_af": 1.40, "uc_kV": 124.0, "t3_us": 100.0, "rrrv_kV_us": 1.24, "tau_dc_ms": 45.0},
    123.0: {"k_pp": 1.3, "k_af": 1.40, "uc_kV": 212.0, "t3_us": 106.0, "rrrv_kV_us": 2.00, "tau_dc_ms": 45.0},
    245.0: {"k_pp": 1.3, "k_af": 1.40, "uc_kV": 364.0, "t3_us": 182.0, "rrrv_kV_us": 2.00, "tau_dc_ms": 45.0},
    550.0: {"k_pp": 1.3, "k_af": 1.40, "uc_kV": 817.0, "t3_us": 408.0, "rrrv_kV_us": 2.00, "tau_dc_ms": 45.0},
}

EVN_QD789_TRV_RULE: Dict[str, Any] = {
    "trv_standard_pu": 2.0,
    "trv_conditional_pu": 2.5,
    "isc_ratio_conditional_pct": 25.0,
    "reference": "Điều 12 Tập 2 QĐ 789/QĐ-EVN",
}

QCVN_26_2025: Dict[str, Any] = {
    "isolated_35kv_ic_limit_A": 10.0,
    "sheath_voltage_normal_V": 100.0,
    "sheath_voltage_public_V": 65.0,
    "voltage_dev_normal_pct": 5.0,
    "voltage_dev_35kv_pct": 5.0,
    "collector_loss_target_pct": 2.5,
    "poc_q_ratio_min": -0.33,
    "poc_q_ratio_max": 0.33,
    "poc_pf_limit": 0.95,
    "earthing_oem_wtg_ohm": 10.0,
    "earthing_target_wtg_ohm": 4.0,
    "earthing_substation_ohm": 0.5,
    "ohl_ground_clearance_m": {22.0: 6.0, 35.0: 6.0, 110.0: 6.0, 220.0: 7.0, 500.0: 11.0},
    "ohl_tower_r_limit": [(100.0, 10.0), (500.0, 15.0), (1000.0, 20.0), (2000.0, 30.0), (5000.0, 30.0)],
    "reference": "QCVN 26:2025/BCT & TT 05/2025/TT-BCT",
}


def get_ohl_tower_r_limit(rho_ohm_m: float) -> float:
    if rho_ohm_m <= 100.0:
        return 10.0
    elif rho_ohm_m <= 500.0:
        return 15.0
    elif rho_ohm_m <= 1000.0:
        return 20.0
    return 30.0


TERRAIN_KZ_TABLE: List[Tuple[float, float, float, float]] = [
    (5.0, 1.00, 0.80, 0.55),
    (10.0, 1.18, 1.00, 0.66),
    (15.0, 1.25, 1.08, 0.74),
    (20.0, 1.31, 1.13, 0.80),
    (30.0, 1.39, 1.22, 0.89),
    (40.0, 1.45, 1.28, 0.96),
    (50.0, 1.50, 1.34, 1.03),
    (60.0, 1.54, 1.38, 1.08),
]


def interpolate_kz(z_m: float, terrain: str = "B") -> float:
    col = {"A": 1, "B": 2, "C": 3}.get(terrain.upper(), 2)
    z = max(5.0, min(60.0, z_m))
    for i in range(len(TERRAIN_KZ_TABLE) - 1):
        z0, z1 = TERRAIN_KZ_TABLE[i][0], TERRAIN_KZ_TABLE[i + 1][0]
        if z0 <= z <= z1:
            v0, v1 = TERRAIN_KZ_TABLE[i][col], TERRAIN_KZ_TABLE[i + 1][col]
            return v0 + (v1 - v0) * (z - z0) / (z1 - z0)
    return TERRAIN_KZ_TABLE[-1][col]


def interpolate_alpha_w(q_tc_dan_m2: float) -> float:
    pts = [(27.0, 1.00), (40.0, 0.85), (55.0, 0.75), (76.0, 0.70), (100.0, 0.70)]
    if q_tc_dan_m2 <= pts[0][0]:
        return pts[0][1]
    if q_tc_dan_m2 >= pts[-1][0]:
        return pts[-1][1]
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if x0 <= q_tc_dan_m2 <= x1:
            return y0 + (y1 - y0) * (q_tc_dan_m2 - x0) / (x1 - x0)
    return 0.70


IEEE_738_AIR_TABLE: List[Tuple[float, float, float, float]] = [
    (0.0, 0.02424, 1.716e-5, 1.293),
    (20.0, 0.02570, 1.813e-5, 1.205),
    (40.0, 0.02710, 1.907e-5, 1.127),
    (60.0, 0.02850, 1.999e-5, 1.060),
    (80.0, 0.02990, 2.088e-5, 1.000),
    (100.0, 0.03140, 2.174e-5, 0.946),
]


def get_ieee738_air_props(t_film_c: float, elevation_m: float = 0.0) -> Dict[str, float]:
    t = max(0.0, min(100.0, t_film_c))
    k_f = 0.02424 + 7.477e-5 * t - 4.407e-9 * (t ** 2)
    mu_f = (1.458e-6 * ((t + 273.0) ** 1.5)) / (t + 383.4)
    rho_f = (1.293 - 1.525e-4 * elevation_m + 6.379e-9 * (elevation_m ** 2)) / (1.0 + 0.00367 * t)
    lambda_interp = IEEE_738_AIR_TABLE[-1][1]
    for i in range(len(IEEE_738_AIR_TABLE) - 1):
        t0, l0, _, _ = IEEE_738_AIR_TABLE[i]
        t1, l1, _, _ = IEEE_738_AIR_TABLE[i + 1]
        if t0 <= t <= t1:
            lambda_interp = l0 + (l1 - l0) * (t - t0) / (t1 - t0)
            break
    return {
        "k_f_W_mK": k_f,
        "lambda_interp_W_mK": lambda_interp,
        "mu_f_kg_ms": mu_f,
        "rho_f_kg_m3": max(0.3, rho_f),
    }


IEC_60815_POLLUTION: Dict[str, Dict[str, Any]] = {
    "I_Light": {"name": "Cấp I - Nhẹ", "lambda_ro_mm_kV": 16.0, "standard": "IEC 60815"},
    "II_Medium": {"name": "Cấp II - Trung bình", "lambda_ro_mm_kV": 20.0, "standard": "IEC 60815"},
    "III_Heavy": {"name": "Cấp III - Nặng", "lambda_ro_mm_kV": 25.0, "standard": "IEC 60815"},
    "IV_VeryHeavy": {"name": "Cấp IV - Rất nặng (Ven biển)", "lambda_ro_mm_kV": 31.0, "standard": "IEC 60815"},
}

IEC_60502_GROUPING_DUCT: Dict[int, float] = {1: 1.00, 2: 0.87, 3: 0.78, 4: 0.72, 6: 0.65}

VIETNAM_DPPA_STANDARDS: Dict[str, Any] = {
    "scf_default": 0.90,
    "economic_discount_rate": 0.10,
    "cit_standard_rate": 0.20,
    "cit_incentive_schedule": [(1, 4, 0.00), (5, 13, 0.05), (14, 15, 0.10), (16, 30, 0.20)],
    "co2_emission_factor_t_per_mwh": 0.6592,
    "co2_shadow_price_usd_per_t": 15.0,
    "reference": "Luật Điện lực 61/2024/QH15, TT 12/2025/TT-BCT, QĐ 1508/QĐ-BCT, NĐ 80/2024 & NĐ 57/2025/NĐ-CP",
}
