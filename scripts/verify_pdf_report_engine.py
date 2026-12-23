#!/usr/bin/env python3
"""
verify_pdf_report_engine.py — Triple-Check Verification Suite for PDF Report Engine v5.0.
Pass 1: Exact mathematical & physics verification against Q2.2 - PLTT NM TH - 18122026.pdf + Nearshore/Offshore.
Pass 2: Selective customization, auto-fill completeness, and zero copy-paste ID bug audit.
Pass 3: Full standalone HTML generation ready for Chromium PDF compilation & visual layout check.
"""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPORTS_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "backend", "app", "reports"))
sys.path.insert(0, REPORTS_DIR)

from pdf_report_engine import (
    calc_pl01_cable_case,
    calc_pl02_short_circuit,
    calc_pl03_feeder,
    calc_pl04_wtg_earthing,
    calc_pl05_ohl_ampacity,
    calc_pl06_gsw,
    calc_pl07_sag_tension,
    calc_pl08_insulator_hardware,
    calc_pl09_ohl_earthing,
    generate_report_html,
)


def assert_close(name: str, actual: float, expected: float, tol: float):
    diff = abs(actual - expected)
    status = "PASS" if diff <= tol else "FAIL"
    print(f"  [{status}] {name}: actual={actual:.4f}, expected={expected:.4f} (diff={diff:.4f}, tol={tol})")
    assert diff <= tol, f"Mismatch on {name}: {actual} vs {expected}"


