"""
Equipment Catalog Database v3.0:
Merges verified engineering baseline catalog with dynamically ingested catalog entries
from reference_library/02_catalogs/ (via library_ingestor.py).
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from app.core.library_ingestor import load_extracted_cables

CUSTOM_CABLES_PATH = Path(__file__).resolve().parent.parent / "data" / "custom_cables.json"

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


def load_custom_cables() -> List[Dict[str, Any]]:
    if not CUSTOM_CABLES_PATH.exists():
        return []
    try:
        data = json.loads(CUSTOM_CABLES_PATH.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [{**c, "is_custom": True} for c in data if isinstance(c, dict) and c.get("id")]
    except Exception:
        return []
    return []


def _write_custom_cables(items: List[Dict[str, Any]]) -> None:
    CUSTOM_CABLES_PATH.parent.mkdir(parents=True, exist_ok=True)
    CUSTOM_CABLES_PATH.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def save_custom_cable(cable: Dict[str, Any]) -> Dict[str, Any]:
    items = load_custom_cables()
    raw_id = str(cable.get("id") or "").strip()
    if not raw_id:
        slug = re.sub(r"[^A-Za-z0-9]+", "_", str(cable.get("name", "CUSTOM_CABLE"))).strip("_")[:36]
        raw_id = f"CUSTOM_{slug}_{int(time.time() * 1000) % 100000}"
    record = {**cable, "id": raw_id, "is_custom": True}
    items = [c for c in items if c.get("id") != raw_id]
    items.insert(0, record)
    _write_custom_cables(items)
    return record


def delete_custom_cable(cable_id: str) -> bool:
    items = load_custom_cables()
    new_items = [c for c in items if c.get("id") != cable_id]
    if len(new_items) == len(items):
        return False
    _write_custom_cables(new_items)
    return True


def get_full_catalog() -> Dict[str, Any]:
    merged_cables: List[Dict[str, Any]] = []
    existing_ids: set[str] = set()
    # Put user-added custom cables first so engineers see their own cables immediately
    for cust_c in load_custom_cables():
        cid = cust_c["id"]
        if cid not in existing_ids:
            merged_cables.append(cust_c)
            existing_ids.add(cid)
    for base_c in CABLE_CATALOG.values():
        if base_c["id"] not in existing_ids:
            merged_cables.append(base_c)
            existing_ids.add(base_c["id"])
    for ext_c in load_extracted_cables():
        if ext_c.get("id") and ext_c["id"] not in existing_ids:
            merged_cables.append(ext_c)
            existing_ids.add(ext_c["id"])
    return {
        "cables": merged_cables,
        "acsr": list(ACSR_CATALOG.values()),
        "opgw": list(OPGW_CATALOG.values()),
        "insulators": list(INSULATOR_CATALOG.values()),
        "arresters": list(ARRESTER_CATALOG.values()),
        "transformers": list(TRANSFORMER_CATALOG.values()),
    }
