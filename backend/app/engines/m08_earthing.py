"""
WB08 / M08 — Substation & Wind Turbine Foundation Earthing Design
(IEEE Std 80-2013, IEC 61400-24:2019, QCVN 26:2025). Fixes BUG-09 & BUG-10.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

from app.core.standards_db import QCVN_26_2025
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries,
    safe_div, safe_log, safe_sqrt,
)


class EarthingSiteItem(BaseModel):
    site_id: str = Field("TB2")
    design_mode: Literal["wtg_foundation", "substation_grid"] = Field("wtg_foundation")
    geology_id: str = Field("GEO-TB2")
    rho_1_ohm_m: float = Field(180.0, gt=0)
    rho_2_ohm_m: float = Field(260.0, gt=0)
    h_layer1_m: float = Field(4.0, gt=0.2)
    L_x_m: float = Field(22.0, gt=1.0)
    L_y_m: float = Field(22.0, gt=1.0)
    D_spacing_m: float = Field(4.4, gt=0.5)
    n_rods: int = Field(12, ge=0)
    n_deep_wells: int = Field(1, ge=0)
    L_well_m: float = Field(30.0, gt=1.0)
    I_fault_kA: float = Field(8.47, ge=0)
    S_f: float = Field(0.60, gt=0.05, le=1.0)
    t_s_s: float = Field(0.5, gt=0.05, le=5.0)


class M08Input(BaseModel):
    design_mode: Literal["wtg_foundation", "substation_grid"] = Field("wtg_foundation")
    turbine_id: str = Field("TB1")
    geology_id: str = Field("GEO-TB1-2Layer")
    rho_1_ohm_m: float = Field(147.0, gt=0)
    rho_2_ohm_m: float = Field(220.0, gt=0)
    h_layer1_m: float = Field(4.0, gt=0.2)
    rho_s_surface_ohm_m: float = Field(3000.0, gt=0)
    h_s_surface_m: float = Field(0.08, ge=0.0, le=1.0)
    L_x_m: float = Field(22.0, gt=1.0)
    L_y_m: float = Field(22.0, gt=1.0)
    D_spacing_m: float = Field(4.4, gt=0.5)
    h_depth_m: float = Field(0.8, gt=0.2, le=5.0)
    d_cond_m: float = Field(0.012, gt=0.002, le=0.05)
    n_rods: int = Field(12, ge=0)
    L_rod_m: float = Field(2.4, gt=0.5)
    d_rod_m: float = Field(0.016, gt=0.005)
    n_deep_wells: int = Field(1, ge=0)
    L_well_m: float = Field(30.0, gt=1.0)
    d_well_m: float = Field(0.11, gt=0.02)
    I_fault_kA: float = Field(8.47, ge=0)
    S_f: float = Field(0.60, gt=0.05, le=1.0)
    D_f: float = Field(1.02, ge=1.0, le=1.6)
    t_s_s: float = Field(1.0, gt=0.05, le=5.0)
    body_weight_kg: Literal[50, 70] = Field(50)
    extra_sites: List[EarthingSiteItem] = Field(default_factory=list)


def calculate_m08(inp: M08Input) -> ModuleCalcResponse:
    warnings: List[str] = []
    A_m2 = inp.L_x_m * inp.L_y_m
    L_p_m = 2.0 * (inp.L_x_m + inp.L_y_m)
    w1 = min(1.0, inp.h_layer1_m / max(safe_sqrt(A_m2 / math.pi), 0.5))
    rho_eff = w1 * inp.rho_1_ohm_m + (1.0 - w1) * inp.rho_2_ohm_m

    C_s = max(0.2, min(1.0, 1.0 - safe_div(0.09 * (1.0 - safe_div(inp.rho_1_ohm_m, inp.rho_s_surface_ohm_m)), 2.0 * inp.h_s_surface_m + 0.09))) if inp.h_s_surface_m > 0 else 1.0
    k_body = 0.116 if inp.body_weight_kg == 50 else 0.157
    U_tx_V = (1000.0 + 1.5 * C_s * inp.rho_s_surface_ohm_m) * safe_div(k_body, safe_sqrt(inp.t_s_s))
    U_b_V = (1000.0 + 6.0 * C_s * inp.rho_s_surface_ohm_m) * safe_div(k_body, safe_sqrt(inp.t_s_s))

    nx = max(2, int(round(inp.L_x_m / inp.D_spacing_m)) + 1)
    ny = max(2, int(round(inp.L_y_m / inp.D_spacing_m)) + 1)
    L_c_m = nx * inp.L_y_m + ny * inp.L_x_m
    L_R_m = inp.n_rods * inp.L_rod_m
    L_T_m = L_c_m + L_R_m

    R_grid_sverak = rho_eff * (safe_div(1.0, L_T_m) + safe_div(1.0, safe_sqrt(20.0 * A_m2)) * (1.0 + safe_div(1.0, 1.0 + inp.h_depth_m * safe_sqrt(20.0 / A_m2))))

    # BUG-09 FIX: Schwarz k2 = -0.15*(L/W) + 5.5
    L_max, W_min = max(inp.L_x_m, inp.L_y_m), min(inp.L_x_m, inp.L_y_m)
    k1_schwarz = 1.43 - 0.04 * (L_max / W_min)
    k2_schwarz = -0.15 * (L_max / W_min) + 5.5
    R_1_schwarz = max(0.1, (rho_eff / (math.pi * L_c_m)) * (safe_log(2.0 * L_c_m / safe_sqrt(inp.d_cond_m * 2.0 * inp.h_depth_m), 1.0) + k1_schwarz * safe_div(L_c_m, safe_sqrt(A_m2)) - k2_schwarz))

    R_well_single = R_well_buggy = None
    well_red_pct = 0.0
    R_total = R_grid_sverak
    if inp.n_deep_wells > 0:
        # BUG-09 FIX: ln(8*L/d) - 1 (NOT ln((8*L/d)-1))
        term_ok = max(0.5, safe_log(8.0 * inp.L_well_m / inp.d_well_m, 2.0) - 1.0)
        term_bad = max(0.5, safe_log(8.0 * inp.L_well_m / inp.d_well_m - 1.0, 2.0))
        R_well_single = safe_div(inp.rho_2_ohm_m, 2.0 * math.pi * inp.L_well_m) * term_ok
        R_well_buggy = safe_div(inp.rho_2_ohm_m, 2.0 * math.pi * inp.L_well_m) * term_bad
        well_red_pct = safe_div(R_well_buggy - R_well_single, R_well_buggy) * 100.0
        R_wp = R_well_single / inp.n_deep_wells
        R_total = safe_div(R_grid_sverak * R_wp, R_grid_sverak + R_wp, R_grid_sverak)
        warnings.append("Lưu ý (BUG-09): Bỏ qua tương hỗ giữa giếng khoan sâu và lưới móng có thể gây sai số 15–30%; cần đối chiếu mô phỏng 3D ở bước BVTC.")

    # BUG-10 FIX: h_0 = 1.0m, Ki = 0.644 + 0.148*n, explicit Sf * Df
    I_G_A = inp.I_fault_kA * 1e3 * inp.S_f * inp.D_f
    GPR_V = I_G_A * R_total
    n_eff = max(2.0, (2.0 * L_c_m / L_p_m) * safe_sqrt(L_p_m / (4.0 * safe_sqrt(A_m2))))
    h_0 = 1.0
    K_i = 0.644 + 0.148 * n_eff
    K_h = safe_sqrt(1.0 + inp.h_depth_m / h_0)
    K_ii = 1.0 if inp.n_rods > 0 else safe_div(1.0, (2.0 * n_eff) ** (2.0 / n_eff), 1.0)

    Km = max(0.15, (1.0 / (2.0 * math.pi)) * (safe_log((inp.D_spacing_m ** 2) / (16.0 * inp.h_depth_m * inp.d_cond_m) + ((inp.D_spacing_m + 2.0 * inp.h_depth_m) ** 2) / (8.0 * inp.D_spacing_m * inp.d_cond_m) - inp.h_depth_m / (4.0 * inp.d_cond_m), 1.0) + (K_ii / K_h) * safe_log(8.0 / (math.pi * (2.0 * n_eff - 1.0)), 0.1)))
    Ks = max(0.10, (1.0 / math.pi) * (safe_div(1.0, 2.0 * inp.h_depth_m) + safe_div(1.0, inp.D_spacing_m + inp.h_depth_m) + safe_div(1.0 - 0.5 ** (n_eff - 2.0), inp.D_spacing_m)))

    L_M_m = L_c_m + (1.55 + 1.22 * safe_div(inp.L_rod_m, safe_sqrt(inp.L_x_m ** 2 + inp.L_y_m ** 2))) * L_R_m if L_R_m > 0 else L_c_m
    L_S_m = 0.75 * L_c_m + 0.85 * L_R_m
    E_m_V = safe_div(rho_eff * Km * K_i * I_G_A, L_M_m)
    E_s_V = safe_div(rho_eff * Ks * K_i * I_G_A, L_S_m)

    r_lim = QCVN_26_2025["earthing_oem_wtg_ohm"] if inp.design_mode == "wtg_foundation" else QCVN_26_2025["earthing_substation_ohm"]
    checks: List[CheckItem] = [
        CheckItem(code="WB08-R-OEM", name="Điện trở nối đất R_g vs Ngưỡng OEM (≤ 10 Ω)" if inp.design_mode == "wtg_foundation" else "Điện trở nối đất TBA (≤ 0.5 Ω)", value=round(R_total, 3), limit=r_lim, unit="Ω", utilization_pct=round(safe_div(R_total, r_lim) * 100.0, 1), status="PASS" if R_total <= r_lim else "FAIL", standard="IEC 61400-24 / QCVN 26:2025", message=f"R_g ({inp.turbine_id} / {inp.geology_id}) = {R_total:.3f} Ω."),
    ]
    if inp.design_mode == "wtg_foundation":
        checks.append(CheckItem(code="WB08-R-4OHM", name="Mục tiêu nội bộ Tuabin (< 4.0 Ω)", value=round(R_total, 3), limit=4.0, unit="Ω", utilization_pct=round(safe_div(R_total, 4.0) * 100.0, 1), status="PASS" if R_total < 4.0 else "WARN", standard="Mục tiêu Thiết kế ĐG", message=f"R_g = {R_total:.3f} Ω vs < 4.0 Ω."))
    checks.extend([
        CheckItem(code="WB08-EM", name="Điện áp tiếp xúc Em vs Cho phép U_tx", value=round(E_m_V, 1), limit=round(U_tx_V, 1), unit="V", utilization_pct=round(safe_div(E_m_V, U_tx_V) * 100.0, 1), status="PASS" if E_m_V <= U_tx_V else "FAIL", standard="IEEE Std 80-2013 (BUG-10)", message=f"Em = {E_m_V:.1f} V vs U_tx,{inp.body_weight_kg} = {U_tx_V:.1f} V."),
        CheckItem(code="WB08-ES", name="Điện áp bước Es vs Cho phép U_b", value=round(E_s_V, 1), limit=round(U_b_V, 1), unit="V", utilization_pct=round(safe_div(E_s_V, U_b_V) * 100.0, 1), status="PASS" if E_s_V <= U_b_V else "FAIL", standard="IEEE Std 80-2013", message=f"Es = {E_s_V:.1f} V vs U_b,{inp.body_weight_kg} = {U_b_V:.1f} V."),
    ])

    remediations: List[RemediationTier] = []
    if any(c.status == "FAIL" for c in checks):
        remediations = [
            RemediationTier(level=1, title="Rút ngắn thời gian cắt t_s ≤ 0.35 s & cập nhật S_f qua màn chắn cáp", description="Giảm t_s từ 1.0s xuống 0.35s nâng ngưỡng U_tx/U_b lên 1.69 lần.", action_params={"t_s_s": 0.35, "S_f": max(0.35, round(inp.S_f * 0.75, 2))}),
            RemediationTier(level=2, title="Tăng mật độ ô lưới (D = 2.0 m) & rải lớp đá dăm h_s = 0.15 m", description="Thu hẹp ô lưới và rải lớp đá dăm 3000 Ω·m dày 15 cm giảm mạnh Em.", action_params={"D_spacing_m": 2.0, "h_s_surface_m": 0.15}),
            RemediationTier(level=3, title="Bổ sung giếng khoan sâu & liên kết đẳng thế với tuabin lân cận", description="Khoan thêm giếng sâu kèm GEM/San-Earth và liên kết dây đồng trần.", action_params={"n_deep_wells": inp.n_deep_wells + 2}),
        ]

    formula_trace = [
        FormulaStep(step="1. Ngưỡng an toàn IEEE Std 80-2013 (U_tx, U_b)", latex=r"U_{tx}=(1000+1.5 C_s\rho_s)\frac{k}{\sqrt{t_s}}, \quad U_b=(1000+6.0 C_s\rho_s)\frac{k}{\sqrt{t_s}}", substituted=rf"C_s={C_s:.4f}, \ U_{{tx}}={U_tx_V:.1f}\text{{ V}}, \ U_b={U_b_V:.1f}\text{{ V}}", result=f"U_tx={U_tx_V:.1f} V | U_b={U_b_V:.1f} V", standard="IEEE Std 80-2013"),
        FormulaStep(step="2. Giếng khoan sâu & Schwarz (Fix BUG-09)", latex=r"R_{\text{well}}=\frac{\rho_2}{2\pi L_w}\left[\ln\left(\frac{8L_w}{d_w}\right)-1\right], \quad k_2=-0.15\frac{L}{W}+5.5", substituted=rf"R_{{\text{{well}}}}={R_well_single:.2f}\ \Omega\text{{ (giảm {well_red_pct:.1f}\%)}}, \ R_g={R_total:.3f}\ \Omega" if R_well_single else rf"R_g={R_total:.3f}\ \Omega", result=f"R_tổng = {R_total:.3f} Ω", standard="IEC 61400-24 / Fix BUG-09"),
        FormulaStep(step="3. Điện áp tiếp xúc Em & bước Es (Fix BUG-10)", latex=r"E_m=\frac{\rho K_m K_i I_G}{L_M}, \quad K_i=0.644+0.148n, \quad I_G=I_f S_f D_f", substituted=rf"K_i={K_i:.3f}, \ I_G={I_G_A:.1f}\text{{ A}}, \ E_m={E_m_V:.1f}\text{{ V}}, \ E_s={E_s_V:.1f}\text{{ V}}", result=f"Em={E_m_V:.1f} V | Es={E_s_V:.1f} V", standard="IEEE Std 80-2013 (h0=1.0m)"),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "FAIL" if any(c.status == "FAIL" for c in checks) else ("WARN" if any(c.status == "WARN" for c in checks) else "PASS")

    # Compute multi-site summary (primary + any user-added extra WTG / TBA sites)
    sites_summary: List[Dict[str, Any]] = [
        {
            "site_id": inp.turbine_id,
            "design_mode": inp.design_mode,
            "geology_id": inp.geology_id,
            "rho_1_ohm_m": inp.rho_1_ohm_m,
            "rho_2_ohm_m": inp.rho_2_ohm_m,
            "R_total_ohm": round(R_total, 3),
            "E_m_V": round(E_m_V, 1),
            "U_tx_V": round(U_tx_V, 1),
            "E_s_V": round(E_s_V, 1),
            "U_b_V": round(U_b_V, 1),
            "status": overall,
        }
    ]
    for es in inp.extra_sites:
        sub_inp = inp.model_copy(update={
            "turbine_id": es.site_id, "design_mode": es.design_mode, "geology_id": es.geology_id,
            "rho_1_ohm_m": es.rho_1_ohm_m, "rho_2_ohm_m": es.rho_2_ohm_m, "h_layer1_m": es.h_layer1_m,
            "L_x_m": es.L_x_m, "L_y_m": es.L_y_m, "D_spacing_m": es.D_spacing_m,
            "n_rods": es.n_rods, "n_deep_wells": es.n_deep_wells, "L_well_m": es.L_well_m,
            "I_fault_kA": es.I_fault_kA, "S_f": es.S_f, "t_s_s": es.t_s_s, "extra_sites": [],
        })
        sub_r = calculate_m08(sub_inp)
        sites_summary.append({
            "site_id": es.site_id, "design_mode": es.design_mode, "geology_id": es.geology_id,
            "rho_1_ohm_m": es.rho_1_ohm_m, "rho_2_ohm_m": es.rho_2_ohm_m,
            "R_total_ohm": sub_r.outputs["R_total_ohm"], "E_m_V": sub_r.outputs["E_m_V"],
            "U_tx_V": sub_r.outputs["U_tx_V"], "E_s_V": sub_r.outputs["E_s_V"],
            "U_b_V": sub_r.outputs["U_b_V"], "status": sub_r.overall_status,
        })

    conclusion = (
        f"Hệ thống tiếp địa {inp.turbine_id} ({inp.geology_id}) đạt R_g = {R_total:.3f} Ω, điện áp tiếp xúc Em = {E_m_V:.1f} V (giới hạn U_tx = {U_tx_V:.1f} V), điện áp bước Es = {E_s_V:.1f} V (giới hạn U_b = {U_b_V:.1f} V). "
        + ("KẾT LUẬN: ĐẠT an toàn IEEE Std 80-2013 & IEC 61400-24." if overall != "FAIL" else "KẾT LUẬN: KHÔNG ĐẠT an toàn tiếp xúc/bước tại t_s hiện tại — cần rút ngắn t_s hoặc tăng mật độ lưới D = 2 m.")
    )

    return ModuleCalcResponse(
        module_id="M08", wb_id="WB08", module_name="Tiếp địa Trạm biến áp & Móng Tuabin Gió", overall_status=overall,
        outputs={
            "turbine_id": inp.turbine_id, "geology_id": inp.geology_id, "rho_eff_ohm_m": round(rho_eff, 2),
            "C_s": round(C_s, 4), "U_tx_V": round(U_tx_V, 1), "U_b_V": round(U_b_V, 1),
            "R_grid_sverak_ohm": round(R_grid_sverak, 3), "R_1_schwarz_ohm": round(R_1_schwarz, 3),
            "k2_schwarz": round(k2_schwarz, 4), "R_well_single_ohm": round(R_well_single, 3) if R_well_single else None,
            "R_well_buggy_ohm": round(R_well_buggy, 3) if R_well_buggy else None,
            "well_bug_reduction_pct": round(well_red_pct, 2), "R_total_ohm": round(R_total, 3),
            "I_G_A": round(I_G_A, 1), "GPR_V": round(GPR_V, 1), "K_i": round(K_i, 3),
            "E_m_V": round(E_m_V, 1), "E_s_V": round(E_s_V, 1), "L_c_m": round(L_c_m, 1),
            "sites_summary": sites_summary,
        },
        checks=checks, formula_trace=formula_trace, remediations=remediations, warnings=warnings,
        conclusion_vi=conclusion,
    )


def sweep_m08(req: SweepRequest) -> SweepResponse:
    base = M08Input(**req.base_inputs)
    base_res = calculate_m08(base)
    xs = [req.x_min + i * (req.x_max - req.x_min) / (req.steps - 1) for i in range(req.steps)]
    em_vals, utx_vals, es_vals, ub_vals = [], [], [], []
    for x in xs:
        d = base.model_dump()
        d[req.param_x] = max(0.05, x)
        r = calculate_m08(M08Input(**d))
        em_vals.append(r.outputs["E_m_V"])
        utx_vals.append(r.outputs["U_tx_V"])
        es_vals.append(r.outputs["E_s_V"])
        ub_vals.append(r.outputs["U_b_V"])
    x_r = [round(x, 3) for x in xs]
    sites = base_res.outputs.get("sites_summary", [])
    extra = [
        {
            "title": f"2. Điện áp bước Es vs Giới hạn cho phép U_b theo {req.param_x} (IEEE 80-2013)",
            "x_label": req.param_x, "y_label": "Điện áp (V)", "x_values": x_r,
            "series": [
                {"name": "Áp bước thực tế Es (V)", "data": es_vals, "color": "#ea580c"},
                {"name": "Ngưỡng cho phép U_b (V)", "data": ub_vals, "color": "#16a34a"},
            ],
            "thresholds": [],
        },
        {
            "title": "3. So sánh Điện trở nối đất R_g (Ω) tại các Vị trí Tuabin & TBA",
            "x_label": "Vị trí", "y_label": "R_g (Ω)",
            "x_values": [s["site_id"] for s in sites],
            "series": [{"name": "R_g tổng hợp (Ω)", "data": [s["R_total_ohm"] for s in sites], "color": "#2563eb", "series_type": "bar"}],
            "thresholds": [{"name": "Ngưỡng < 4 Ω (QCVN/TBA)", "value": 4.0, "unit": "Ω", "color": "#dc2626"}],
        },
    ]
    return SweepResponse(
        module_id="M08", chart_title=f"1. Điện áp tiếp xúc Em vs Ngưỡng an toàn U_tx theo {req.param_x} (IEEE 80-2013)",
        x_label=req.param_x, y_label="Điện áp (V)", x_values=x_r,
        series=[SweepSeries(name="Áp tiếp xúc thực tế Em (V)", unit="V", data=em_vals, color="#dc2626"), SweepSeries(name="Ngưỡng cho phép U_tx (V)", unit="V", data=utx_vals, color="#16a34a")],
        thresholds=[],
        extra_charts=extra,
    )
