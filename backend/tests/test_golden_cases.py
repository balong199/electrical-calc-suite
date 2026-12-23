"""
Golden Test Suite v3.0 — Section 4 of SPEC_V3.md (10/10 Workbooks WB01..WB10)
+ Excel Sheet Tabs & A4 Appendix contract
+ Reference Library Ingestor
+ Multi-User Home Center Auth & Project Workspaces
+ Live Excel formula Export (.xlsx / .docx / ZnOdata)
"""
from __future__ import annotations

import io
import json
import uuid
import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.main import app
from app.engines.m01_line_cable import M01Input, calculate_m01
from app.engines.m02_ampacity import M02Input, calculate_m02
from app.engines.m03_short_circuit import M03Input, calculate_m03
from app.engines.m04_sheath_svl import M04Input, calculate_m04
from app.engines.m05_hv_transients import M05Input, calculate_m05
from app.engines.m06_collector_flow import M06Input, calculate_m06
from app.engines.m07_reactive_poc import M07Input, calculate_m07
from app.engines.m08_earthing import M08Input, calculate_m08
from app.engines.m09_ohl_design import M09Input, calculate_m09
from app.engines.m10_dppa_financial import M10Input, calculate_m10

client = TestClient(app)


def assert_close(actual: float, expected: float, rel_tol: float = 0.002, label: str = "") -> None:
    diff = abs(actual - expected)
    assert diff <= max(abs(expected) * rel_tol, 1e-4), f"{label}: got {actual}, expected {expected}"


def test_benchmark_wb01_500kv_cable():
    res = calculate_m01(M01Input())
    assert_close(res.outputs["C1_uF_km"], 0.1893, 0.002, "WB01 C1")
    assert_close(res.outputs["Zc_ohm"], 28.68, 0.002, "WB01 Zc")
    assert_close(res.outputs["Qc_total_MVAr"], 299.47, 0.002, "WB01 Qc")


def test_golden_wb02_dielectric_loss_220kv():
    res = calculate_m02(M02Input(Un_kV=220.0, f_Hz=50.0, C_uF_km=0.2000, tan_d=0.001))
    assert_close(res.outputs["Wd_W_m"], 1.0137, 0.001, "WB02 Wd (BUG-01)")


def test_golden_wb03_ztt_3x300_pb_and_cleat_force():
    res = calculate_m03(M03Input())
    assert_close(res.outputs["I_AD_cond_kA"], 42.925, 0.002, "WB03 I_AD_Cu")
    assert_close(res.outputs["I_SC_sheath_kA"], 10.32, 0.003, "WB03 I_SC_Pb")
    assert_close(res.outputs["F_trefoil_kN_m"], 11.08, 0.003, "WB03 F_trefoil (BUG-03)")


def test_golden_wb04_svl_500kv():
    res = calculate_m04(M04Input())
    assert_close(res.outputs["De_m"], 931.3, 0.002, "WB04 De")
    assert_close(res.outputs["E_s_norm_V"], 91.9, 0.005, "WB04 Es_norm")
    assert_close(res.outputs["E_s_fault_kV"], 4.89, 0.005, "WB04 Es_fault")


def test_golden_wb05_corona_and_trv():
    res = calculate_m05(M05Input())
    assert_close(res.outputs["E_rms_kV_cm"], 16.83, 0.003, "WB05 E_rms")
    assert_close(res.outputs["E_limit_kV_cm"], 18.90, 0.001, "WB05 0.9*E0")
    assert_close(res.outputs["uc_actual_kV"], 788.1, 0.005, "WB05 TRV uc")


def test_benchmark_wb06_isolated_35kv():
    res = calculate_m06(M06Input())
    assert_close(res.outputs["Ic_cable_A"], 9.41, 0.005, "WB06 Ic_cable")
    assert_close(res.outputs["Ic_ohl_A"], 1.37, 0.01, "WB06 Ic_ohl")
    assert_close(res.outputs["Ic_total_A"], 10.78, 0.005, "WB06 Ic_total")
    assert res.overall_status == "FAIL"


def test_benchmark_wb07_bug08_delta():
    res = calculate_m07(M07Input())
    assert_close(res.outputs["Qc_collector_kVAr"], 11451.86, 0.001, "WB07 Qc_cable")
    assert_close(res.outputs["Qc_wrong_ohl_kVAr"], 1250.97, 0.001, "WB07 Qc_wrong_ohl")
    assert_close(res.outputs["delta_Qc_bug08_kVAr"], 10200.89, 0.001, "WB07 delta BUG-08")


def test_benchmark_wb08_wtg_deep_well():
    res = calculate_m08(M08Input())
    assert_close(res.outputs["U_tx_V"], 459.3, 0.002, "WB08 U_tx_50")
    assert_close(res.outputs["U_b_V"], 1489.2, 0.002, "WB08 U_b_50")
    assert_close(res.outputs["well_bug_reduction_pct"], 13.0, 0.01, "WB08 Deep well 13%")


