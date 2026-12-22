"""
Equipment Catalog Database v3.0:
Merges verified engineering baseline catalog with dynamically ingested catalog entries
from reference_library/02_catalogs/ (via library_ingestor.py).
"""
from __future__ import annotations

import json
import math
import re
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from app.core.library_ingestor import MASTER_CATALOG_PATH, load_extracted_cables

CUSTOM_CABLES_PATH = Path(__file__).resolve().parent.parent / "data" / "custom_cables.json"
DERATING_FACTORS_PATH = Path(__file__).resolve().parent.parent / "data" / "cable_correction_factors_lsvina.json"


def get_derating_factors() -> Dict[str, Any]:
    """Returns IEC 60287 / LS VINA cable derating & mechanical correction factors."""
    if DERATING_FACTORS_PATH.exists():
        try:
            return json.loads(DERATING_FACTORS_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"source": "IEC 60287 Reference", "reference_laying_conditions": {}}

CABLE_CATALOG: Dict[str, Dict[str, Any]] = {
    "ZTT_500kV_1x1600_Cu": {
        "id": "ZTT_500kV_1x1600_Cu", "name": "ZTT 500kV 1x1600mm² Cu XLPE (Siêu cao áp 500 kV)",
        "manufacturer": "ZTT", "Un_kV": 500.0, "cores": 1, "conductor_material": "Cu",
        "section_mm2": 1600.0, "r_c_mm": 25.0, "r_i_mm": 52.125, "d_outer_mm": 146.0,
        "R20_ohm_km": 0.0113, "R90_ohm_km": 0.0151, "X_ohm_km": 0.142, "C_uF_km": 0.1893,
        "eps_r": 2.5, "tan_d": 0.0005, "sheath_material": "Al", "sheath_section_mm2": 320.0,
        "sheath_r_mean_mm": 54.48, "sheath_thickness_mm": 2.6, "I_amp_A": 1420.0, "is_submarine": False,
    },
    "LSVINA_220kV_1x1200_Cu": {
        "id": "LSVINA_220kV_1x1200_Cu", "name": "LS VINA 220kV 1x1200mm² Cu XLPE",
        "manufacturer": "LS VINA", "Un_kV": 220.0, "cores": 1, "conductor_material": "Cu",
        "section_mm2": 1200.0, "r_c_mm": 21.5, "r_i_mm": 47.5, "d_outer_mm": 116.0,
        "R20_ohm_km": 0.0151, "R90_ohm_km": 0.0199, "X_ohm_km": 0.138, "C_uF_km": 0.2000,
        "eps_r": 2.5, "tan_d": 0.001, "sheath_material": "Al", "sheath_section_mm2": 260.0,
        "sheath_r_mean_mm": 51.0, "sheath_thickness_mm": 2.2, "I_amp_A": 1250.0, "is_submarine": False,
    },
    "LSVINA_220kV_1x800_Cu": {
        "id": "LSVINA_220kV_1x800_Cu", "name": "LS VINA 220kV 1x800mm² Cu XLPE",
        "manufacturer": "LS VINA", "Un_kV": 220.0, "cores": 1, "conductor_material": "Cu",
        "section_mm2": 800.0, "r_c_mm": 17.5, "r_i_mm": 42.5, "d_outer_mm": 106.0,
        "R20_ohm_km": 0.0221, "R90_ohm_km": 0.0286, "X_ohm_km": 0.145, "C_uF_km": 0.1800,
        "eps_r": 2.5, "tan_d": 0.001, "sheath_material": "Pb", "sheath_section_mm2": 220.0,
        "sheath_r_mean_mm": 45.5, "sheath_thickness_mm": 2.8, "I_amp_A": 1020.0, "is_submarine": False,
    },
    "ZTT_110kV_1x630_Cu": {
        "id": "ZTT_110kV_1x630_Cu", "name": "ZTT 110kV 1x630mm² Cu XLPE",
        "manufacturer": "ZTT", "Un_kV": 110.0, "cores": 1, "conductor_material": "Cu",
        "section_mm2": 630.0, "r_c_mm": 15.2, "r_i_mm": 32.2, "d_outer_mm": 86.0,
        "R20_ohm_km": 0.0283, "R90_ohm_km": 0.0365, "X_ohm_km": 0.132, "C_uF_km": 0.195,
        "eps_r": 2.5, "tan_d": 0.001, "sheath_material": "Al", "sheath_section_mm2": 180.0,
        "sheath_r_mean_mm": 35.5, "sheath_thickness_mm": 2.0, "I_amp_A": 860.0, "is_submarine": False,
    },
    "ZTT_35kV_3x300_Cu_Submarine_Pb": {
        "id": "ZTT_35kV_3x300_Cu_Submarine_Pb", "name": "ZTT 35kV 3x300mm² Cu XLPE Submarine (Vỏ Chì Pb + Giáp Thép)",
        "manufacturer": "ZTT", "Un_kV": 35.0, "cores": 3, "conductor_material": "Cu",
        "section_mm2": 300.0, "r_c_mm": 10.3, "r_i_mm": 20.8, "d_outer_mm": 118.0,
        "R20_ohm_km": 0.0601, "R90_ohm_km": 0.0778, "X_ohm_km": 0.112, "C_uF_km": 0.260,
        "eps_r": 2.5, "tan_d": 0.001, "sheath_material": "Pb", "sheath_section_mm2": 384.0,
        "sheath_r_mean_mm": 22.8, "sheath_thickness_mm": 2.1, "armour_material": "Steel",
        "armour_section_mm2": 1050.0, "I_amp_A": 545.0, "is_submarine": True,
    },
    "ZTT_35kV_3x400_Cu_Submarine_Pb": {
        "id": "ZTT_35kV_3x400_Cu_Submarine_Pb", "name": "ZTT 35kV 3x400mm² Cu XLPE Submarine (Vỏ Chì Pb + Giáp Thép)",
        "manufacturer": "ZTT", "Un_kV": 35.0, "cores": 3, "conductor_material": "Cu",
        "section_mm2": 400.0, "r_c_mm": 11.8, "r_i_mm": 22.3, "d_outer_mm": 126.0,
        "R20_ohm_km": 0.0470, "R90_ohm_km": 0.0609, "X_ohm_km": 0.108, "C_uF_km": 0.295,
        "eps_r": 2.5, "tan_d": 0.001, "sheath_material": "Pb", "sheath_section_mm2": 410.0,
        "sheath_r_mean_mm": 24.4, "sheath_thickness_mm": 2.2, "armour_material": "Steel",
        "armour_section_mm2": 1180.0, "I_amp_A": 620.0, "is_submarine": True,
    },
    "HENGTONG_66kV_3x500_Cu_Submarine": {
        "id": "HENGTONG_66kV_3x500_Cu_Submarine", "name": "Hengtong 66kV 3x500mm² Cu XLPE Submarine (Offshore Wind)",
        "manufacturer": "Hengtong", "Un_kV": 66.0, "cores": 3, "conductor_material": "Cu",
        "section_mm2": 500.0, "r_c_mm": 13.4, "r_i_mm": 27.4, "d_outer_mm": 148.0,
        "R20_ohm_km": 0.0366, "R90_ohm_km": 0.0474, "X_ohm_km": 0.116, "C_uF_km": 0.245,
        "eps_r": 2.5, "tan_d": 0.001, "sheath_material": "Pb", "sheath_section_mm2": 460.0,
        "sheath_r_mean_mm": 29.6, "sheath_thickness_mm": 2.3, "armour_material": "Steel",
        "armour_section_mm2": 1350.0, "I_amp_A": 715.0, "is_submarine": True,
    },
    "CADISUN_35kV_3x630_Al": {
        "id": "CADISUN_35kV_3x630_Al", "name": "CADI-SUN 35kV 3x630mm² Al XLPE (Mạng thu gom 35 kV)",
        "manufacturer": "CADI-SUN", "Un_kV": 35.0, "cores": 3, "conductor_material": "Al",
        "section_mm2": 630.0, "r_c_mm": 15.0, "r_i_mm": 25.5, "d_outer_mm": 120.0,
        "R20_ohm_km": 0.0469, "R90_ohm_km": 0.0601, "X_ohm_km": 0.103, "C_uF_km": 0.320,
        "eps_r": 2.5, "tan_d": 0.001, "sheath_material": "Cu", "sheath_section_mm2": 50.0,
        "sheath_r_mean_mm": 26.8, "sheath_thickness_mm": 0.8, "I_amp_A": 595.0, "is_submarine": False,
    },
    "CADISUN_35kV_3x400_Al": {
        "id": "CADISUN_35kV_3x400_Al", "name": "CADI-SUN 35kV 3x400mm² Al XLPE (Mạng thu gom 35 kV)",
        "manufacturer": "CADI-SUN", "Un_kV": 35.0, "cores": 3, "conductor_material": "Al",
        "section_mm2": 400.0, "r_c_mm": 11.7, "r_i_mm": 22.2, "d_outer_mm": 105.0,
        "R20_ohm_km": 0.0778, "R90_ohm_km": 0.0998, "X_ohm_km": 0.109, "C_uF_km": 0.270,
        "eps_r": 2.5, "tan_d": 0.001, "sheath_material": "Cu", "sheath_section_mm2": 35.0,
        "sheath_r_mean_mm": 23.4, "sheath_thickness_mm": 0.6, "I_amp_A": 470.0, "is_submarine": False,
    },
    "CADISUN_35kV_3x300_Al": {
        "id": "CADISUN_35kV_3x300_Al", "name": "CADI-SUN 35kV 3x300mm² Al XLPE",
        "manufacturer": "CADI-SUN", "Un_kV": 35.0, "cores": 3, "conductor_material": "Al",
        "section_mm2": 300.0, "r_c_mm": 10.2, "r_i_mm": 20.7, "d_outer_mm": 98.0,
        "R20_ohm_km": 0.1000, "R90_ohm_km": 0.1282, "X_ohm_km": 0.114, "C_uF_km": 0.245,
        "eps_r": 2.5, "tan_d": 0.001, "sheath_material": "Cu", "sheath_section_mm2": 35.0,
        "sheath_r_mean_mm": 21.8, "sheath_thickness_mm": 0.6, "I_amp_A": 415.0, "is_submarine": False,
    },
    "CADISUN_35kV_3x240_Al": {
        "id": "CADISUN_35kV_3x240_Al", "name": "CADI-SUN 35kV 3x240mm² Al XLPE",
        "manufacturer": "CADI-SUN", "Un_kV": 35.0, "cores": 3, "conductor_material": "Al",
        "section_mm2": 240.0, "r_c_mm": 9.1, "r_i_mm": 19.6, "d_outer_mm": 93.0,
        "R20_ohm_km": 0.1250, "R90_ohm_km": 0.1603, "X_ohm_km": 0.118, "C_uF_km": 0.225,
        "eps_r": 2.5, "tan_d": 0.001, "sheath_material": "Cu", "sheath_section_mm2": 35.0,
        "sheath_r_mean_mm": 20.7, "sheath_thickness_mm": 0.6, "I_amp_A": 370.0, "is_submarine": False,
    },
    "CADISUN_35kV_3x150_Al": {
        "id": "CADISUN_35kV_3x150_Al", "name": "CADI-SUN 35kV 3x150mm² Al XLPE",
        "manufacturer": "CADI-SUN", "Un_kV": 35.0, "cores": 3, "conductor_material": "Al",
        "section_mm2": 150.0, "r_c_mm": 7.2, "r_i_mm": 17.7, "d_outer_mm": 84.0,
        "R20_ohm_km": 0.2060, "R90_ohm_km": 0.2641, "X_ohm_km": 0.126, "C_uF_km": 0.190,
        "eps_r": 2.5, "tan_d": 0.001, "sheath_material": "Cu", "sheath_section_mm2": 25.0,
        "sheath_r_mean_mm": 18.7, "sheath_thickness_mm": 0.5, "I_amp_A": 285.0, "is_submarine": False,
    },
}