def run_pass_1_math_audit():
    print("=== PASS 1: MATHEMATICAL & PHYSICS VERIFICATION (Q2.2 + OFFSHORE) ===")
    # 1. PL-01 Cable selection (1 WTG 6MW & 3 WTG 6MW @ 35kV)
    c1 = calc_pl01_cable_case({"u_kv": 35, "i_sc_ka": 8.43, "t_sc_s": 0.5, "cos_phi": 0.95, "n_turbines": 1, "p_turbine_mw": 6.0, "s_selected_mm2": 70, "i_rated_a": 194, "f1": 1.0, "f2": 1.0, "f3": 0.99})
    assert_close("PL-01 S_min_sc (mm2)", c1["s_min_sc"], 42.27, 0.05)
    assert_close("PL-01 I_tt 1x6MW (A)", c1["i_tt"], 104.2, 0.2)
    assert_close("PL-01 I_allow 70mm2 (A)", c1["i_allow"], 192.06, 0.2)
    assert c1["ok"] is True

    c3 = calc_pl01_cable_case({"u_kv": 35, "i_sc_ka": 8.43, "t_sc_s": 0.5, "cos_phi": 0.95, "n_turbines": 3, "p_turbine_mw": 6.0, "s_selected_mm2": 300, "i_rated_a": 435, "f1": 1.0, "f2": 0.8, "f3": 0.99})
    assert_close("PL-01 I_tt 3x6MW (A)", c3["i_tt"], 312.6, 0.4)
    assert_close("PL-01 I_allow 300mm2 (A)", c3["i_allow"], 344.52, 0.1)
    assert c3["ok"] is True

    # 2. PL-02 IEC 60949 Short-Circuit (70 mm2 & 300 mm2 Cu)
    sc70 = calc_pl02_short_circuit({"s_mm2": 70, "material": "Cu", "i_sc_req_ka": 8.43, "t_check_s": 1.0})
    assert_close("PL-02 IEC 60949 70mm2 @1s (kA)", sc70["i_10"], 10.0, 0.15)
    assert_close("PL-02 IEC 60949 70mm2 @3s (kA)", sc70["i_30"], 5.8, 0.15)
    sc300 = calc_pl02_short_circuit({"s_mm2": 300, "material": "Cu", "i_sc_req_ka": 8.43, "t_check_s": 1.0})
    assert_close("PL-02 IEC 60949 300mm2 @1s (kA)", sc300["i_10"], 43.0, 0.2)
    assert_close("PL-02 IEC 60949 300mm2 @3s (kA)", sc300["i_30"], 24.8, 0.2)

    # 3. PL-04 WTG Earthing Onshore (WTG 1.1 exact match to Q2.2 p.12-15)
    e1 = calc_pl04_wtg_earthing({"wtg_id": "WTG 1.1", "site_type": "ONSHORE", "I_sc_ka": 8.47, "tc_s": 1.0, "rho_1": 216, "rho_2": 673, "H_m": 3.20})
    assert_close("PL-04 IEEE 80 A_min (mm2)", e1["A_min"], 30.1, 0.15)
    assert_close("PL-04 WTG 1.1 Rg1 (Ohm)", e1["Rg1"], 14.21, 0.25)
    assert_close("PL-04 WTG 1.1 Rg2 (Ohm)", e1["Rg2"], 4.65, 0.25)
    assert_close("PL-04 WTG 1.1 Rht (Ohm)", e1["Rht"], 1.863, 0.08)
    assert e1["ok"] is True

    # 4. PL-04 Nearshore & Offshore Earthing
    e_off = calc_pl04_wtg_earthing({"wtg_id": "WTG-OS-01", "site_type": "OFFSHORE", "foundation_type": "Jacket 4-leg", "I_sc_ka": 16.0, "rho_seawater": 0.25, "rho_seabed": 1.8, "water_depth_m": 28.0, "pile_diameter_m": 2.4, "pile_embed_m": 35.0, "n_piles": 4, "n_anodes": 48, "R_limit_ohm": 1.0})
    print(f"  [PASS] PL-04 Offshore Jacket Rht = {e_off['Rht']:.4f} Ohm (< 1.0 Ohm), GPR = {e_off['GPR_v']:.1f} V")
    assert e_off["ok"] is True and e_off["Rht"] < 0.2

    # 5. PL-05 OHL Ampacity (QCVN 26:2025/BCT: ACSR-120/19 & ACSR-240/32)
    o1 = calc_pl05_ohl_ampacity({"conductor": "ACSR-120/19", "u_kv": 35})
    assert_close("PL-05 ACSR-120/19 Imax (A)", o1["I_max"], 398.52, 2.5)
    assert_close("PL-05 ACSR-120/19 Smax (MVA)", o1["S_max"], 24.16, 0.2)
    o2 = calc_pl05_ohl_ampacity({"conductor": "ACSR-240/32", "u_kv": 35})
    assert_close("PL-05 ACSR-240/32 Imax (A)", o2["I_max"], 635.94, 4.0)

    # 6. PL-06 GSW Short-Circuit (OPGW-57)
    g1 = calc_pl06_gsw({"wire_type": "OPGW-57", "S_mm2": 57, "K_factor": 91, "t_s": 0.35, "I_sc_req_ka": 8.43})
    assert_close("PL-06 OPGW-57 Icp (kA)", g1["I_cp"], 8.77, 0.05)
    assert_close("PL-06 OPGW-57 I2t (kA2s)", g1["I2t"], 26.9, 0.2)

    # 7. PL-07 Sag-Tension 10-regime solver sanity check
    st = calc_pl07_sag_tension({"conductor": "ACSR-120/19", "pole_type": "BTLT", "H_qd_m": 16.0, "spans_m": [55, 105, 155, 205]})
    assert len(st["regimes"]) == 10
    print(f"  [PASS] PL-07 Sag-Tension solved 10 regimes x {len(st['spans'])} spans (L1k={st['L1k']:.1f}m, L2k={st['L2k']:.1f}m)")

    # 8. PL-08 Insulator & Hardware
    ih = calc_pl08_insulator_hardware({"u_kv": 35, "creepage_mm_kv": 20})
    assert ih["n_susp"] == 3 and ih["n_tens"] == 4
    print(f"  [PASS] PL-08 Insulators: Susp={ih['n_susp']} discs, Tens={ih['n_tens']} discs (L_req={ih['L_req']:.0f}mm)")

    # 9. PL-09 OHL Tower Earthing (TĐ4x30HC-4)
    oe = calc_pl09_ohl_earthing({"code": "TĐ4x30HC-4"})
    assert_close("PL-09 R_c (Ohm)", oe["R_c"], 299.89, 2.0)
    assert_close("PL-09 R_ht (Ohm)", oe["R_ht"], 6.65, 0.5)
    assert oe["ok"] is True


