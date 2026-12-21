"""
Double-Check Verification Suite v3.0 (Layers 1, 2, 3, 5 of SPEC_V3.md Section 5).
"""
from __future__ import annotations

import json
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.dag_resolver import get_downstream_modules, get_impacted_by_context_fields, validate_acyclic

client = TestClient(app)


@pytest.mark.parametrize(
    "wb_id,bad_payload",
    [
        ("WB01", {"L_km": -5.0}),
        ("WB01", {"r_c_mm": 60.0, "r_i_mm": 50.0}),
        ("WB02", {"Un_kV": 0.0}),
        ("WB02", {"T_amb_C": 95.0, "T_max_C": 90.0}),
        ("WB03", {"t_fault_s": 0.0}),
        ("WB03", {"S_cond_mm2": -100.0}),
        ("WB03", {"theta_i_cond_C": 260.0, "theta_f_cond_C": 250.0}),
        ("WB04", {"S_phase_mm": 50.0, "r_sheath_mean_mm": 61.5}),
        ("WB07", {"segments": [{"segment_id": "BAD", "segment_type": "cable", "catalog_id": "ACSR_240_32", "length_km": 5.0, "B_mS_km": 0.03496, "X_ohm_km": 0.35, "P_downstream_MW": 10.0}]}),
    ],
)
def test_layer1_pydantic_422_vietnamese(wb_id: str, bad_payload: dict):
    resp = client.post(f"/api/v1/calc/{wb_id}", json=bad_payload)
    assert resp.status_code == 422
    msg = resp.json()["details"][0]["message"]
    assert any(ord(ch) > 127 for ch in msg)


def test_layer2_edge_cases_zero_500_zero_nan():
    for wb_id, overrides in [
        ("WB02", {"I_load_A": 0.0}),
        ("WB03", {"Isc_3p_kA": 0.0, "Isc_earth_kA": 0.0, "i_peak_kA": 0.0}),
        ("WB03", {"S_cond_mm2": 10.0, "t_fault_s": 2.5}),
        ("WB04", {"L_sec_km": 5.0, "I_load_A": 0.0, "Isc_1p_kA": 0.0}),
        ("WB05", {"Isc_3p_kA": 0.0, "L_line_km": 0.0}),
        ("WB06", {"power_scale": 0.0}),
        ("WB08", {"I_fault_kA": 0.0}),
        ("WB09", {"I_load_A": 0.0, "Isc_1p_kA": 0.0}),
        ("WB10", {"dppa_price_USD_MWh": 1.0, "opex_pct_capex": 12.0}),
    ]:
        r = client.post(f"/api/v1/calc/{wb_id}", json=overrides)
        assert r.status_code == 200
        json.dumps(r.json(), allow_nan=False)

    r10 = client.post("/api/v1/calc/WB10", json={"dppa_price_USD_MWh": 1.0, "opex_pct_capex": 12.0}).json()
    assert r10["outputs"]["project_firr_pct"] is None
    assert any("Không hoàn vốn" in w for w in r10["warnings"])


@pytest.mark.parametrize(
    "scenario_id,wb_id,fault_payload",
    [
        ("TH01_WB02_Overload", "WB02", {"I_load_A": 2500.0, "rho_T_K_m_W": 2.0}),
        ("TH02_WB03_CuScreen35_8.47kA", "WB03", {"sheath_type": "wire_5_3", "sheath_material": "Cu", "S_sheath_mm2": 35.0, "theta_i_sheath_C": 80.0, "theta_f_sheath_C": 200.0, "Isc_earth_kA": 8.47, "t_fault_s": 1.0, "share_mode": "none"}),
        ("TH03_WB03_CleatOverforce", "WB03", {"i_peak_kA": 120.0, "S_phase_m": 0.08, "cleat_rating_kN": 10.0}),
        ("TH04_WB04_LongSectionSheathV", "WB04", {"L_sec_km": 1.5, "I_load_A": 1500.0}),
        ("TH05_WB05_TRV_Branch3_Fail", "WB05", {"trv_uc_actual_kV": 1200.0, "Isc_3p_kA": 40.0, "CB_Isc_rated_kA": 50.0}),
        ("TH06_WB05_HighXR_DC_Tau", "WB05", {"XR_source": "psse_custom", "X_R_ratio": 35.0}),
        ("TH07_WB05_CoronaFail", "WB05", {"U_cor_kV": 550.0, "n_bundle": 2, "d_cond_mm": 21.6}),
        ("TH08_WB06_Isolated35kV_Ic", "WB06", {"neutral_mode": "isolated", "phase2_extra_Ic_A": 5.0}),
        ("TH09_WB07_InsufficientSVG", "WB07", {"svg_installed_MVAr": 5.0}),
        ("TH10_WB10_LowTariffUnviable", "WB10", {"dppa_price_USD_MWh": 35.0}),
        ("TH11_WB09_OPGW57_0.5s", "WB09", {"opgw_id": "OPGW-57", "Isc_1p_kA": 8.5, "t_opgw_s": 0.5, "k_p_split": 1.0}),
        ("TH12_WB08_TB1_1.0s_HighFault", "WB08", {"turbine_id": "TB1", "I_fault_kA": 8.47, "t_s_s": 1.0, "S_f": 0.85, "D_spacing_m": 5.5}),
    ],
)
def test_layer3_12_fault_scenarios(scenario_id: str, wb_id: str, fault_payload: dict):
    body = client.post(f"/api/v1/calc/{wb_id}", json=fault_payload).json()
    assert body["overall_status"] == "FAIL", f"{scenario_id} expected FAIL"
    assert len(body["remediations"]) == 3


def test_layer5_dag_acyclic_and_impact():
    ok, topo = validate_acyclic()
    assert ok and len(topo) == 10
    imp = get_impacted_by_context_fields(["Isc_1p_kA"])
    assert {"M03", "M04", "M05", "M08"}.issubset(set(imp["recalc_order"]))
    assert "M07" in get_downstream_modules("WB06")
    assert "M10" in get_downstream_modules("WB06")