def test_golden_wb09_cardano_and_opgw():
    r57 = calculate_m09(M09Input(acsr_id="ACSR_120_19", opgw_id="OPGW-57", t_opgw_s=0.35))
    r70 = calculate_m09(M09Input(acsr_id="ACSR_120_19", opgw_id="OPGW-70", t_opgw_s=0.50))
    assert r57.outputs["cardano_residual"] < 1e-12
    assert_close(r57.outputs["I_cp_opgw_kA"], 8.77, 0.002, "WB09 OPGW-57 @ 0.35s")
    assert_close(r70.outputs["I_cp_opgw_kA"], 9.40, 0.002, "WB09 OPGW-70 @ 0.50s")
    assert calculate_m09(M09Input(acsr_id="ACSR_240_32")).outputs["R20_ohm_km"] == 0.1182


def test_golden_wb10_dppa_wind_50mw_irr():
    res = calculate_m10(M10Input())
    assert res.outputs["project_firr_pct"] is not None
    assert_close(res.outputs["project_firr_pct"], 18.13, 0.005, "WB10 Project FIRR")
    assert len(res.outputs["six_configs"]) == 6


@pytest.mark.parametrize(
    "wb_id,sweep_param,x_min,x_max",
    [
        ("WB01", "L_km", 1.0, 20.0),
        ("WB02", "rho_T_K_m_W", 0.6, 2.5),
        ("WB03", "t_fault_s", 0.1, 2.0),
        ("WB04", "L_sec_km", 0.1, 1.5),
        ("WB05", "Isc_3p_kA", 10.0, 63.0),
        ("WB06", "power_scale", 0.2, 1.4),
        ("WB07", "P_rated_MW", 50.0, 150.0),
        ("WB08", "t_s_s", 0.2, 1.2),
        ("WB09", "wind_speed_m_s", 0.5, 3.0),
        ("WB10", "dppa_price_USD_MWh", 60.0, 100.0),
    ],
)
def test_api_wb_sheets_and_sweep(wb_id: str, sweep_param: str, x_min: float, x_max: float):
    d = client.get(f"/api/v1/defaults/{wb_id}").json()["defaults"]
    r_calc = client.post(f"/api/v1/calc/{wb_id}", json=d)
    assert r_calc.status_code == 200
    body = r_calc.json()
    assert body["wb_id"] == wb_id
    assert len(body["sheets"]) >= 3
    assert any(s["sheet_kind"] == "appendix_a4" for s in body["sheets"])
    assert len(body["conclusion_vi"]) > 10
    json.dumps(body, allow_nan=False)

    r_sw = client.post(f"/api/v1/sweep/{wb_id}", json={"base_inputs": d, "param_x": sweep_param, "x_min": x_min, "x_max": x_max, "steps": 11})
    assert r_sw.status_code == 200
    json.dumps(r_sw.json(), allow_nan=False)


def test_reference_library_ingestor_and_catalog():
    r_idx = client.get("/api/v1/library/index")
    assert r_idx.status_code == 200
    counts = r_idx.json()["counts"]
    assert counts["excel_templates"] >= 15
    assert counts["catalog_pdfs"] >= 28
    assert counts["standards"] >= 10

    r_cat = client.get("/api/v1/catalog")
    assert r_cat.status_code == 200
    assert len(r_cat.json()["cables"]) >= 12


def test_home_center_multi_user_and_projects():
    # Team users seeded
    r_team = client.get("/api/v1/auth/team")
    assert r_team.status_code == 200
    assert len(r_team.json()) >= 3

    # Register a new engineer
    unique_email = f"eng_{uuid.uuid4().hex[:6]}@ecs.vn"
    r_reg = client.post("/api/v1/auth/register", json={"email": unique_email, "password": "secret123", "full_name": "KS. Test MultiUser", "role": "Kỹ sư Điện", "department": "Tổ Thiết kế"})
    assert r_reg.status_code == 200
    token = r_reg.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create, save, clone, and delete project
    r_create = client.post("/api/v1/projects", headers=headers, json={"name": "Dự án Test Home Center", "code": "HC-TEST-01", "voltage_level": "220/35 kV", "category": "Điện gió", "visibility": "private"})
    assert r_create.status_code == 200
    pid = r_create.json()["id"]

    r_list = client.get("/api/v1/projects", headers=headers)
    assert r_list.status_code == 200
    assert any(p["id"] == pid for p in r_list.json())

    r_clone = client.post(f"/api/v1/projects/{pid}/clone", headers=headers)
    assert r_clone.status_code == 200
    cid = r_clone.json()["id"]

    assert client.delete(f"/api/v1/projects/{cid}", headers=headers).status_code == 200
    assert client.delete(f"/api/v1/projects/{pid}", headers=headers).status_code == 200


def test_export_xlsx_docx_and_zno_zero_formula_errors():
    results = {}
    for wb_id in [f"WB{i:02d}" for i in range(1, 11)]:
        d = client.get(f"/api/v1/defaults/{wb_id}").json()["defaults"]
        results[wb_id] = client.post(f"/api/v1/calc/{wb_id}", json=d).json()

    payload = {"project_name": "Kiểm chứng Excel V3", "context": {"Un_kV": 500.0}, "modules_results": results}
    r_xlsx = client.post("/api/v1/reports/xlsx", json=payload)
    assert r_xlsx.status_code == 200
    wb = load_workbook(io.BytesIO(r_xlsx.content), data_only=False)
    assert "TongHop_10Workbooks" in wb.sheetnames
    ws = wb["TongHop_10Workbooks"]
    assert str(ws["C4"].value).startswith("=COUNTA(")
    for sheet in wb.worksheets:
        for row in sheet.iter_rows(values_only=True):
            for val in row:
                if isinstance(val, str):
                    assert "#REF!" not in val and "#VALUE!" not in val and "#NAME?" not in val

    r_docx = client.post("/api/v1/reports/docx", json=payload)
    assert r_docx.status_code == 200 and len(r_docx.content) > 5000

    r_wb_exp = client.post("/api/v1/export/WB02?format=xlsx", json={})
    assert r_wb_exp.status_code == 200