ACSR_CATALOG: Dict[str, Dict[str, Any]] = {
    "ACSR_50_8": {"id": "ACSR_50_8", "name": "ACSR 50/8", "S_mm2": 56.2, "S_al_mm2": 48.2, "d_mm": 9.6, "mass_kg_km": 195.0, "R20_ohm_km": 0.5950, "E_daN_mm2": 8250.0, "alpha_lin_1_C": 19.2e-6, "UTS_daN": 1711.0, "sigma_max_daN_mm2": 12.0, "sigma_tb_daN_mm2": 7.5, "C_uF_km": 0.0085, "X_ohm_km": 0.405},
    "ACSR_70_11": {"id": "ACSR_70_11", "name": "ACSR 70/11", "S_mm2": 79.3, "S_al_mm2": 68.0, "d_mm": 11.4, "mass_kg_km": 275.0, "R20_ohm_km": 0.4220, "E_daN_mm2": 8250.0, "alpha_lin_1_C": 19.2e-6, "UTS_daN": 2410.0, "sigma_max_daN_mm2": 12.0, "sigma_tb_daN_mm2": 7.5, "C_uF_km": 0.0088, "X_ohm_km": 0.395},
    "ACSR_95_16": {"id": "ACSR_95_16", "name": "ACSR 95/16", "S_mm2": 109.9, "S_al_mm2": 94.4, "d_mm": 13.5, "mass_kg_km": 385.0, "R20_ohm_km": 0.3060, "E_daN_mm2": 8250.0, "alpha_lin_1_C": 19.2e-6, "UTS_daN": 3337.0, "sigma_max_daN_mm2": 12.0, "sigma_tb_daN_mm2": 7.5, "C_uF_km": 0.0091, "X_ohm_km": 0.385},
    "ACSR_120_19": {"id": "ACSR_120_19", "name": "ACSR 120/19 (ĐZ trên không 35 kV)", "S_mm2": 135.9, "S_al_mm2": 117.0, "d_mm": 15.2, "mass_kg_km": 471.0, "R20_ohm_km": 0.2440, "E_daN_mm2": 8250.0, "alpha_lin_1_C": 19.2e-6, "UTS_daN": 4160.0, "sigma_max_daN_mm2": 6.0, "sigma_tb_daN_mm2": 4.5, "C_uF_km": 0.0095, "X_ohm_km": 0.376},
    "ACSR_185_29": {"id": "ACSR_185_29", "name": "ACSR 185/29", "S_mm2": 212.9, "S_al_mm2": 183.8, "d_mm": 18.8, "mass_kg_km": 736.0, "R20_ohm_km": 0.1590, "E_daN_mm2": 8250.0, "alpha_lin_1_C": 19.2e-6, "UTS_daN": 6470.0, "sigma_max_daN_mm2": 11.5, "sigma_tb_daN_mm2": 7.5, "C_uF_km": 0.0102, "X_ohm_km": 0.362},
    "ACSR_240_32": {"id": "ACSR_240_32", "name": "ACSR 240/32 (110kV - R20 chuẩn 0.1182)", "S_mm2": 275.8, "S_al_mm2": 243.1, "d_mm": 21.6, "mass_kg_km": 921.0, "R20_ohm_km": 0.1182, "E_daN_mm2": 7700.0, "alpha_lin_1_C": 19.8e-6, "UTS_daN": 7505.0, "sigma_max_daN_mm2": 10.5, "sigma_tb_daN_mm2": 7.0, "C_uF_km": 0.0106, "X_ohm_km": 0.352},
    "ACSR_300_39": {"id": "ACSR_300_39", "name": "ACSR 300/39 (220kV)", "S_mm2": 340.0, "S_al_mm2": 300.9, "d_mm": 24.0, "mass_kg_km": 1132.0, "R20_ohm_km": 0.0962, "E_daN_mm2": 7700.0, "alpha_lin_1_C": 19.8e-6, "UTS_daN": 9220.0, "sigma_max_daN_mm2": 10.5, "sigma_tb_daN_mm2": 7.0, "C_uF_km": 0.0110, "X_ohm_km": 0.344},
    "ACSR_400_51": {"id": "ACSR_400_51", "name": "ACSR 400/51 (ĐZ trên không 500 kV)", "S_mm2": 451.0, "S_al_mm2": 399.8, "d_mm": 27.5, "mass_kg_km": 1504.0, "R20_ohm_km": 0.0725, "E_daN_mm2": 7700.0, "alpha_lin_1_C": 19.8e-6, "UTS_daN": 12210.0, "sigma_max_daN_mm2": 10.5, "sigma_tb_daN_mm2": 7.0, "C_uF_km": 0.0116, "X_ohm_km": 0.330},
    "ACSR_500_64": {"id": "ACSR_500_64", "name": "ACSR 500/64 (500kV Siêu cao áp)", "S_mm2": 564.0, "S_al_mm2": 500.0, "d_mm": 30.6, "mass_kg_km": 1880.0, "R20_ohm_km": 0.0580, "E_daN_mm2": 7700.0, "alpha_lin_1_C": 19.8e-6, "UTS_daN": 15250.0, "sigma_max_daN_mm2": 10.5, "sigma_tb_daN_mm2": 7.0, "C_uF_km": 0.0121, "X_ohm_km": 0.320},
}

