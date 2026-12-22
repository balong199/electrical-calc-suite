#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.engines.wb06_feeder_bfs import solve_wb06_network

# CASE A: Exact 5 submarine rows from user screenshot image_6983c5.jpg (lengths entered in meters!)
case_a_segs = [
    {"code": "2-bờ", "from_node": "WTG2", "to_node": "cáp bờ", "route_type": "submarine", "cable_name": "ZTT 26/35kV 3x300", "material": "Cu", "length": 7974, "r20_ohm_km": 0.0601, "x_ohm_km": 0.118, "c0_uF_km": 0.22, "i_cp_A": 585, "p_gen_mw": 8.5},
    {"code": "7-2",  "from_node": "WTG7", "to_node": "WTG2",   "route_type": "submarine", "cable_name": "ZTT 26/35kV 3x95",  "material": "Cu", "length": 874,  "r20_ohm_km": 0.193,  "x_ohm_km": 0.138, "c0_uF_km": 0.15, "i_cp_A": 315, "p_gen_mw": 8.5},
    {"code": "1-2",  "from_node": "WTG1", "to_node": "WTG2",   "route_type": "submarine", "cable_name": "ZTT 26/35kV 3x95",  "material": "Cu", "length": 1843, "r20_ohm_km": 0.193,  "x_ohm_km": 0.138, "c0_uF_km": 0.15, "i_cp_A": 315, "p_gen_mw": 8.5},
    {"code": "5-bờ", "from_node": "WTG5", "to_node": "cáp bờ", "route_type": "submarine", "cable_name": "ZTT 26/35kV 3x630", "material": "Cu", "length": 355,  "r20_ohm_km": 0.0283, "x_ohm_km": 0.105, "c0_uF_km": 0.295,"i_cp_A": 840, "p_gen_mw": 8.5},
    {"code": "4-5",  "from_node": "WTG4", "to_node": "WTG5",   "route_type": "submarine", "cable_name": "ZTT 26/35kV 3x300", "material": "Cu", "length": 5716, "r20_ohm_km": 0.0601, "x_ohm_km": 0.118, "c0_uF_km": 0.22, "i_cp_A": 585, "p_gen_mw": 8.5},
]
res_a = solve_wb06_network(case_a_segs, u_n_kv=35.0, cosphi_default=1.0, temp_c=90.0, length_unit="km", auto_detect_meters=True)
assert res_a["converged"], "Case A failed to converge!"
assert res_a["summary"]["segment_count"] == 5, f"Expected 5 segments rendered, got {res_a['summary']['segment_count']}"
assert res_a["summary"]["feeder_count"] == 2, f"Expected 2 feeders (WTG2->cáp bờ & WTG5->cáp bờ), got {res_a['summary']['feeder_count']}"
assert res_a["summary"]["max_du_pct"] < 15.0, f"Case A voltage drop exploded: {res_a['summary']['max_du_pct']}"
assert 50.0 < res_a["summary"]["total_ic_A"] < 80.0, f"Case A Ic out of physical range: {res_a['summary']['total_ic_A']}"
print(f"[CASE A PASS] 5/5 segments, 2 feeders, max_dU={res_a['summary']['max_du_pct']}%, dP={res_a['summary']['total_dp_kw']}kW ({res_a['summary']['total_dp_pct']}%), Ic={res_a['summary']['total_ic_A']}A")

# CASE B: Exact Feeder 1 (TS1..TS5) from user Excel screenshot image_698479.png
# 6.25 MW/WTG, cosphi=0.95, 35 kV, ACSR-120/19 (R=0.244, X=0.365), ACSR-185/29 (R=0.162, X=0.351), ACSR-240/39 (R=0.120, X=0.340), ACSR-300/39 (R=0.098, X=0.333)
case_b_segs = [
    {"code": "1", "from_node": "TS1", "to_node": "TS2", "route_type": "overhead_line", "cable_name": "ACSR-120/19", "material": "Al", "length": 0.430, "r20_ohm_km": 0.244, "x_ohm_km": 0.365, "c0_uF_km": 0.0, "i_cp_A": 380, "p_gen_mw": 6.25},
    {"code": "2", "from_node": "TS2", "to_node": "TS3", "route_type": "overhead_line", "cable_name": "ACSR-120/19", "material": "Al", "length": 0.925, "r20_ohm_km": 0.244, "x_ohm_km": 0.365, "c0_uF_km": 0.0, "i_cp_A": 380, "p_gen_mw": 6.25},
    {"code": "3", "from_node": "TS3", "to_node": "TS4", "route_type": "overhead_line", "cable_name": "ACSR-185/29", "material": "Al", "length": 0.433, "r20_ohm_km": 0.162, "x_ohm_km": 0.351, "c0_uF_km": 0.0, "i_cp_A": 510, "p_gen_mw": 6.25},
    {"code": "4", "from_node": "TS4", "to_node": "TS5", "route_type": "overhead_line", "cable_name": "ACSR-240/39", "material": "Al", "length": 1.135, "r20_ohm_km": 0.120, "x_ohm_km": 0.340, "c0_uF_km": 0.0, "i_cp_A": 610, "p_gen_mw": 6.25},
    {"code": "5", "from_node": "TS5", "to_node": "TBA", "route_type": "overhead_line", "cable_name": "ACSR-300/39", "material": "Al", "length": 1.313, "r20_ohm_km": 0.098, "x_ohm_km": 0.333, "c0_uF_km": 0.0, "i_cp_A": 710, "p_gen_mw": 6.25},
]
res_b = solve_wb06_network(case_b_segs, u_n_kv=35.0, cosphi_default=0.95, temp_c=20.0, length_unit="km")
assert res_b["converged"], "Case B failed to converge!"
assert res_b["summary"]["segment_count"] == 5 and res_b["summary"]["feeder_count"] == 1
f1_tot = res_b["feeders"][0]["totals"]
print(f"[CASE B PASS] Feeder TS1..TS5 -> TBA: Sum_dU={f1_tot['sum_du_pct']}%, Sum_dP={f1_tot['sum_dp_kw']}kW, Sum_dQ={f1_tot['sum_dq_kvar']}kVAr")
print("ALL WB06 SLD + BFS TESTS PASSED (0 ERRORS).")