def test_custom_wb06_branched_submarine_cable():
    d = client.get("/api/v1/defaults/WB06").json()["defaults"]
    d["Un_kV"] = 66.0
    d["neutral_mode"] = "ngr"
    d["branches"] = [
        {"branch_id": "L1_BIEN", "from_node": "TBA", "to_node": "J1", "line_type": "submarine", "material": "Cu", "length_km": 4.0, "R20_ohm_km": 0.06, "X_ohm_km": 0.115, "C0_uF_km": 0.28, "I_amp_A": 620.0, "P_gen_MW": 0.0, "Q_gen_MVAr": 0.0},
        {"branch_id": "L2_NHANH_A", "from_node": "J1", "to_node": "WTG1", "line_type": "submarine", "material": "Cu", "length_km": 2.0, "R20_ohm_km": 0.06, "X_ohm_km": 0.115, "C0_uF_km": 0.28, "I_amp_A": 620.0, "P_gen_MW": 12.0, "Q_gen_MVAr": 0.0},
        {"branch_id": "L3_NHANH_B", "from_node": "J1", "to_node": "WTG2", "line_type": "cable", "material": "Al", "length_km": 1.5, "R20_ohm_km": 0.10, "X_ohm_km": 0.114, "C0_uF_km": 0.24, "I_amp_A": 415.0, "P_gen_MW": 8.0, "Q_gen_MVAr": 0.0},
    ]
    r = client.post("/api/v1/calc/WB06", json=d)
    assert r.status_code == 200
    out = r.json()["outputs"]
    assert out["Ic_submarine_A"] > 10.0
    assert out["P_loss_submarine_kW"] > 0.0
    assert out["Ic_cable_A"] > 0.0
    assert len(out["branches"]) == 3


def test_custom_wb08_multi_turbine_and_tba_sites():
    d = client.get("/api/v1/defaults/WB08").json()["defaults"]
    d["extra_sites"] = [
        {"site_id": "TB2", "design_mode": "wtg_foundation", "geology_id": "Dat_Doi_Cao", "rho_1_ohm_m": 400.0, "rho_2_ohm_m": 180.0, "h_layer1_m": 6.0, "L_x_m": 22.0, "L_y_m": 22.0, "D_spacing_m": 4.4, "n_rods": 8, "n_deep_wells": 2, "L_well_m": 30.0, "I_fault_kA": 5.0, "S_f": 0.6, "t_s_s": 0.5},
        {"site_id": "TBA_110", "design_mode": "substation_grid", "geology_id": "Dat_TBA", "rho_1_ohm_m": 150.0, "rho_2_ohm_m": 70.0, "h_layer1_m": 4.0, "L_x_m": 80.0, "L_y_m": 60.0, "D_spacing_m": 6.0, "n_rods": 24, "n_deep_wells": 2, "L_well_m": 30.0, "I_fault_kA": 25.0, "S_f": 0.7, "t_s_s": 0.5},
    ]
    r = client.post("/api/v1/calc/WB08", json=d)
    assert r.status_code == 200
    out = r.json()["outputs"]
    assert len(out["sites_summary"]) == 3
    assert any(s["site_id"] == "TBA_110" for s in out["sites_summary"])


def test_custom_wb09_conductor_override():
    d = client.get("/api/v1/defaults/WB09").json()["defaults"]
    d["Un_kV"] = 220.0
    d["Um_kV"] = 245.0
    d["custom_R20_ohm_km"] = 0.085
    r = client.post("/api/v1/calc/WB09", json=d)
    assert r.status_code == 200
    assert abs(r.json()["outputs"]["R20_ohm_km"] - 0.085) < 1e-6


def test_custom_cable_catalog_crud_and_wb03_to_wb07_tabs():
    payload = {
        "name": "Prysmian 66kV 3x500mm2 Cu Submarine Test",
        "manufacturer": "Prysmian",
        "Un_kV": 66.0,
        "cores": 3,
        "conductor_material": "Cu",
        "section_mm2": 500.0,
        "r_c_mm": 13.2,
        "r_i_mm": 27.5,
        "d_outer_mm": 132.0,
        "R20_ohm_km": 0.0366,
        "X_ohm_km": 0.118,
        "C_uF_km": 0.255,
        "eps_r": 2.5,
        "tan_d": 0.0008,
        "sheath_material": "Pb",
        "sheath_section_mm2": 180.0,
        "sheath_r_mean_mm": 29.0,
        "sheath_thickness_mm": 2.4,
        "I_amp_A": 710.0,
        "is_submarine": True,
    }
    r_add = client.post("/api/v1/catalog/cables", json=payload)
    assert r_add.status_code == 200
    cid = r_add.json()["cable"]["id"]
    assert any(c["id"] == cid for c in r_add.json()["catalog"]["cables"])

    # Verify WB01..WB07 all expose the Catalog Cáp tab
    for wb in ["WB01", "WB02", "WB03", "WB04", "WB05", "WB06", "WB07"]:
        d = client.get(f"/api/v1/defaults/{wb}").json()["defaults"]
        res = client.post(f"/api/v1/calc/{wb}", json=d).json()
        assert any(sh["sheet_kind"] == "catalog" for sh in res["sheets"]), f"{wb} missing catalog tab"

    r_del = client.delete(f"/api/v1/catalog/cables/{cid}")
    assert r_del.status_code == 200
    assert not any(c["id"] == cid for c in r_del.json()["catalog"]["cables"])