OPGW_CATALOG: Dict[str, Dict[str, Any]] = {
    "OPGW-57": {"id": "OPGW-57", "name": "OPGW-57 (57 mm² ACS/Al)", "S_mm2": 57.0, "d_mm": 10.4, "mass_kg_km": 325.0, "R20_ohm_km": 0.94, "K_thermal": 91.02, "I2t_kA2s": 26.92, "UTS_daN": 4500.0, "theta_i_C": 40.0, "theta_f_C": 200.0},
    "OPGW-70": {"id": "OPGW-70", "name": "OPGW-70 (70 mm² ACS/Al)", "S_mm2": 70.0, "d_mm": 11.4, "mass_kg_km": 395.0, "R20_ohm_km": 0.72, "K_thermal": 94.95, "I2t_kA2s": 44.18, "UTS_daN": 5600.0, "theta_i_C": 40.0, "theta_f_C": 200.0},
    "OPGW-90": {"id": "OPGW-90", "name": "OPGW-90 (90 mm² ACS/Al)", "S_mm2": 90.0, "d_mm": 12.8, "mass_kg_km": 485.0, "R20_ohm_km": 0.52, "K_thermal": 97.50, "I2t_kA2s": 77.0, "UTS_daN": 6900.0, "theta_i_C": 40.0, "theta_f_C": 200.0},
    "OPGW-120": {"id": "OPGW-120", "name": "OPGW-120 (120 mm² ACS/Al)", "S_mm2": 120.0, "d_mm": 14.5, "mass_kg_km": 615.0, "R20_ohm_km": 0.38, "K_thermal": 101.0, "I2t_kA2s": 146.9, "UTS_daN": 8900.0, "theta_i_C": 40.0, "theta_f_C": 200.0},
}

INSULATOR_CATALOG: Dict[str, Dict[str, Any]] = {
    "U70BS": {"id": "U70BS", "name": "U70BS (70 kN Glass)", "D_bs_mm": 320.0, "H_bs_mm": 146.0, "M_fail_kN": 70.0, "weight_kg": 3.8},
    "U120B": {"id": "U120B", "name": "U120B (120 kN Glass)", "D_bs_mm": 320.0, "H_bs_mm": 146.0, "M_fail_kN": 120.0, "weight_kg": 4.8},
    "U160BS": {"id": "U160BS", "name": "U160BS (160 kN Glass)", "D_bs_mm": 380.0, "H_bs_mm": 170.0, "M_fail_kN": 160.0, "weight_kg": 6.4},
    "U210B": {"id": "U210B", "name": "U210B (210 kN Glass)", "D_bs_mm": 400.0, "H_bs_mm": 170.0, "M_fail_kN": 210.0, "weight_kg": 8.2},
    "U300B": {"id": "U300B", "name": "U300B (300 kN Glass)", "D_bs_mm": 450.0, "H_bs_mm": 195.0, "M_fail_kN": 300.0, "weight_kg": 11.5},
}