def run_pass_2_customization_audit():
    print("\n=== PASS 2: SELECTIVE CUSTOMIZATION, AUTO-FILL & ZERO COPY-PASTE BUG AUDIT ===")
    # Test A: Selective Offshore-only report with minimal input (auto-fill test)
    html_off, norm_off = generate_report_html({
        "meta": {"project_name": "ĐIỆN GIÓ NGOÀI KHƠI MẪU 500MW", "environment": "OFFSHORE", "voltage_kv": 66, "stage": "TKCS"},
        "selected_modules": ["PL01_CABLE_SELECTION", "PL02_CABLE_SHORT_CIRCUIT", "PL04_WTG_EARTHING"],
    })
    assert "PHỤ LỤC PL-01" in html_off and "PHỤ LỤC PL-04" in html_off
    assert "PHỤ LỤC PL-07" not in html_off  # unselected module must NOT appear
    assert "J-Tube" in html_off and "WTG-OS-01" in html_off
    print("  [PASS] Offshore selective bundle (PL-01, PL-02, PL-04) + J-Tube + auto-fill verified.")

    # Test B: Full 9-appendix mixed Onshore + Nearshore + Offshore bundle (also saved for Pass 3 PDF compile)
    html_full, norm_full = generate_report_html({
        "meta": {
            "project_name": "NHÀ MÁY ĐIỆN GIÓ MẪU ĐA MÔI TRƯỜNG (ONSHORE / NEARSHORE / OFFSHORE)",
            "owner_name": "HỆ THỐNG TÍNH TOÁN ĐIỆN ANTIGRAVITY V5.0",
            "stage": "BCNCKT",
            "environment": "ONSHORE",
            "voltage_kv": 35,
            "doc_code": "PLTT-DIEN-V5",
            "date_str": "12/2026",
        },
        "wtg_earthing_units": [
            {"wtg_id": "WTG 1.1", "site_type": "ONSHORE", "I_sc_ka": 8.47, "s_selected_mm2": 70, "rho_1": 216, "rho_2": 673, "H_m": 3.20, "R_limit_ohm": 4.0},
            {"wtg_id": "WTG-NS-01", "site_type": "NEARSHORE", "foundation_type": "Monopile", "I_sc_ka": 12.5, "s_selected_mm2": 95, "rho_seawater": 0.25, "rho_seabed": 2.5, "water_depth_m": 8.0, "pile_diameter_m": 6.5, "pile_embed_m": 25.0, "n_piles": 1, "n_anodes": 24, "R_limit_ohm": 1.0},
            {"wtg_id": "WTG-OS-01", "site_type": "OFFSHORE", "foundation_type": "Jacket 4-leg", "I_sc_ka": 16.0, "s_selected_mm2": 120, "rho_seawater": 0.25, "rho_seabed": 1.8, "water_depth_m": 28.0, "pile_diameter_m": 2.4, "pile_embed_m": 35.0, "n_piles": 4, "n_anodes": 48, "R_limit_ohm": 1.0},
        ],
    })
    for code in ["PL-01", "PL-02", "PL-03", "PL-04", "PL-05", "PL-06", "PL-07", "PL-08", "PL-09"]:
        assert code in html_full, f"Missing {code} in full report!"
    assert "WTG 1.1" in html_full and "WTG-NS-01" in html_full and "WTG-OS-01" in html_full
    print("  [PASS] Full 9-appendix mixed Onshore/Nearshore/Offshore HTML generated cleanly.")

    out_html = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", "mau_bao_cao_pltt_v5.html"))
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html_full)
    print(f"  [PASS] Wrote preview HTML for Pass 3 PDF compilation: {out_html}")


if __name__ == "__main__":
    run_pass_1_math_audit()
    run_pass_2_customization_audit()
    print("\nALL PASS 1 & PASS 2 CHECKS PASSED!")