def test_wb08_v31_onshore_nearshore_offshore_and_5_sheets():
    # 1. Onshore Ring + Square Grid with Schwarz Mutual Resistance Rm & edge case N_rods=0
    r_on = calculate_m08(M08Input(design_mode="onshore_ring_square_grid", include_foundation_ring=True, r_ring_m=9.0, n_rods=12))
    assert r_on.outputs["R_m_schwarz_ohm"] > 0.0
    assert r_on.outputs["A_min_mm2"] > 0.0
    r_zero_rods = calculate_m08(M08Input(design_mode="onshore_ring_square_grid", n_rods=0, n_deep_wells=0))
    assert r_zero_rods.outputs["R_onshore_ohm"] > 0.0

    # 2. Nearshore Low Tide (h=0) vs High Tide (h=4m) + Galvanic Red Alert for Bare Copper
    r_ns = calculate_m08(M08Input(design_mode="nearshore_high_pile", nearshore_pile_type="rc_concrete", nearshore_h_tide_max_m=4.0, nearshore_material="galvanized_steel"))
    ns = r_ns.outputs["nearshore"]
    assert ns["R_low_tide_ohm"] > ns["R_high_tide_ohm"] > 0.0
    assert ns["galvanic_alert"] is False

    r_ns_cu = calculate_m08(M08Input(design_mode="nearshore_high_pile", nearshore_material="bare_copper"))
    assert r_ns_cu.outputs["nearshore"]["galvanic_alert"] is True
    assert r_ns_cu.overall_status == "FAIL"
    assert any("GALVANIC" in w.upper() or "ĐỒNG TRẦN" in w.upper() for w in r_ns_cu.warnings)

    # 3. Offshore Monopile vs Jacket with f_bare=0.1 & edge case h_water=0
    r_mp = calculate_m08(M08Input(design_mode="offshore_monopile_jacket", offshore_type="monopile", offshore_h_water_m=25.0, offshore_f_bare=0.1))
    r_jk = calculate_m08(M08Input(design_mode="offshore_monopile_jacket", offshore_type="jacket", offshore_n_legs=4, offshore_h_water_m=25.0, offshore_f_bare=0.15))
    assert 0.0 < r_mp.outputs["offshore"]["R_offshore_ohm"] < 1.0
    assert 0.0 < r_jk.outputs["offshore"]["R_offshore_ohm"] < r_mp.outputs["offshore"]["R_offshore_ohm"]
    r_off_dry = calculate_m08(M08Input(design_mode="offshore_monopile_jacket", offshore_h_water_m=0.0, offshore_f_bare=0.1))
    assert r_off_dry.outputs["offshore"]["R_offshore_ohm"] > 0.0

    # 4. API 5-Tab Excel Sheet check + Sweep 6 charts
    d = client.get("/api/v1/defaults/WB08").json()["defaults"]
    res_api = client.post("/api/v1/calc/WB08", json=d).json()
    sheet_names = [s["name"] for s in res_api["sheets"]]
    for expected in ["1_Do_Wenner_2Lop", "2_Onshore_Vong_LuoiVuong", "3_Nearshore_BaiTrieu", "4_Offshore_Monopile_Jacket", "5_TBA_va_TongHop"]:
        assert expected in sheet_names, f"Missing sheet {expected} in {sheet_names}"
    sw = client.post("/api/v1/sweep/WB08", json={"base_inputs": d, "param_x": "t_s_s", "x_min": 0.2, "x_max": 1.2, "steps": 11}).json()
    assert len(sw.get("extra_charts", [])) >= 5