ARRESTER_CATALOG: Dict[str, Dict[str, Any]] = {
    "CSV_500kV_420kV": {"id": "CSV_500kV_420kV", "name": "CSV 500kV ZnO (Ur=420kV, MCOV=336kV, Class 5)", "Un_kV": 500.0, "Ur_kV": 420.0, "Uc_MCOV_kV": 336.0, "Upl_10kA_kV": 990.0, "Ups_2kA_kV": 830.0, "energy_kJ_kV": 13.0, "line_discharge_class": 5},
    "CSV_220kV_216kV": {"id": "CSV_220kV_216kV", "name": "CSV 220kV ZnO (Ur=216kV, MCOV=173kV, Class 4)", "Un_kV": 220.0, "Ur_kV": 216.0, "Uc_MCOV_kV": 173.0, "Upl_10kA_kV": 518.0, "Ups_2kA_kV": 430.0, "energy_kJ_kV": 10.0, "line_discharge_class": 4},
    "CSV_110kV_96kV": {"id": "CSV_110kV_96kV", "name": "CSV 110kV ZnO (Ur=96kV, MCOV=77kV, Class 3)", "Un_kV": 110.0, "Ur_kV": 96.0, "Uc_MCOV_kV": 77.0, "Upl_10kA_kV": 240.0, "Ups_2kA_kV": 200.0, "energy_kJ_kV": 7.0, "line_discharge_class": 3},
    "CSV_35kV_42kV": {"id": "CSV_35kV_42kV", "name": "CSV 35kV Trung tính cách ly (Ur=42kV, MCOV=34kV)", "Un_kV": 35.0, "Ur_kV": 42.0, "Uc_MCOV_kV": 34.0, "Upl_10kA_kV": 110.0, "Ups_2kA_kV": 92.0, "energy_kJ_kV": 4.5, "line_discharge_class": 2},
    "SVL_500kV_10kV": {"id": "SVL_500kV_10kV", "name": "SVL Bảo vệ Vỏ cáp 500kV (Ur=10kV, MCOV=8kV, Upl=26kV)", "Un_kV": 500.0, "Ur_kV": 10.0, "Uc_MCOV_kV": 8.0, "Upl_10kA_kV": 26.0, "Ups_2kA_kV": 21.0, "U_tov_5s_kV": 10.35, "energy_kJ_kV": 4.0},
    "SVL_220kV_6kV": {"id": "SVL_220kV_6kV", "name": "SVL Bảo vệ Vỏ cáp 220kV (Ur=6kV, MCOV=4.8kV, Upl=16kV)", "Un_kV": 220.0, "Ur_kV": 6.0, "Uc_MCOV_kV": 4.8, "Upl_10kA_kV": 16.0, "Ups_2kA_kV": 13.0, "U_tov_5s_kV": 6.2, "energy_kJ_kV": 3.5},
}

TRANSFORMER_CATALOG: Dict[str, Dict[str, Any]] = {
    "MBA_500_220_900MVA": {"id": "MBA_500_220_900MVA", "name": "AT 500/220/35kV - 3x300MVA (900MVA)", "Sn_MVA": 900.0, "U1_kV": 500.0, "U2_kV": 220.0, "Uk_pct": 11.5, "Pk_kW": 1500.0, "P0_kW": 280.0, "I0_pct": 0.25},
    "MBA_220_35_125MVA": {"id": "MBA_220_35_125MVA", "name": "MBA 220/35kV - 125MVA (Trạm nâng áp 220/35 kV)", "Sn_MVA": 125.0, "U1_kV": 220.0, "U2_kV": 35.0, "Uk_pct": 12.5, "Pk_kW": 360.0, "P0_kW": 65.0, "I0_pct": 0.30},
    "MBA_110_35_63MVA": {"id": "MBA_110_35_63MVA", "name": "MBA 110/35kV - 63MVA (Trạm nâng áp 110/35 kV)", "Sn_MVA": 63.0, "U1_kV": 110.0, "U2_kV": 35.0, "Uk_pct": 10.5, "Pk_kW": 220.0, "P0_kW": 42.0, "I0_pct": 0.35},
    "MBA_WTG_35_069_6_8MVA": {"id": "MBA_WTG_35_069_6_8MVA", "name": "MBA Tuabin gió 35/0.69kV - 6.8MVA", "Sn_MVA": 6.8, "U1_kV": 35.0, "U2_kV": 0.69, "Uk_pct": 8.0, "Pk_kW": 48.0, "P0_kW": 6.2, "I0_pct": 0.50},
}


def _infer_voltage_class(un_kv: float) -> str:
    if un_kv >= 220.0:
        return "EHV"
    if un_kv >= 60.0:
        return "HV"
    if un_kv >= 6.0:
        return "MV"
    return "LV"


def _parse_cws_spec(cws_spec: Any, area_mm2: float) -> tuple[float, float]:
    """Parses CWS strings like '1.2 x 40', '42xPhi1.2 (47.5 mm2)', '100 mm2' -> (sh_sec_mm2, s_1wire_mm2)."""
    if not cws_spec:
        s_1w = round(math.pi * (1.2 ** 2) / 4.0, 3)
        return round(max(25.0, max(28, int(round(area_mm2 / 12))) * s_1w), 1), s_1w
    txt = str(cws_spec).strip()
    # Pattern 1: explicit mm2 inside parentheses or standalone e.g. '42xPhi1.2 (47.5 mm2)' or '100 mm2'
    m_mm2 = re.search(r"(\d+(?:\.\d+)?)\s*mm2", txt, flags=re.IGNORECASE)
    m_phi = re.search(r"(\d+)\s*[xX×]\s*(?:Phi|Φ|Ø)\s*(\d+(?:\.\d+)?)", txt, flags=re.IGNORECASE)
    if m_phi:
        cnt, wd = int(m_phi.group(1)), float(m_phi.group(2))
        s1 = round(math.pi * (wd ** 2) / 4.0, 3)
        sec = float(m_mm2.group(1)) if m_mm2 else round(cnt * s1, 1)
        return max(16.0, sec), s1
    # Pattern 2: '1.2 x 40' (wire_d x count) or '40 x 1.2'
    m_dxn = re.search(r"(\d+(?:\.\d+)?)\s*[xX×]\s*(\d+(?:\.\d+)?)", txt)
    if m_dxn:
        a, b = float(m_dxn.group(1)), float(m_dxn.group(2))
        wd, cnt = (a, b) if a <= 5.0 else (b, a)
        s1 = round(math.pi * (wd ** 2) / 4.0, 3)
        return round(max(16.0, cnt * s1), 1), s1
    if m_mm2:
        sec = float(m_mm2.group(1))
        return max(16.0, sec), round(math.pi * (1.2 ** 2) / 4.0, 3)
    s_1w = round(math.pi * (1.2 ** 2) / 4.0, 3)
    return round(max(25.0, max(28, int(round(area_mm2 / 12))) * s_1w), 1), s_1w


