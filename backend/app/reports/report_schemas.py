"""
report_schemas.py — Data schemas & auto-fill defaults for the Customizable PDF Engineering Report Engine (v5.0).
Supports Onshore, Nearshore, and Offshore wind/power projects across 9 selectable appendices (PL-01 .. PL-09)
modeled faithfully on Vietnamese BCNCKT / TKCS calculation report format (QCVN 26:2025/BCT, IEEE Std 80,
IEC 61400-24:2019, IEC 60949, IEC 60287, TCVN 2737:2023, QCVN 02:2022/BXD, DNV-ST-0145).
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any


# Standard catalog defaults used for auto-filling any omitted user fields
DEFAULT_OHL_CONDUCTORS: Dict[str, Dict[str, float]] = {
    "ACSR-120/19": {
        "D_mm": 15.15, "R20_ohm_km": 0.244, "alpha": 0.00403, "beta": 1.00955,
        "F_mm2": 136.4, "p1_daN_m": 0.474, "alpha_lin": 19.0e-6, "E_MPa": 8169.1,
        "sigma_max_btlt": 6.0, "sigma_tb_btlt": 4.0, "sigma_max_steel": 13.70, "sigma_tb_steel": 7.61,
    },
    "ACSR-185/29": {
        "D_mm": 18.80, "R20_ohm_km": 0.159, "alpha": 0.00403, "beta": 1.00955,
        "F_mm2": 211.0, "p1_daN_m": 0.732, "alpha_lin": 19.2e-6, "E_MPa": 8200.0,
        "sigma_max_btlt": 6.0, "sigma_tb_btlt": 4.0, "sigma_max_steel": 13.00, "sigma_tb_steel": 7.20,
    },
    "ACSR-240/32": {
        "D_mm": 21.60, "R20_ohm_km": 0.1182, "alpha": 0.00403, "beta": 1.00955,
        "F_mm2": 275.7, "p1_daN_m": 0.926, "alpha_lin": 19.5e-6, "E_MPa": 8250.0,
        "sigma_max_btlt": 6.0, "sigma_tb_btlt": 4.0, "sigma_max_steel": 12.25, "sigma_tb_steel": 6.81,
    },
    "ACSR-300/39": {
        "D_mm": 24.00, "R20_ohm_km": 0.0962, "alpha": 0.00403, "beta": 1.0120,
        "F_mm2": 338.9, "p1_daN_m": 1.132, "alpha_lin": 19.5e-6, "E_MPa": 8250.0,
        "sigma_max_btlt": 6.0, "sigma_tb_btlt": 4.0, "sigma_max_steel": 12.00, "sigma_tb_steel": 6.60,
    },
    "ACSR-400/51": {
        "D_mm": 27.50, "R20_ohm_km": 0.0728, "alpha": 0.00403, "beta": 1.0150,
        "F_mm2": 451.0, "p1_daN_m": 1.504, "alpha_lin": 19.5e-6, "E_MPa": 8250.0,
        "sigma_max_btlt": 6.0, "sigma_tb_btlt": 4.0, "sigma_max_steel": 11.80, "sigma_tb_steel": 6.50,
    },
    "OPGW-57": {
        "D_mm": 11.00, "R20_ohm_km": 0.550, "alpha": 0.00403, "beta": 1.0050,
        "F_mm2": 57.0, "p1_daN_m": 0.385, "alpha_lin": 13.4e-6, "E_MPa": 16200.0,
        "sigma_max_btlt": 47.72, "sigma_tb_btlt": 29.82, "sigma_max_steel": 47.72, "sigma_tb_steel": 29.82,
    },
}

# IEEE 80 conductor material constants for grounding conductor sizing (Eq. 37)
EARTHING_MATERIALS: Dict[str, Dict[str, float]] = {
    "Cu_soft": {"label": "Đồng mềm (Annealed Copper 100% IACS)", "Tm": 1083.0, "alpha_r": 0.00393, "rho_r": 1.72, "TCAP": 3.42, "Tr": 20.0},
    "Cu_hard": {"label": "Đồng cứng (Hard-drawn Copper 97% IACS)", "Tm": 1084.0, "alpha_r": 0.00381, "rho_r": 1.78, "TCAP": 3.42, "Tr": 20.0},
    "CCS_40":  {"label": "Thép mạ đồng 40% (Copper-clad Steel)", "Tm": 1084.0, "alpha_r": 0.00378, "rho_r": 4.40, "TCAP": 3.85, "Tr": 20.0},
    "Steel_galv": {"label": "Thép mạ kẽm (Zinc-coated Steel)", "Tm": 419.0, "alpha_r": 0.00320, "rho_r": 20.10, "TCAP": 3.93, "Tr": 20.0},
}

# IEC 60949 conductor & screen constants
IEC60949_MATERIALS: Dict[str, Dict[str, float]] = {
    "Cu": {"label": "Lõi đồng (Copper)", "K": 226.0, "beta": 234.5, "theta_i": 90.0, "theta_f": 250.0, "eps": 1.0},
    "Al": {"label": "Lõi nhôm (Aluminium)", "K": 148.0, "beta": 228.0, "theta_i": 90.0, "theta_f": 250.0, "eps": 1.0},
    "Cu_screen": {"label": "Màn chắn sợi đồng (Copper Wire Screen)", "K": 226.0, "beta": 234.5, "theta_i": 80.0, "theta_f": 250.0, "eps": 1.0},
    "Pb_sheath": {"label": "Vỏ chì cáp biển (Lead Sheath)", "K": 41.0, "beta": 230.0, "theta_i": 75.0, "theta_f": 200.0, "eps": 1.0},
}

AVAILABLE_MODULES: List[Dict[str, Any]] = [
    {"id": "PL01_CABLE_SELECTION", "code": "PL-01", "title": "Lựa chọn Cáp ngầm (Bờ / Gần bờ / Biển & J-Tube)", "orientation": "portrait", "source_wb": "WB01 / WB02"},
    {"id": "PL02_CABLE_SHORT_CIRCUIT", "code": "PL-02", "title": "Tính toán Dòng ngắn mạch Lõi cáp & Màn chắn (IEC 60949)", "orientation": "portrait", "source_wb": "WB03"},
    {"id": "PL03_VOLTAGE_DROP_LOSS", "code": "PL-03", "title": "Bảng tính Tổn thất Điện áp & Khả năng mang tải Lưới gom / ĐZ", "orientation": "landscape", "source_wb": "WB06"},
    {"id": "PL04_WTG_EARTHING", "code": "PL-04", "title": "Tính toán Nối đất Tuabin Gió (Onshore / Nearshore / Offshore)", "orientation": "portrait", "source_wb": "WB08"},
    {"id": "PL05_OHL_AMPACITY", "code": "PL-05", "title": "Tính toán Khả năng tải Dây dẫn trần theo Phát nóng (QCVN 26:2025/BCT)", "orientation": "portrait", "source_wb": "WB09"},
    {"id": "PL06_GSW_SHORT_CIRCUIT", "code": "PL-06", "title": "Tính toán Khả năng chịu Dòng ngắn mạch Dây chống sét (OPGW / TK)", "orientation": "portrait", "source_wb": "WB09"},
    {"id": "PL07_SAG_TENSION", "code": "PL-07", "title": "Bảng tính Ứng suất & Độ võng Dây dẫn / Dây chống sét (10 Chế độ)", "orientation": "landscape", "source_wb": "WB09"},
    {"id": "PL08_INSULATOR_HARDWARE", "code": "PL-08", "title": "Tính chọn Cách điện & Phụ kiện Đường dây (Cột BTLT & Cột Thép)", "orientation": "landscape", "source_wb": "WB09"},
    {"id": "PL09_OHL_TOWER_EARTHING", "code": "PL-09", "title": "Tính toán Nối đất Cột Đường dây trên không", "orientation": "portrait", "source_wb": "WB08 / WB09"},
]


def autofill_request(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Auto-fills missing optional fields with engineering-grade defaults while preserving
    every user-supplied value and recording what was auto-filled in `_autofill_notes`.
    """
    data = dict(payload or {})
    notes: List[str] = []

    meta = dict(data.get("meta") or {})
    meta.setdefault("project_name", "DỰ ÁN NHÀ MÁY ĐIỆN GIÓ MẪU")
    meta.setdefault("owner_name", "CHỦ ĐẦU TƯ DỰ ÁN")
    meta.setdefault("stage", "BCNCKT")  # TKCS / BCNCKT / TKKT / BVTC
    meta.setdefault("environment", "ONSHORE")  # ONSHORE / NEARSHORE / OFFSHORE
    meta.setdefault("voltage_kv", 35.0)
    meta.setdefault("doc_code", "PLTT-ĐIỆN-01")
    meta.setdefault("date_str", "12/2026")
    meta.setdefault("include_cover", True)
    meta.setdefault("include_toc", True)
    data["meta"] = meta

    if not data.get("selected_modules"):
        env = meta["environment"].upper()
        if env == "OFFSHORE":
            data["selected_modules"] = [
                "PL01_CABLE_SELECTION", "PL02_CABLE_SHORT_CIRCUIT",
                "PL03_VOLTAGE_DROP_LOSS", "PL04_WTG_EARTHING",
            ]
        else:
            data["selected_modules"] = [m["id"] for m in AVAILABLE_MODULES]
        notes.append("Tự động chọn bộ phụ lục tiêu chuẩn theo môi trường dự án (" + env + ").")

    # Auto-fill PL-01 Cable Selection cases if empty
    if "PL01_CABLE_SELECTION" in data["selected_modules"] and not data.get("cable_cases"):
        u = float(meta["voltage_kv"])
        env = meta["environment"].upper()
        if env in ("NEARSHORE", "OFFSHORE"):
            data["cable_cases"] = [
                {
                    "title": f"LỰA CHỌN CÁP NGẦM BIỂN {int(u)}kV (NHÁNH 2 TUABIN 8MW — CHÔN ĐÁY BIỂN)",
                    "environment": env, "u_kv": u, "i_sc_ka": 12.5, "t_sc_s": 0.5, "cos_phi": 0.95,
                    "n_turbines": 2, "p_turbine_mw": 8.0, "conductor_mat": "Cu",
                    "cable_desc": f"Cáp ngầm biển 3 lõi đồng XLPE, vỏ chì, giáp sợi thép mạ kẽm (HYJQF41-F {int(u)}kV)",
                    "s_selected_mm2": 150, "i_rated_a": 415.0,
                    "f1": 0.96, "f1_desc": "Hệ số hiệu chỉnh theo nhiệt độ đáy biển 25°C",
                    "f2": 1.00, "f2_desc": "1 mạch cáp độc lập",
                    "f3": 0.95, "f3_desc": "Hệ số hiệu chỉnh theo độ sâu chôn đáy biển 1.5 m & nhiệt trở suất 1.0 K.m/W",
                    "j_tube_check": True, "j_tube_derating": 0.88,
                },
                {
                    "title": f"LỰA CHỌN CÁP NGẦM BIỂN {int(u)}kV (TRỤC CHÍNH 4 TUABIN 8MW — ĐẾN TRẠM BIẾN ÁP)",
                    "environment": env, "u_kv": u, "i_sc_ka": 12.5, "t_sc_s": 0.5, "cos_phi": 0.95,
                    "n_turbines": 4, "p_turbine_mw": 8.0, "conductor_mat": "Cu",
                    "cable_desc": f"Cáp ngầm biển 3 lõi đồng XLPE, vỏ chì, giáp sợi thép mạ kẽm (HYJQF41-F {int(u)}kV)",
                    "s_selected_mm2": 500, "i_rated_a": 710.0,
                    "f1": 0.96, "f1_desc": "Hệ số hiệu chỉnh theo nhiệt độ đáy biển 25°C",
                    "f2": 0.85, "f2_desc": "2 mạch cáp đi song song hành lang",
                    "f3": 0.95, "f3_desc": "Hệ số hiệu chỉnh theo độ sâu chôn đáy biển 1.5 m",
                    "j_tube_check": True, "j_tube_derating": 0.88,
                },
            ]
        else:
            data["cable_cases"] = [
                {
                    "title": f"LỰA CHỌN CÁP NGẦM {int(u)}kV TRÊN BỜ (LOẠI KẾT NỐI 1 TUABIN 6MW)",
                    "environment": "ONSHORE", "u_kv": u, "i_sc_ka": 8.43, "t_sc_s": 0.5, "cos_phi": 0.95,
                    "n_turbines": 1, "p_turbine_mw": 6.0, "conductor_mat": "Cu",
                    "cable_desc": "Cáp điện loại 3 lõi đồng, cách điện XLPE, có vỏ đai thép bảo vệ",
                    "s_selected_mm2": 70, "i_rated_a": 194.0,
                    "f1": 1.0, "f1_desc": "Hệ số hiệu chỉnh theo nhiệt độ môi trường 30°C",
                    "f2": 1.0, "f2_desc": "1 mạch cáp",
                    "f3": 0.99, "f3_desc": "Hệ số hiệu chỉnh theo độ sâu chôn cáp 1.0 m",
                },
                {
                    "title": f"LỰA CHỌN CÁP NGẦM {int(u)}kV TRÊN BỜ (LOẠI KẾT NỐI 2 TUABIN 6MW)",
                    "environment": "ONSHORE", "u_kv": u, "i_sc_ka": 8.43, "t_sc_s": 0.5, "cos_phi": 0.95,
                    "n_turbines": 2, "p_turbine_mw": 6.0, "conductor_mat": "Cu",
                    "cable_desc": "Cáp điện loại 3 lõi đồng, cách điện XLPE, có vỏ đai thép bảo vệ",
                    "s_selected_mm2": 300, "i_rated_a": 435.0,
                    "f1": 1.0, "f1_desc": "Hệ số hiệu chỉnh theo nhiệt độ môi trường 30°C",
                    "f2": 0.8, "f2_desc": "3 mạch cáp",
                    "f3": 0.99, "f3_desc": "Hệ số hiệu chỉnh theo độ sâu chôn cáp 1.0 m",
                },
                {
                    "title": f"LỰA CHỌN CÁP NGẦM {int(u)}kV TRÊN BỜ (LOẠI KẾT NỐI 3 TUABIN 6MW)",
                    "environment": "ONSHORE", "u_kv": u, "i_sc_ka": 8.43, "t_sc_s": 0.5, "cos_phi": 0.95,
                    "n_turbines": 3, "p_turbine_mw": 6.0, "conductor_mat": "Cu",
                    "cable_desc": "Cáp điện loại 3 lõi đồng, cách điện XLPE, có vỏ đai thép bảo vệ",
                    "s_selected_mm2": 300, "i_rated_a": 435.0,
                    "f1": 1.0, "f1_desc": "Hệ số hiệu chỉnh theo nhiệt độ môi trường 30°C",
                    "f2": 0.8, "f2_desc": "3 mạch cáp",
                    "f3": 0.99, "f3_desc": "Hệ số hiệu chỉnh theo độ sâu chôn cáp 1.0 m",
                },
            ]
        notes.append("Tự động điền các kịch bản lựa chọn cáp mẫu (PL-01).")

    # Auto-fill PL-02 Cable Short-Circuit cases from PL-01 unique cross-sections if empty
    if "PL02_CABLE_SHORT_CIRCUIT" in data["selected_modules"] and not data.get("short_circuit_cases"):
        seen = set()
        sc_cases = []
        for c in data.get("cable_cases", []):
            key = (c.get("s_selected_mm2"), c.get("conductor_mat", "Cu"))
            if key not in seen:
                seen.add(key)
                sc_cases.append({
                    "label": f"Cáp {int(c.get('u_kv', meta['voltage_kv']))}kV - {c.get('s_selected_mm2')} mm² ({c.get('conductor_mat', 'Cu')})",
                    "s_mm2": float(c.get("s_selected_mm2", 70)),
                    "material": c.get("conductor_mat", "Cu"),
                    "i_sc_req_ka": float(c.get("i_sc_ka", 8.43)),
                    "t_check_s": 1.0,
                    "screen_s_mm2": 35.0 if float(c.get("s_selected_mm2", 70)) <= 150 else 50.0,
                    "screen_mat": "Cu_screen",
                })
        data["short_circuit_cases"] = sc_cases
        notes.append("Tự động đồng bộ các tiết diện cáp từ PL-01 sang kiểm tra ngắn mạch IEC 60949 (PL-02).")

    # Auto-fill PL-03 Feeder voltage drop & losses if empty
    if "PL03_VOLTAGE_DROP_LOSS" in data["selected_modules"] and not data.get("feeders"):
        data["feeders"] = [
            {
                "name": "Line 1 - 3 turbines: WTG1.5-WTG1.6-WTG1.7",
                "u_kv": float(meta["voltage_kv"]), "cos_phi": 0.95,
                "segments": [
                    {"from": "G21", "to": "Trạm", "L_route_m": 324, "L_cable_m": 356.4, "I_calc_a": 312.6, "I_cat_a": 441.0, "desc": "35kV-3x300", "n_parallel": 1, "area_mm2": 300, "R_ohm_km": 0.118, "X_ohm_km": 0.346, "cum_du_pct": 3.8},
                    {"from": "G3", "to": "G21", "L_route_m": 5197, "L_cable_m": 5716.7, "I_calc_a": 312.6, "I_cat_a": 661.0, "desc": "ACSR240/32", "n_parallel": 1, "area_mm2": 244.29, "R_ohm_km": 0.244, "X_ohm_km": 0.365, "cum_du_pct": 3.7},
                    {"from": "G2A", "to": "G3", "L_route_m": 182, "L_cable_m": 200.2, "I_calc_a": 208.4, "I_cat_a": 415.0, "desc": "ACSR120/19", "n_parallel": 1, "area_mm2": 117.621, "R_ohm_km": 0.244, "X_ohm_km": 0.365, "cum_du_pct": 0.3},
                    {"from": "G1", "to": "G2A", "L_route_m": 1135, "L_cable_m": 1248.5, "I_calc_a": 104.2, "I_cat_a": 415.0, "desc": "ACSR120/19", "n_parallel": 1, "area_mm2": 117.621, "R_ohm_km": 0.244, "X_ohm_km": 0.365, "cum_du_pct": 0.3},
                    {"from": "WTG1.7", "to": "G1", "L_route_m": 96, "L_cable_m": 105.6, "I_calc_a": 104.2, "I_cat_a": 193.0, "desc": "35kV-3x70", "n_parallel": 1, "area_mm2": 70, "R_ohm_km": 0.268, "X_ohm_km": 0.129, "cum_du_pct": 0.2},
                    {"from": "WTG1.6", "to": "G2A", "L_route_m": 90, "L_cable_m": 99.0, "I_calc_a": 104.2, "I_cat_a": 193.0, "desc": "35kV-3x70", "n_parallel": 1, "area_mm2": 70, "R_ohm_km": 0.268, "X_ohm_km": 0.129, "cum_du_pct": 0.2},
                    {"from": "WTG1.5", "to": "G3", "L_route_m": 96, "L_cable_m": 105.6, "I_calc_a": 104.2, "I_cat_a": 193.0, "desc": "35kV-3x70", "n_parallel": 1, "area_mm2": 70, "R_ohm_km": 0.268, "X_ohm_km": 0.129, "cum_du_pct": 0.0},
                ],
            }
        ]
        notes.append("Tự động điền bảng tuyến lưới gom mẫu (PL-03).")

    # Auto-fill PL-04 WTG Earthing if empty (supports multiple WTG types: ONSHORE / NEARSHORE / OFFSHORE)
    if "PL04_WTG_EARTHING" in data["selected_modules"] and not data.get("wtg_earthing_units"):
        env = meta["environment"].upper()
        if env == "ONSHORE":
            data["wtg_earthing_units"] = [
                {"wtg_id": "WTG 1.1", "site_type": "ONSHORE", "I_sc_ka": 8.47, "tc_s": 1.0, "material": "Cu_soft", "s_selected_mm2": 70, "rho_1": 216.0, "rho_2": 673.0, "H_m": 3.20, "D_outer_m": 26.0, "d_outer_m": 4.0, "n_rods_ring": 16, "L_rod_ring_m": 2.4, "D_inner_m": 22.0, "d_inner_m": 3.6, "n_radials": 6, "L_radial_m": 10.0, "A_grid_m2": 400.0, "L_grid_m": 200.0, "n_rods_grid": 7, "L_rod_grid_m": 2.4, "n_wells": 2, "L_well_m": 40.0, "d_well_m": 0.011, "R_limit_ohm": 4.0},
                {"wtg_id": "WTG 1.2", "site_type": "ONSHORE", "I_sc_ka": 8.47, "tc_s": 1.0, "material": "Cu_soft", "s_selected_mm2": 70, "rho_1": 150.0, "rho_2": 687.0, "H_m": 5.53, "D_outer_m": 26.0, "d_outer_m": 4.0, "n_rods_ring": 16, "L_rod_ring_m": 2.4, "D_inner_m": 22.0, "d_inner_m": 3.6, "n_radials": 6, "L_radial_m": 10.0, "A_grid_m2": 400.0, "L_grid_m": 200.0, "n_rods_grid": 7, "L_rod_grid_m": 2.4, "n_wells": 2, "L_well_m": 40.0, "d_well_m": 0.011, "R_limit_ohm": 4.0},
            ]
        else:
            data["wtg_earthing_units"] = [
                {"wtg_id": "WTG-NS-01", "site_type": "NEARSHORE", "foundation_type": "Monopile", "I_sc_ka": 12.5, "tc_s": 1.0, "material": "Cu_soft", "s_selected_mm2": 95, "rho_seawater": 0.25, "rho_seabed": 2.5, "water_depth_m": 8.0, "pile_diameter_m": 6.5, "pile_embed_m": 25.0, "n_piles": 1, "ring_diameter_m": 18.0, "n_anodes": 24, "R_limit_ohm": 1.0},
                {"wtg_id": "WTG-OS-01", "site_type": "OFFSHORE", "foundation_type": "Jacket 4-leg", "I_sc_ka": 16.0, "tc_s": 1.0, "material": "Cu_soft", "s_selected_mm2": 120, "rho_seawater": 0.25, "rho_seabed": 1.8, "water_depth_m": 28.0, "pile_diameter_m": 2.4, "pile_embed_m": 35.0, "n_piles": 4, "ring_diameter_m": 24.0, "n_anodes": 48, "R_limit_ohm": 1.0},
            ]
        notes.append("Tự động điền dữ liệu tiếp địa tuabin mẫu (PL-04).")

    # Auto-fill PL-05 OHL Ampacity
    if "PL05_OHL_AMPACITY" in data["selected_modules"] and not data.get("ohl_ampacity_cases"):
        data["ohl_ampacity_cases"] = [
            {"conductor": "ACSR-120/19", "u_kv": float(meta["voltage_kv"]), "n_bundle": 1, "k_pp": 1.0, "v_wind": 0.5, "Si": 900.0, "gamma": 0.5, "Ke": 0.6, "T1": 40.0, "T2": 90.0},
            {"conductor": "ACSR-240/32", "u_kv": float(meta["voltage_kv"]), "n_bundle": 1, "k_pp": 1.0, "v_wind": 0.5, "Si": 900.0, "gamma": 0.5, "Ke": 0.6, "T1": 40.0, "T2": 90.0},
        ]

    # Auto-fill PL-06 GSW Short-Circuit
    if "PL06_GSW_SHORT_CIRCUIT" in data["selected_modules"] and not data.get("gsw_cases"):
        data["gsw_cases"] = [
            {"wire_type": "OPGW-57", "material_desc": "Dây thép phủ nhôm / quang OPGW", "S_mm2": 57.0, "K_factor": 91.0, "t_s": 0.35, "I_sc_req_ka": 8.43},
        ]

    # Auto-fill PL-07 Sag-Tension
    if "PL07_SAG_TENSION" in data["selected_modules"] and not data.get("sag_tension_cases"):
        data["sag_tension_cases"] = [
            {"title_code": "3.1", "conductor": "ACSR-120/19", "pole_type": "BTLT", "H_qd_m": 16.0, "Q0_daN_m2": 65.0, "terrain": "B", "Tmax": 55.0, "Tmin": 6.4, "Ttb": 22.1, "spans_m": list(range(5, 206, 10))},
            {"title_code": "3.2", "conductor": "ACSR-240/32", "pole_type": "BTLT", "H_qd_m": 16.0, "Q0_daN_m2": 65.0, "terrain": "B", "Tmax": 55.0, "Tmin": 6.4, "Ttb": 22.1, "spans_m": list(range(5, 206, 10))},
            {"title_code": "3.3", "conductor": "OPGW-57", "pole_type": "STEEL", "H_qd_m": 25.0, "Q0_daN_m2": 65.0, "terrain": "B", "Tmax": 55.0, "Tmin": 6.4, "Ttb": 22.1, "spans_m": list(range(50, 151, 5))},
        ]

    # Auto-fill PL-08 Insulator & Hardware
    if "PL08_INSULATOR_HARDWARE" in data["selected_modules"] and not data.get("insulator_hardware"):
        data["insulator_hardware"] = {
            "u_kv": float(meta["voltage_kv"]),
            "creepage_mm_kv": 20.0,
            "suspension_insulator": {"code": "U70BS", "H_mm": 127, "d_mm": 255, "D_creep_mm": 295, "load_daN": 7000, "Uu_kV": 40, "weight_kg": 4},
            "tension_insulator": {"code": "U160BS", "H_mm": 160, "d_mm": 280, "D_creep_mm": 315, "load_daN": 16000, "Uu_kV": 45, "weight_kg": 6},
            "hardware_cases": [
                {"conductor": "ACSR-120/19", "pole_type": "BTLT", "span_wind_m": 80, "span_weight_m": 100, "Q0": 66.41, "k_break_susp": 0.50},
                {"conductor": "ACSR-240/32", "pole_type": "BTLT", "span_wind_m": 80, "span_weight_m": 100, "Q0": 66.41, "k_break_susp": 0.40},
                {"conductor": "ACSR-120/19", "pole_type": "STEEL", "span_wind_m": 80, "span_weight_m": 100, "Q0": 66.41, "k_break_susp": 0.50},
                {"conductor": "ACSR-240/32", "pole_type": "STEEL", "span_wind_m": 80, "span_weight_m": 100, "Q0": 66.41, "k_break_susp": 0.40},
            ],
        }

    # Auto-fill PL-09 OHL Tower Earthing
    if "PL09_OHL_TOWER_EARTHING" in data["selected_modules"] and not data.get("ohl_earthing_cases"):
        data["ohl_earthing_cases"] = [
            {"code": "TĐ4x30HC-4", "rho_ohm_m": 500.0, "b_strip_m": 0.04, "t0_m": 1.0, "L_strip_m": 30.0, "d_rod_m": 0.060, "b_rod_m": 0.063, "L_rod_m": 2.5, "k_m": 2.0, "n_c": 1, "mu_t": 0.97, "mu_c": 0.97, "n_rays": 4, "mu_sys": 0.60, "chem_factor": 0.575, "R_limit_ohm": 10.0},
        ]

    data["_autofill_notes"] = notes
    return data