def test_benchmark_cu_300mm2_iec60949_and_5_audit_fixes():
    # Benchmark_Cu_300mm2_IEC60949: Cu 300 mm² (K=226, beta=234.5, 90 -> 250°C)
    # t = 0.5s @ 8.43 kA -> I_AD = 60.705 kA, S_min = 41.7 mm²
    r_05 = calculate_m03(M03Input(conductor_material="Cu", S_cond_mm2=300.0, theta_i_cond_C=90.0, theta_f_cond_C=250.0, Isc_3p_kA=8.43, t_fault_s=0.5))
    assert r_05.outputs["beta_cond"] == 234.5
    assert abs(r_05.outputs["I_AD_cond_kA"] - 60.706) < 0.05
    assert abs(r_05.outputs["S_min_cond_mm2"] - 41.7) < 0.2

    # t = 1.0s @ 8.43 kA -> I_AD = 42.925 kA, theta_actual ≈ 95.1-95.3°C
    r_10_low = calculate_m03(M03Input(conductor_material="Cu", S_cond_mm2=300.0, theta_i_cond_C=90.0, theta_f_cond_C=250.0, Isc_3p_kA=8.43, t_fault_s=1.0))
    assert abs(r_10_low.outputs["I_AD_cond_kA"] - 42.925) < 0.05
    assert 94.8 <= r_10_low.outputs["theta_actual_cond_C"] <= 95.6

    # t = 1.0s @ 39.64 kA -> theta_actual ≈ 222.2-222.6°C <= 250°C (PASS), S_min = 277.0 mm²
    r_10_hi = calculate_m03(M03Input(conductor_material="Cu", S_cond_mm2=300.0, theta_i_cond_C=90.0, theta_f_cond_C=250.0, Isc_3p_kA=39.64, t_fault_s=1.0))
    assert 221.5 <= r_10_hi.outputs["theta_actual_cond_C"] <= 223.5
    assert abs(r_10_hi.outputs["S_min_cond_mm2"] - 277.0) < 0.5
    assert r_10_hi.checks[0].status == "PASS"

    # t = 3.0s -> I_AD = 24.783 kA
    r_30 = calculate_m03(M03Input(conductor_material="Cu", S_cond_mm2=300.0, theta_i_cond_C=90.0, theta_f_cond_C=250.0, Isc_3p_kA=8.43, t_fault_s=3.0))
    assert abs(r_30.outputs["I_AD_cond_kA"] - 24.783) < 0.05

    # Audit Rule #1: Mismatched core diameter (41.8 mm for 300 mm²) triggers geometry warning
    r_bug1 = calculate_m03(M03Input(S_cond_mm2=300.0, d_cond_mm=41.8))
    assert any("nhất quán hình học" in w for w in r_bug1.warnings)

    # Audit Rule #4 & #5: True Sec 5.3/6.1 epsilon (not hardcoded 1.2) + IEC 61914 cleat force & L_cleat_max + PL9 ECC
    assert r_10_hi.outputs["epsilon_non_adiabatic"] != 1.2
    assert r_10_hi.outputs["L_cleat_max_m"] > 0
    assert r_10_hi.outputs["S_min_ecc_mm2"] > 0

    # API 4 official tabs + Catalog + Appendix A4 + 3 sweep charts
    d = client.get("/api/v1/defaults/WB03").json()["defaults"]
    res_api = client.post("/api/v1/calc/WB03", json=d).json()
    names = [s["name"] for s in res_api["sheets"]]
    for expected in ["PL5_NganMach_LoiCap", "PL6_NganMach_ManChan_Giap", "PL9_DayNoiDat_va_KepCap", "LienKet_WB"]:
        assert expected in names, f"Missing WB03 tab {expected} in {names}"
    assert len(res_api["outputs"]["pl5_time_table"]) == 4
    sw = client.post("/api/v1/sweep/WB03", json={"base_inputs": d, "param_x": "t_fault_s", "x_min": 0.2, "x_max": 3.0, "steps": 15}).json()
    assert len(sw.get("extra_charts", [])) >= 2


def test_unified_3_route_types_and_dag_v32():
    # Switch all 3 route types across WB01, WB02, WB03, WB06, WB07 cleanly
    for rt in ("onshore_cable", "submarine_cable", "overhead_line"):
        for wb in ("WB01", "WB02", "WB03", "WB06", "WB07"):
            d = client.get(f"/api/v1/defaults/{wb}").json()["defaults"]
            d["route_type"] = rt
            r = client.post(f"/api/v1/calc/{wb}", json=d)
            assert r.status_code == 200, f"{wb} failed for route_type={rt}: {r.text}"

    # Verify DAG impact includes route_type and stays strictly acyclic
    imp = client.post("/api/v1/dag/impact", json={"changed_fields": ["route_type", "S_cond_mm2"]}).json()
    for target in ("WB01", "WB02", "WB03", "WB06", "WB07", "WB10"):
        assert target in imp["recalc_wb_order"]
    dag = client.get("/api/v1/dag").json()
    assert dag["is_acyclic"] is True