def _normalize_master_record(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalizes both v4.0 (geometry_mm, environment, sheath_code) and legacy v3.3/custom cable SKUs into a unified WB01..WB07 record (strictly SI, 0 NaN)."""
    geo_raw = dict(raw.get("geometry_mm") or raw.get("geometry") or {})
    elec = dict(raw.get("electrical") or {})
    amp = dict(raw.get("ampacity_A") or {})

    cid = str(raw.get("id") or "")
    manufacturer = str(raw.get("manufacturer") or "IEC Standard")
    series = str(raw.get("series") or raw.get("cable_type") or "XLPE")
    un_kv = float(raw.get("u_n_kV") or raw.get("Un_kV") or 35.0)
    u_m_kv = float(
        raw.get("u_m_kV")
        or raw.get("Um_kV")
        or (
            550.0 if un_kv >= 400 else
            245.0 if un_kv >= 200 else
            170.0 if un_kv >= 150 else
            145.0 if un_kv >= 125 else
            123.0 if un_kv >= 100 else
            72.5 if un_kv >= 60 else
            40.5 if un_kv >= 33 else
            36.0 if un_kv >= 28 else
            24.0 if un_kv >= 15 else 1.2
        )
    )
    v_class = str(raw.get("voltage_class") or _infer_voltage_class(un_kv)).upper()
    v_rating = str(raw.get("voltage_designation") or raw.get("voltage_rating") or f"{un_kv:g} kV")

    env_raw = str(raw.get("environment") or "").strip().lower()
    if env_raw in ("submarine", "subsea"):
        environment = "submarine"
        application = "submarine_cable"
    elif env_raw in ("onshore", "land"):
        environment = "onshore"
        application = "onshore_cable"
    else:
        is_sub_hint = str(raw.get("application") or "") == "submarine_cable" or bool(raw.get("is_submarine"))
        environment = "submarine" if is_sub_hint else "onshore"
        application = "submarine_cable" if is_sub_hint else "onshore_cable"
    is_sub = environment == "submarine"

    cores = int(raw.get("cores") or 1)
    mat = str(raw.get("conductor_material") or "Cu")
    area = float(raw.get("area_mm2") or raw.get("section_mm2") or 300.0)

    # Layer-by-layer geometry supporting BOTH v4.0 (geometry_mm.*) and v3.3 (geometry.*_mm)
    d_c = float(
        geo_raw.get("d_conductor")
        or geo_raw.get("d_conductor_mm")
        or (2.0 * float(raw["r_c_mm"]) if raw.get("r_c_mm") else round(1.13 * math.sqrt(area / 0.85), 2))
    )
    r_c = round(max(1.0, d_c / 2.0), 3)
    t_cs = float(
        geo_raw.get("t_conductor_screen")
        if geo_raw.get("t_conductor_screen") is not None
        else geo_raw.get("t_conductor_screen_mm")
        if geo_raw.get("t_conductor_screen_mm") is not None
        else (1.2 if un_kv >= 100 else 0.8 if un_kv >= 20 else 0.0)
    )
    t_ins = float(
        geo_raw.get("t_insulation")
        or geo_raw.get("t_insulation_mm")
        or (27.0 if un_kv >= 400 else 22.0 if un_kv >= 200 else 14.0 if un_kv >= 100 else 11.0 if un_kv >= 60 else 10.5 if un_kv >= 30 else 5.5 if un_kv >= 15 else 1.4)
    )
    t_is = float(
        geo_raw.get("t_insulation_screen")
        if geo_raw.get("t_insulation_screen") is not None
        else geo_raw.get("t_insulation_screen_mm")
        if geo_raw.get("t_insulation_screen_mm") is not None
        else (1.0 if un_kv >= 100 else 0.8 if un_kv >= 20 else 0.0)
    )

    if geo_raw.get("d_insulation_mm"):
        r_i = round(max(r_c + 0.5, float(geo_raw["d_insulation_mm"]) / 2.0), 3)
    elif raw.get("r_i_mm"):
        r_i = round(max(r_c + 0.5, float(raw["r_i_mm"])), 3)
    else:
        r_i = round(r_c + t_cs + t_ins, 3)

    # Sheath code & screen type normalization (v4.0 CAS/SAS/LEAD/CWS/LEAD_SWA/CWS_SWA/CTS_STA/PVC)
    raw_scode = str(raw.get("sheath_code") or "").strip().upper()
    raw_scr = str(geo_raw.get("screen_type") or raw.get("screen_type") or "").strip().lower()
    if raw_scode:
        sheath_code = raw_scode
        screen_type = {
            "CAS": "corrugated_al_sheath",
            "SAS": "smooth_al_sheath",
            "LEAD": "lead_sheath",
            "LEAD_SWA": "lead_sheath",
            "CWS": "copper_wire_screen",
            "CWS_SWA": "copper_wire_screen",
            "CTS_STA": "copper_tape_screen",
            "PVC": "none",
        }.get(raw_scode, "copper_wire_screen")
    else:
        if raw_scr in ("", "none"):
            if v_class == "LV":
                screen_type, sheath_code = "none", "PVC"
            elif is_sub or str(raw.get("sheath_material") or "").upper() == "PB":
                screen_type, sheath_code = "lead_sheath", ("LEAD_SWA" if is_sub else "LEAD")
            elif str(raw.get("sheath_material") or "").upper() == "AL":
                screen_type, sheath_code = "corrugated_al_sheath", "CAS"
            else:
                screen_type, sheath_code = "copper_wire_screen", ("CWS_SWA" if is_sub else "CWS")
        else:
            screen_type = raw_scr
            sheath_code = {
                "corrugated_al_sheath": "CAS",
                "smooth_al_sheath": "SAS",
                "lead_sheath": "LEAD_SWA" if is_sub else "LEAD",
                "copper_wire_screen": "CWS_SWA" if is_sub else "CWS",
                "copper_tape_screen": "CTS_STA",
                "none": "PVC",
            }.get(screen_type, "CWS")

    t_metal = float(
        geo_raw.get("t_metallic_sheath")
        or geo_raw.get("t_metal_sheath_mm")
        or raw.get("sheath_thickness_mm")
        or (2.0 if sheath_code in ("CAS", "LEAD", "LEAD_SWA") else 1.4 if sheath_code == "SAS" else 1.2 if sheath_code in ("CWS", "CWS_SWA") else 0.3)
    )
    t_outer = float(
        geo_raw.get("t_outer_sheath")
        or geo_raw.get("t_outer_sheath_mm")
        or (4.0 if un_kv >= 100 else 3.0 if un_kv >= 20 else 1.8)
    )

    if geo_raw.get("d_screen_out_mm"):
        r_screen_mean = round(max(r_i + 0.3, float(geo_raw["d_screen_out_mm"]) / 2.0 - t_metal / 2.0), 3)
    elif geo_raw.get("d_screen_in_mm"):
        r_screen_mean = round(max(r_i + 0.3, float(geo_raw["d_screen_in_mm"]) / 2.0 + t_metal / 2.0), 3)
    elif raw.get("sheath_r_mean_mm"):
        r_screen_mean = round(max(r_i + 0.3, float(raw["sheath_r_mean_mm"])), 3)
    else:
        r_screen_mean = round(r_i + t_is + t_metal / 2.0, 3)

    # Outer diameter (ensuring strictly > 2 * r_i for WB02 Kennelly validation)
    raw_od = geo_raw.get("outer_diameter") or geo_raw.get("od_mm") or raw.get("d_outer_mm")
    if not raw_od and (geo_raw.get("core_od") or geo_raw.get("core_od_mm")):
        raw_od = float(geo_raw.get("core_od") or geo_raw.get("core_od_mm")) * (2.16 if cores == 3 else 1.0) + (18.0 if is_sub else 6.0)
    min_od = round(2.0 * (r_screen_mean + t_metal / 2.0 + t_outer) * (2.15 if cores == 3 and is_sub else 1.0), 1)
    d_outer = round(max(float(raw_od) if raw_od else min_od, 2.0 * r_i + 4.0), 1)
    weight_kg_m = float(geo_raw.get("weight_kg_m") or raw.get("weight_kg_m") or 0.0)

    # Screen/sheath material, IEC 60949 mode (Sec 5.3 wire vs Sec 6.1 tube), and cross-section
    if sheath_code in ("LEAD", "LEAD_SWA"):
        sh_mat, sh_type = "Pb", "tube_6_1"
        sh_sec = float(raw.get("sheath_section_mm2") or round(math.pi * (2.0 * r_screen_mean) * t_metal, 1))
        s_1wire = 1.0
    elif sheath_code in ("CAS", "SAS"):
        sh_mat, sh_type = "Al", "tube_6_1"
        sh_sec = float(raw.get("sheath_section_mm2") or round(math.pi * (2.0 * r_screen_mean) * t_metal, 1))
        s_1wire = 1.0
    elif sheath_code in ("CWS", "CWS_SWA"):
        sh_mat, sh_type = "Cu", "wire_5_3"
        if geo_raw.get("cws_spec"):
            sh_sec, s_1wire = _parse_cws_spec(geo_raw["cws_spec"], area)
        else:
            w_d = float(geo_raw.get("cws_wire_d_mm") or 1.2)
            w_cnt = int(geo_raw.get("cws_wire_count") or max(28, int(round(area / 12))))
            s_1wire = round(math.pi * (w_d ** 2) / 4.0, 3)
            sh_sec = float(raw.get("sheath_section_mm2") or round(max(25.0, w_cnt * s_1wire), 1))
    elif sheath_code == "CTS_STA":
        sh_mat, sh_type = "Cu", "tube_6_1"
        sh_sec = float(raw.get("sheath_section_mm2") or round(max(25.0, math.pi * (2.0 * r_screen_mean) * 0.25), 1))
        s_1wire = 1.0
    else:
        sh_mat, sh_type = "Cu", "wire_5_3"
        sh_sec = float(raw.get("sheath_section_mm2") or round(max(16.0, area * 0.25), 1))
        s_1wire = 1.0

    # Armour (submarine SWA or onshore STA)
    has_armour = (
        bool(geo_raw.get("armour_wires"))
        or bool(geo_raw.get("armour_type"))
        or ("SWA" in sheath_code)
        or ("STA" in sheath_code)
        or is_sub
        or bool(raw.get("armour_section_mm2"))
    )
    arm_mat = "Steel"
    if has_armour:
        arm_cnt = int(geo_raw.get("armour_wire_count") or max(48, int(round(d_outer * 0.52))))
        arm_sec = float(
            raw.get("armour_section_mm2")
            or (round(max(650.0, arm_cnt * math.pi * (5.0 ** 2) / 4.0), 1) if (is_sub or "SWA" in sheath_code) else round(max(120.0, math.pi * d_outer * 0.8), 1))
        )
    else:
        arm_sec = 0.0

    # Electrical parameters (supporting v4.0 *_est & *_trefoil_* keys AND v3.3 keys)
    alpha = 0.00393 if mat.upper() == "CU" else 0.00403
    r20 = float(elec.get("r_dc_20_ohm_km") or raw.get("R20_ohm_km") or round((17.8 if mat == "Cu" else 28.9) / max(1.0, area), 5))
    r90 = float(
        elec.get("r_ac_90_ohm_km")
        or elec.get("r_ac_90_ohm_km_est")
        or raw.get("R90_ohm_km")
        or round(r20 * (1.0 + alpha * 70.0) * (1.03 if area >= 500 else 1.01), 5)
    )
    eps_r = float(geo_raw.get("eps_r") or raw.get("eps_r") or 2.5)
    tan_d = float(elec.get("tan_delta") or raw.get("tan_d") or (0.001 if un_kv >= 10 else 0.004))
    c_uF = float(
        elec.get("capacitance_uF_km")
        or elec.get("c_uF_km")
        or raw.get("C_uF_km")
        or round((0.05563 * eps_r) / max(0.35, math.log(max(1.15, r_i / max(0.5, r_c)))), 4)
    )
    x_ohm = float(
        elec.get("reactance_ohm_km")
        or elec.get("reactance_trefoil_ohm_km_est")
        or elec.get("x_ohm_km")
        or raw.get("X_ohm_km")
        or round(0.085 + 0.015 * math.log(max(2.0, d_outer / max(2.0, d_c))), 4)
    )
    l_mH = float(
        elec.get("inductance_mH_km")
        or elec.get("inductance_trefoil_mH_km_est")
        or elec.get("l_mH_km")
        or round(x_ohm / (2.0 * math.pi * 50.0) * 1000.0, 3)
    )
    ic_A_km = float(
        elec.get("charging_current_A_km")
        or elec.get("charging_current_A_km_est")
        or round(2.0 * math.pi * 50.0 * c_uF * 1e-6 * (un_kv * 1000.0 / math.sqrt(3.0)), 3)
    )
    i_sc_core = float(
        elec.get("i_sc_1s_core_kA")
        or elec.get("i_sc_core_1s_kA")
        or round((143.0 if mat == "Cu" else 94.0) * area / 1000.0, 2)
    )
    i_sc_screen = float(
        elec.get("i_sc_1s_screen_kA")
        or elec.get("i_sc_screen_1s_kA")
        or round(max(4.5, sh_sec * (32.0 if sh_mat == "Pb" else 143.0 if sh_mat == "Cu" else 94.0) * 0.72 / 1000.0), 2)
    )

    # Ampacity selection (v4.0 buried_in_duct / seabed_25C_07 + v3.3 duct / seabed_3m_25C_07)
    i_amp = float(
        amp.get("direct_buried")
        or amp.get("seabed_25C_07")
        or amp.get("seabed_3m_25C_07")
        or amp.get("seabed_30C_08")
        or amp.get("seabed_3m_30C_08")
        or amp.get("buried_in_duct")
        or amp.get("duct")
        or amp.get("air_trefoil")
        or amp.get("air_40C")
        or raw.get("I_amp_A")
        or round((27.0 if mat == "Cu" else 21.0) * (area ** 0.54), 0)
    )
    amp_norm = dict(amp)
    if not amp_norm:
        amp_norm = (
            {"seabed_25C_07": round(i_amp), "seabed_30C_08": round(i_amp * 0.91), "air_40C": round(i_amp * 1.04)}
            if is_sub
            else {"direct_buried": round(i_amp), "buried_in_duct": round(i_amp * 0.91), "air_trefoil": round(i_amp * 1.12), "air_flat": round(i_amp * 1.24)}
        )
    if "buried_in_duct" in amp_norm and "duct" not in amp_norm:
        amp_norm["duct"] = amp_norm["buried_in_duct"]
    if "seabed_25C_07" in amp_norm and "seabed_3m_25C_07" not in amp_norm:
        amp_norm["seabed_3m_25C_07"] = amp_norm["seabed_25C_07"]

    sheath_tag = {
        "CAS": "Vỏ nhôm gợn sóng (CAS)",
        "SAS": "Vỏ nhôm trơn (SAS)",
        "LEAD": "Vỏ chì (LEAD)",
        "CWS": "Màn sợi đồng (CWS)",
        "LEAD_SWA": "Cáp biển Vỏ chì + Giáp thép (LEAD_SWA)",
        "CWS_SWA": "Cáp biển Sợi đồng + Giáp thép (CWS_SWA)",
        "CTS_STA": "Băng đồng + Giáp băng thép (CTS_STA)",
        "PVC": "Hạ thế XLPE/PVC",
    }.get(sheath_code, str(raw.get("sheath_type") or sheath_code))

    area_str = str(int(area)) if float(area).is_integer() else str(area)
    display_name = str(
        raw.get("name")
        or f"{manufacturer} {v_rating} {cores}×{area_str}mm² {mat} ({sheath_tag})"
    )

    geo_full = {
        **geo_raw,
        "d_conductor_mm": round(d_c, 2),
        "t_conductor_screen_mm": t_cs,
        "t_insulation_mm": t_ins,
        "t_insulation_screen_mm": t_is,
        "screen_type": screen_type,
        "sheath_code": sheath_code,
        "t_metal_sheath_mm": t_metal,
        "t_outer_sheath_mm": t_outer,
        "od_mm": d_outer,
        "weight_kg_m": weight_kg_m,
    }
    elec_full = {
        **elec,
        "r_dc_20_ohm_km": r20,
        "r_ac_90_ohm_km": r90,
        "c_uF_km": c_uF,
        "x_ohm_km": x_ohm,
        "l_mH_km": l_mH,
        "charging_current_A_km": ic_A_km,
        "tan_delta": tan_d,
        "i_sc_core_1s_kA": i_sc_core,
        "i_sc_screen_1s_kA": i_sc_screen,
    }

    return {
        "id": cid,
        "name": display_name,
        "manufacturer": manufacturer,
        "series": series,
        "cable_type": str(raw.get("cable_type") or series),
        "standard": str(raw.get("standard") or "IEC 60287 / IEC 60949"),
        "environment": environment,
        "application": application,
        "voltage_class": v_class,
        "voltage_rating": v_rating,
        "voltage_designation": v_rating,
        "Un_kV": un_kv,
        "u_n_kV": un_kv,
        "Um_kV": u_m_kv,
        "cores": cores,
        "conductor_material": mat,
        "conductor_shape": str(raw.get("conductor_shape") or "CC"),
        "section_mm2": area,
        "area_mm2": area,
        "r_c_mm": r_c,
        "r_i_mm": r_i,
        "d_outer_mm": d_outer,
        "weight_kg_m": weight_kg_m,
        "R20_ohm_km": r20,
        "R90_ohm_km": r90,
        "X_ohm_km": x_ohm,
        "C_uF_km": c_uF,
        "L_mH_km": l_mH,
        "charging_current_A_km": ic_A_km,
        "eps_r": eps_r,
        "tan_d": tan_d,
        "sheath_code": sheath_code,
        "sheath_type_label": str(raw.get("sheath_type") or sheath_tag),
        "screen_type": screen_type,
        "sheath_type": sh_type,
        "sheath_material": sh_mat,
        "sheath_section_mm2": sh_sec,
        "sheath_r_mean_mm": r_screen_mean,
        "sheath_thickness_mm": t_metal,
        "S_1wire_mm2": s_1wire,
        "armour_material": arm_mat,
        "armour_section_mm2": arm_sec,
        "I_amp_A": round(i_amp, 1),
        "I_sc_core_1s_kA": i_sc_core,
        "I_sc_screen_1s_kA": i_sc_screen,
        "is_submarine": is_sub,
        "is_custom": bool(raw.get("is_custom")),
        "source": str(raw.get("source_ref") or raw.get("source") or "Master Catalog v4.0"),
        "geometry": geo_full,
        "electrical": elec_full,
        "ampacity_A": amp_norm,
    }


def load_master_cables() -> List[Dict[str, Any]]:
    if not MASTER_CATALOG_PATH.exists():
        return []
    try:
        data = json.loads(MASTER_CATALOG_PATH.read_text(encoding="utf-8"))
        raw_list = data.get("cables", []) if isinstance(data, dict) else []
        out: List[Dict[str, Any]] = []
        seen: set[str] = set()
        for item in raw_list:
            if isinstance(item, dict) and item.get("id"):
                cid = str(item["id"])
                if cid not in seen:
                    out.append(_normalize_master_record(item))
                    seen.add(cid)
        return out
    except Exception:
        return []


def load_custom_cables() -> List[Dict[str, Any]]:
    if not CUSTOM_CABLES_PATH.exists():
        return []
    try:
        data = json.loads(CUSTOM_CABLES_PATH.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [_normalize_master_record({**c, "is_custom": True}) for c in data if isinstance(c, dict) and c.get("id")]
    except Exception:
        return []
    return []


def _write_custom_cables(items: List[Dict[str, Any]]) -> None:
    CUSTOM_CABLES_PATH.parent.mkdir(parents=True, exist_ok=True)
    CUSTOM_CABLES_PATH.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def save_custom_cable(cable: Dict[str, Any]) -> Dict[str, Any]:
    raw_items: List[Dict[str, Any]] = []
    if CUSTOM_CABLES_PATH.exists():
        try:
            loaded = json.loads(CUSTOM_CABLES_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                raw_items = loaded
        except Exception:
            raw_items = []
    raw_id = str(cable.get("id") or "").strip()
    if not raw_id:
        slug = re.sub(r"[^A-Za-z0-9]+", "_", str(cable.get("name", "CUSTOM_CABLE"))).strip("_")[:36]
        raw_id = f"CUSTOM_{slug}_{int(time.time() * 1000) % 100000}"
    record = _normalize_master_record({**cable, "id": raw_id, "is_custom": True, "source": "Custom User Cable"})
    raw_items = [c for c in raw_items if c.get("id") != raw_id]
    raw_items.insert(0, record)
    _write_custom_cables(raw_items)
    return record


def delete_custom_cable(cable_id: str) -> bool:
    if not CUSTOM_CABLES_PATH.exists():
        return False
    try:
        items = json.loads(CUSTOM_CABLES_PATH.read_text(encoding="utf-8"))
    except Exception:
        return False
    new_items = [c for c in items if c.get("id") != cable_id]
    if len(new_items) == len(items):
        return False
    _write_custom_cables(new_items)
    return True


def get_full_catalog() -> Dict[str, Any]:
    merged_cables: List[Dict[str, Any]] = []
    existing_ids: set[str] = set()
    # 1. User-added custom cables first
    for cust_c in load_custom_cables():
        cid = cust_c["id"]
        if cid not in existing_ids:
            merged_cables.append(cust_c)
            existing_ids.add(cid)
    # 2. Core Master Cable Catalog (56+ verified + 02_catalogs scanned SKUs)
    for master_c in load_master_cables():
        cid = master_c["id"]
        if cid not in existing_ids:
            merged_cables.append(master_c)
            existing_ids.add(cid)
    # 3. Verified engineering baseline cables (normalized to unified schema)
    for base_c in CABLE_CATALOG.values():
        if base_c["id"] not in existing_ids:
            merged_cables.append(_normalize_master_record({**base_c, "source": "Verified Engineering Baseline"}))
            existing_ids.add(base_c["id"])
    # 4. Any legacy extracted cables
    for ext_c in load_extracted_cables():
        if ext_c.get("id") and ext_c["id"] not in existing_ids:
            merged_cables.append(_normalize_master_record(ext_c))
            existing_ids.add(ext_c["id"])
    return {
        "schema_version": "4.0.0",
        "cables": merged_cables,
        "derating_factors": get_derating_factors(),
        "acsr": list(ACSR_CATALOG.values()),
        "opgw": list(OPGW_CATALOG.values()),
        "insulators": list(INSULATOR_CATALOG.values()),
        "arresters": list(ARRESTER_CATALOG.values()),
        "transformers": list(TRANSFORMER_CATALOG.values()),
    }


def filter_cables(
    environment: Optional[str] = None,
    application: Optional[str] = None,
    voltage_class: Optional[str] = None,
    u_n_kV: Optional[float] = None,
    sheath_code: Optional[str] = None,
    manufacturer: Optional[str] = None,
    screen_type: Optional[str] = None,
    area_mm2: Optional[float] = None,
    q: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    all_cables = get_full_catalog()["cables"]
    filtered: List[Dict[str, Any]] = []

    env_q = (environment or "").strip().lower()
    app_q = (application or "").strip().lower()
    if env_q in ("onshore", "land", "onshore_cable"):
        env_q = "onshore"
    elif env_q in ("submarine", "subsea", "submarine_cable"):
        env_q = "submarine"
    if not env_q and app_q and app_q != "all":
        env_q = "submarine" if "sub" in app_q else "onshore"

    vc_q = (voltage_class or "").strip().upper()
    sh_q = (sheath_code or "").strip().upper()
    mfr_q = (manufacturer or "").strip().lower()
    scr_q = (screen_type or "").strip().lower()
    s_q = (q or search or "").strip().lower()

    for c in all_cables:
        if env_q and env_q != "all":
            if str(c.get("environment", "")).lower() != env_q:
                continue
        if vc_q and vc_q != "ALL":
            if str(c.get("voltage_class", "")).upper() != vc_q:
                continue
        if u_n_kV is not None:
            if abs(float(c.get("Un_kV") or 0) - float(u_n_kV)) > 0.5:
                continue
        if sh_q and sh_q != "ALL":
            if str(c.get("sheath_code", "")).upper() != sh_q:
                continue
        if mfr_q and mfr_q != "all":
            if mfr_q == "custom":
                if not c.get("is_custom"):
                    continue
            elif mfr_q not in str(c.get("manufacturer", "")).lower():
                continue
        if scr_q and scr_q != "all":
            if scr_q == "armoured_gsw":
                if float(c.get("armour_section_mm2") or 0) <= 0:
                    continue
            elif str(c.get("screen_type", "")).lower() != scr_q and str(c.get("sheath_code", "")).lower() != scr_q:
                continue
        if area_mm2 is not None:
            if abs(float(c.get("section_mm2") or 0) - float(area_mm2)) > 0.5:
                continue
        if s_q:
            hay = (
                f"{c.get('id','')} {c.get('name','')} {c.get('cable_type','')} {c.get('manufacturer','')} "
                f"{c.get('series','')} {c.get('voltage_rating','')} {c.get('Un_kV','')} "
                f"{c.get('section_mm2','')} {c.get('sheath_code','')} {c.get('screen_type','')} {c.get('environment','')}"
            ).lower()
            if s_q not in hay:
                continue
        filtered.append(c)

    manufacturers = sorted({str(c.get("manufacturer") or "") for c in all_cables if c.get("manufacturer")})
    voltage_classes = [v for v in ("LV", "MV", "HV", "EHV") if any(c.get("voltage_class") == v for c in all_cables)]
    u_n_values = sorted({float(c.get("Un_kV") or 0) for c in all_cables if float(c.get("Un_kV") or 0) > 0})
    sheath_codes = sorted({str(c.get("sheath_code") or "") for c in all_cables if c.get("sheath_code")})
    screen_types = sorted({str(c.get("screen_type") or "") for c in all_cables if c.get("screen_type")})
    areas_mm2 = sorted({float(c.get("section_mm2") or 0) for c in all_cables if float(c.get("section_mm2") or 0) > 0})

    return {
        "schema_version": "4.0.0",
        "total": len(all_cables),
        "filtered": len(filtered),
        "facets": {
            "environments": ["onshore", "submarine"],
            "applications": ["onshore_cable", "submarine_cable"],
            "voltage_classes": voltage_classes,
            "u_n_kV": u_n_values,
            "sheath_codes": sheath_codes,
            "manufacturers": manufacturers,
            "screen_types": screen_types,
            "areas_mm2": areas_mm2,
        },
        "cables": filtered,
    }