def test_master_cable_catalog_v40_380plus_skus_filter_derating_and_wb01_to_wb07():
    import math

    # 1. Verify v4.0 Master Cable Catalog (380+ SKUs), zero NaN, strict SI geometry
    res_all = client.get("/api/catalog/cables")
    assert res_all.status_code == 200
    payload = res_all.json()
    assert payload["total"] >= 380
    cables = payload["cables"]
    ids = [c["id"] for c in cables]
    assert len(ids) == len(set(ids)), "Duplicate cable IDs detected"
    for c in cables:
        assert c["r_i_mm"] > c["r_c_mm"] > 0
        assert c["d_outer_mm"] > 2.0 * c["r_i_mm"]
        assert c["R20_ohm_km"] > 0 and c["C_uF_km"] > 0 and c["I_amp_A"] > 0
        for k, v in c.items():
            if isinstance(v, float):
                assert math.isfinite(v), f"Non-finite {k} in {c['id']}"

    # 2. Verify v4.0 smart query filtering (environment, voltage_class, u_n_kV, sheath_code, manufacturer, area_mm2, q)
    r_cas110 = client.get("/api/catalog/cables?environment=onshore&u_n_kV=110&sheath_code=CAS&manufacturer=LS%20VINA").json()
    assert r_cas110["filtered"] == 11
    assert sorted(int(c["section_mm2"]) for c in r_cas110["cables"]) == [240, 300, 400, 500, 630, 800, 1000, 1200, 1600, 2000, 2500]

    r_sub_hv = client.get("/api/v1/catalog/cables?environment=submarine&voltage_class=HV").json()
    assert r_sub_hv["filtered"] >= 20
    assert all(c["environment"] == "submarine" and c["voltage_class"] == "HV" for c in r_sub_hv["cables"])

    r_lsvina_lead = client.get("/api/catalog/cables?manufacturer=LS%20VINA&sheath_code=LEAD").json()
    assert r_lsvina_lead["filtered"] >= 50
    assert all(c["sheath_code"] == "LEAD" for c in r_lsvina_lead["cables"])

    r_lsvina_cws = client.get("/api/catalog/cables?manufacturer=LS%20VINA&sheath_code=CWS").json()
    assert r_lsvina_cws["filtered"] >= 50

    r_lsvina_sas = client.get("/api/catalog/cables?manufacturer=LS%20VINA&sheath_code=SAS").json()
    assert r_lsvina_sas["filtered"] >= 50

    r_lv = client.get("/api/catalog/cables?voltage_class=LV").json()
    assert r_lv["filtered"] >= 25

    r_area = client.get("/api/catalog/cables?area_mm2=630&u_n_kV=110").json()
    assert r_area["filtered"] >= 5

    # 3. Verify Derating Factors API (both /api/catalog/derating-factors and /api/v1 alias)
    r_df = client.get("/api/catalog/derating-factors")
    assert r_df.status_code == 200
    df = r_df.json()
    assert "ambient_air_temp_factor" in df and "soil_thermal_resistivity_factor" in df
    assert df["soil_thermal_resistivity_factor"]["1.0"] == 1.0
    assert client.get("/api/v1/catalog/derating-factors").status_code == 200

    # 4. End-to-end calculation checks across WB01..WB07 using representative v4.0 SKUs
    by_id = {c["id"]: c for c in cables}
    sample_ids = [
        "LSVINA_110KV_CAS_1X630",
        "LSVINA_110KV_SAS_1X630",
        "LSVINA_110KV_LEAD_1X630",
        "LSVINA_110KV_CWS_1X630",
        "ZTT_35KV_SUB_LEAD_3X300",
        "ZTT_66KV_SUB_CWS_3X400",
        "ZTT_110KV_SUB_LEAD_1X630",
        "LSCNS_30KV_SUB_LEAD_3X300",
        "ABBNKT_132KV_SUB_LEAD_3X630",
        "IEC60502_LV_06_1KV_4X240",
    ]
    for cid in sample_ids:
        assert cid in by_id, f"Missing expected v4.0 master SKU {cid}"
        c = by_id[cid]

        # WB01
        d1 = client.get("/api/v1/defaults/WB01").json()["defaults"]
        d1.update({"Un_kV": c["Un_kV"], "conductor_material": c["conductor_material"], "section_mm2": c["section_mm2"], "r_c_mm": c["r_c_mm"], "r_i_mm": c["r_i_mm"], "r_screen_mm": c["sheath_r_mean_mm"], "R20_ohm_km": c["R20_ohm_km"], "C_override_uF_km": c["C_uF_km"]})
        r1 = client.post("/api/v1/calc/WB01", json=d1)
        assert r1.status_code == 200, f"WB01 failed for {cid}: {r1.text}"

        # WB02
        d2 = client.get("/api/v1/defaults/WB02").json()["defaults"]
        d2.update({"Un_kV": c["Un_kV"], "conductor_material": c["conductor_material"], "section_mm2": c["section_mm2"], "r_c_mm": c["r_c_mm"], "r_i_mm": c["r_i_mm"], "d_outer_mm": c["d_outer_mm"], "R20_ohm_km": c["R20_ohm_km"], "C_uF_km": c["C_uF_km"], "tan_d": c["tan_d"], "I_load_A": round(c["I_amp_A"] * 0.8, 1)})
        r2 = client.post("/api/v1/calc/WB02", json=d2)
        assert r2.status_code == 200, f"WB02 failed for {cid}: {r2.text}"

        # WB03
        d3 = client.get("/api/v1/defaults/WB03").json()["defaults"]
        d3.update({"conductor_material": c["conductor_material"], "S_cond_mm2": c["section_mm2"], "sheath_type": c["sheath_type"], "sheath_material": c["sheath_material"], "S_sheath_mm2": c["sheath_section_mm2"], "delta_sheath_mm": c["sheath_thickness_mm"], "S_armour_mm2": c["armour_section_mm2"], "share_mode": "resistive_G" if c["armour_section_mm2"] > 0 else "none"})
        r3 = client.post("/api/v1/calc/WB03", json=d3)
        assert r3.status_code == 200, f"WB03 failed for {cid}: {r3.text}"
        assert r3.json()["outputs"]["I_AD_cond_kA"] > 0

        # WB04 (skip LV where HV sheath voltage limit isn't applicable)
        if c["Un_kV"] >= 20.0:
            d4 = client.get("/api/v1/defaults/WB04").json()["defaults"]
            d4.update({"Un_kV": c["Un_kV"], "I_load_A": round(c["I_amp_A"] * 0.8, 1), "r_sheath_mean_mm": c["sheath_r_mean_mm"], "S_phase_mm": max(c["d_outer_mm"] * 1.15, c["sheath_r_mean_mm"] * 2.15)})
            r4 = client.post("/api/v1/calc/WB04", json=d4)
            assert r4.status_code == 200, f"WB04 failed for {cid}: {r4.text}"

        # WB06 & WB07
        if cid in ("LSVINA_110KV_CAS_1X630", "ZTT_35KV_SUB_LEAD_3X300"):
            d6 = client.get("/api/v1/defaults/WB06").json()["defaults"]
            d6["branches"][0].update({"catalog_id": c["id"], "R20_ohm_km": c["R20_ohm_km"], "X_ohm_km": c["X_ohm_km"], "C0_uF_km": c["C_uF_km"], "I_amp_A": c["I_amp_A"]})
            assert client.post("/api/v1/calc/WB06", json=d6).status_code == 200
            d7 = client.get("/api/v1/defaults/WB07").json()["defaults"]
            b_ms = round(2 * math.pi * 50 * c["C_uF_km"] * 1e-3, 4)
            d7["segments"][0].update({"catalog_id": c["id"], "B_mS_km": b_ms, "X_ohm_km": c["X_ohm_km"]})
            assert client.post("/api/v1/calc/WB07", json=d7).status_code == 200


def test_wb06_v41_multi_feeder_sld_and_auto_detect_meters_guard():
    """Verifies WB06 /api/v1/calc/WB06 Case A (5 submarine rows in meters under km mode -> auto-guard) & Case B (TS1..TS5)."""
    # Case A: User accidentally enters meters (7974, 874, 1843, 355, 5716) while length_unit='km'
    payload_a = {
        "Un_kV": 35.0,
        "cosphi_default": 1.0,
        "length_unit": "km",
        "auto_detect_meters": True,
        "T_op_cable_C": 90.0,
        "neutral_mode": "isolated",
        "branches": [
            {"branch_id": "2-bờ", "from_node": "WTG2", "to_node": "cáp bờ", "line_type": "submarine", "cable_name": "ZTT 26/35kV 3x300", "material": "Cu", "length_km": 7974, "R20_ohm_km": 0.0601, "X_ohm_km": 0.118, "C0_uF_km": 0.22, "I_amp_A": 585, "P_gen_MW": 8.5, "Q_gen_MVAr": 0.0},
            {"branch_id": "7-2", "from_node": "WTG7", "to_node": "WTG2", "line_type": "submarine", "cable_name": "ZTT 26/35kV 3x95", "material": "Cu", "length_km": 874, "R20_ohm_km": 0.193, "X_ohm_km": 0.138, "C0_uF_km": 0.15, "I_amp_A": 315, "P_gen_MW": 8.5, "Q_gen_MVAr": 0.0},
            {"branch_id": "1-2", "from_node": "WTG1", "to_node": "WTG2", "line_type": "submarine", "cable_name": "ZTT 26/35kV 3x95", "material": "Cu", "length_km": 1843, "R20_ohm_km": 0.193, "X_ohm_km": 0.138, "C0_uF_km": 0.15, "I_amp_A": 315, "P_gen_MW": 8.5, "Q_gen_MVAr": 0.0},
            {"branch_id": "5-bờ", "from_node": "WTG5", "to_node": "cáp bờ", "line_type": "submarine", "cable_name": "ZTT 26/35kV 3x630", "material": "Cu", "length_km": 355, "R20_ohm_km": 0.0283, "X_ohm_km": 0.105, "C0_uF_km": 0.295, "I_amp_A": 840, "P_gen_MW": 8.5, "Q_gen_MVAr": 0.0},
            {"branch_id": "4-5", "from_node": "WTG4", "to_node": "WTG5", "line_type": "submarine", "cable_name": "ZTT 26/35kV 3x300", "material": "Cu", "length_km": 5716, "R20_ohm_km": 0.0601, "X_ohm_km": 0.118, "C0_uF_km": 0.22, "I_amp_A": 585, "P_gen_MW": 8.5, "Q_gen_MVAr": 0.0},
        ],
    }
    ra = client.post("/api/v1/calc/WB06", json=payload_a)
    assert ra.status_code == 200, ra.text
    ba = ra.json()
    oa = ba["outputs"]
    assert oa["converged"] is True
    assert len(oa["branches"]) == 5
    assert len(oa["sld_data"]["feeders"]) == 2
    assert 50.0 < oa["Ic_total_A"] < 80.0
    assert oa["max_v_dev_pct"] < 15.0
    assert oa["loss_pct"] < 5.0
    assert any("tự động quy đổi từ mét" in w for w in ba["warnings"])

    # Case B: Exact Feeder TS1..TS5 -> TBA (OHL 35 kV, cosphi=0.95)
    payload_b = {
        "Un_kV": 35.0,
        "cosphi_default": 0.95,
        "length_unit": "km",
        "T_op_ohl_C": 20.0,
        "neutral_mode": "petersen",
        "branches": [
            {"branch_id": "1", "from_node": "TS1", "to_node": "TS2", "line_type": "ohl", "cable_name": "ACSR-120/19", "material": "Al", "length_km": 0.430, "R20_ohm_km": 0.244, "X_ohm_km": 0.365, "C0_uF_km": 0.0, "I_amp_A": 380, "P_gen_MW": 6.25, "Q_gen_MVAr": 0.0},
            {"branch_id": "2", "from_node": "TS2", "to_node": "TS3", "line_type": "ohl", "cable_name": "ACSR-120/19", "material": "Al", "length_km": 0.925, "R20_ohm_km": 0.244, "X_ohm_km": 0.365, "C0_uF_km": 0.0, "I_amp_A": 380, "P_gen_MW": 6.25, "Q_gen_MVAr": 0.0},
            {"branch_id": "3", "from_node": "TS3", "to_node": "TS4", "line_type": "ohl", "cable_name": "ACSR-185/29", "material": "Al", "length_km": 0.433, "R20_ohm_km": 0.162, "X_ohm_km": 0.351, "C0_uF_km": 0.0, "I_amp_A": 510, "P_gen_MW": 6.25, "Q_gen_MVAr": 0.0},
            {"branch_id": "4", "from_node": "TS4", "to_node": "TS5", "line_type": "ohl", "cable_name": "ACSR-240/39", "material": "Al", "length_km": 1.135, "R20_ohm_km": 0.120, "X_ohm_km": 0.340, "C0_uF_km": 0.0, "I_amp_A": 610, "P_gen_MW": 6.25, "Q_gen_MVAr": 0.0},
            {"branch_id": "5", "from_node": "TS5", "to_node": "TBA", "line_type": "ohl", "cable_name": "ACSR-300/39", "material": "Al", "length_km": 1.313, "R20_ohm_km": 0.098, "X_ohm_km": 0.333, "C0_uF_km": 0.0, "I_amp_A": 710, "P_gen_MW": 6.25, "Q_gen_MVAr": 0.0},
        ],
    }
    rb = client.post("/api/v1/calc/WB06", json=payload_b)
    assert rb.status_code == 200, rb.text
    ob = rb.json()["outputs"]
    assert ob["converged"] is True
    assert len(ob["sld_data"]["feeders"]) == 1
    assert len(ob["sld_data"]["feeders"][0]["nodes"]) == 5
    f_tot = ob["sld_data"]["feeders"][0]["totals"]
    assert 1.5 < f_tot["sum_du_pct"] < 2.2
    assert 200.0 < f_tot["sum_dp_kw"] < 280.0
    assert 600.0 < f_tot["sum_dq_kvar"] < 750.0


def test_pdf_report_engine_v50_api_onshore_nearshore_offshore():
    """Verifies PDF Report Engine v5.0 endpoints (/modules, /preview, /download) across Onshore/Nearshore/Offshore & Unicode doc_code."""
    r_mod = client.get("/api/reports/pdf/modules")
    assert r_mod.status_code == 200
    mod_data = r_mod.json()
    assert mod_data["version"] == "5.0"
    assert len(mod_data["modules"]) == 9

    for env, u_kv, mods in [
        ("ONSHORE", 35.0, ["PL01_CABLE_SELECTION", "PL02_CABLE_SHORT_CIRCUIT", "PL03_VOLTAGE_DROP_LOSS", "PL04_WTG_EARTHING", "PL05_OHL_AMPACITY", "PL06_GSW_SHORT_CIRCUIT", "PL07_SAG_TENSION", "PL08_INSULATOR_HARDWARE", "PL09_OHL_TOWER_EARTHING"]),
        ("NEARSHORE", 35.0, ["PL01_CABLE_SELECTION", "PL02_CABLE_SHORT_CIRCUIT", "PL03_VOLTAGE_DROP_LOSS", "PL04_WTG_EARTHING"]),
        ("OFFSHORE", 66.0, ["PL01_CABLE_SELECTION", "PL02_CABLE_SHORT_CIRCUIT", "PL04_WTG_EARTHING"]),
    ]:
        payload = {
            "meta": {
                "project_name": f"DỰ ÁN ĐIỆN GIÓ {env} MẪU",
                "owner_name": "CHỦ ĐẦU TƯ MẪU",
                "stage": "BCNCKT",
                "environment": env,
                "voltage_kv": u_kv,
                "doc_code": "PLTT-ĐIỆN-01",
            },
            "selected_modules": mods,
        }
        rp = client.post("/api/reports/pdf/preview", json=payload)
        assert rp.status_code == 200, f"Preview failed for {env}: {rp.text}"
        assert "PHỤ LỤC PL-01" in rp.text and "PHỤ LỤC PL-04" in rp.text
        assert "NaN" not in rp.text
        if env == "OFFSHORE":
            assert "J-Tube" in rp.text
            assert "PHỤ LỤC PL-07" not in rp.text

        rd = client.post("/api/reports/pdf/download", json=payload)
        assert rd.status_code == 200, f"Download failed for {env}: {rd.text}"
        ct = rd.headers.get("content-type", "")
        assert ("application/pdf" in ct) or ("text/html" in ct and rd.headers.get("x-pdf-fallback") == "browser-print")
