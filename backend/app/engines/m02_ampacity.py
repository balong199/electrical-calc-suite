"""
WB02 / M02 — Underground Cable Ampacity & J-Tube Thermal Rating
(IEC 60287-1-1 / 2-1, IEC 60502-2 Annex F f1, IEC 60853-2). Fixes BUG-01 (SI Volts for Wd).
"""
from __future__ import annotations

import math
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, model_validator

from app.core.standards_db import IEC_60502_GROUPING_DUCT, IEC_60949_MATERIALS
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries, SweepThreshold,
    safe_div, safe_log, safe_sqrt,
)


class M02Input(BaseModel):
    route_type: Literal["onshore_cable", "submarine_cable", "overhead_line"] = Field("onshore_cable")
    cable_id: Optional[str] = Field("LSVINA_220kV_1x1200_Cu")
    section_mm2: float = Field(1200.0, gt=0)
    Un_kV: float = Field(220.0, gt=0)
    f_Hz: float = Field(50.0, gt=0, le=60.0)
    conductor_material: Literal["Cu", "Al"] = Field("Cu")
    R20_ohm_km: float = Field(0.0151, gt=0)
    C_uF_km: float = Field(0.2000, gt=0)
    tan_d: float = Field(0.001, ge=0, le=0.05)
    r_c_mm: float = Field(21.5, gt=0)
    r_i_mm: float = Field(47.5, gt=0)
    d_outer_mm: float = Field(116.0, gt=0)
    burial_depth_m: float = Field(1.5, gt=0.2, le=10.0)
    T_amb_C: float = Field(25.0, ge=-10.0, le=60.0)
    T_max_C: float = Field(90.0, gt=20.0, le=120.0)
    rho_T_K_m_W: float = Field(1.0, gt=0.2, le=4.0)
    rho_ins_K_m_W: float = Field(3.5, gt=0.5, le=10.0)
    n_groups: int = Field(1, ge=1, le=6)
    lambda_1: float = Field(0.05, ge=0, le=1.5)
    lambda_2: float = Field(0.0, ge=0, le=1.0)
    I_load_A: float = Field(950.0, ge=0)
    cyclic_factor_M: float = Field(1.0, ge=0.8, le=1.35)
    j_tube_air_gap_mm: float = Field(0.0, ge=0.0, le=200.0, description="Khe hở không khí J-Tube (mm, >0 nếu tính cáp biển trong J-Tube)")

    @model_validator(mode="after")
    def validate_dims_and_temps(self) -> "M02Input":
        if self.r_i_mm <= self.r_c_mm:
            raise ValueError(f"Bán kính cách điện r_i ({self.r_i_mm} mm) phải lớn hơn r_c ({self.r_c_mm} mm).")
        if self.d_outer_mm <= 2.0 * self.r_i_mm:
            raise ValueError(f"Đường kính ngoài D_e ({self.d_outer_mm} mm) phải lớn hơn 2*r_i ({2*self.r_i_mm} mm).")
        if self.T_max_C <= self.T_amb_C:
            raise ValueError(f"Nhiệt độ tối đa T_max ({self.T_max_C}°C) phải lớn hơn nhiệt độ đất T_amb ({self.T_amb_C}°C).")
        return self


def calculate_m02(inp: M02Input) -> ModuleCalcResponse:
    U_0_V = inp.Un_kV * 1000.0 / math.sqrt(3.0)  # BUG-01 FIX: Volts!
    omega = 2.0 * math.pi * inp.f_Hz
    C_F_m = inp.C_uF_km * 1e-9
    R20_ohm_m = inp.R20_ohm_km * 1e-3
    r_c_m, r_i_m, D_e_m = inp.r_c_mm * 1e-3, inp.r_i_mm * 1e-3, inp.d_outer_mm * 1e-3
    delta_theta_K = inp.T_max_C - inp.T_amb_C

    alpha_20 = IEC_60949_MATERIALS[inp.conductor_material]["alpha_20"]
    Wd_W_m = omega * C_F_m * (U_0_V ** 2) * inp.tan_d

    R_dc_max = R20_ohm_m * (1.0 + alpha_20 * (inp.T_max_C - 20.0))
    xs2 = safe_div(8.0 * math.pi * inp.f_Hz * 1e-7, R_dc_max, 0.0)
    ys = safe_div(xs2 ** 2, 192.0 + 0.8 * (xs2 ** 2), 0.0)
    R_ac_ohm_m = R_dc_max * (1.0 + ys + 0.02)

    T1 = (inp.rho_ins_K_m_W / (2.0 * math.pi)) * safe_log(r_i_m / r_c_m, 0.5)
    T2 = 0.02
    T3 = (3.5 / (2.0 * math.pi)) * safe_log(max(1.01, (D_e_m / 2.0) / r_i_m), 0.1)
    u_ratio = max(1.5, 2.0 * inp.burial_depth_m / D_e_m)
    T4_soil = (inp.rho_T_K_m_W / (2.0 * math.pi)) * safe_log(u_ratio + safe_sqrt(u_ratio ** 2 - 1.0), 1.0)
    T4_jtube = safe_div(0.18 * inp.j_tube_air_gap_mm, 50.0, 0.0) if inp.j_tube_air_gap_mm > 0 else 0.0
    T4 = T4_soil + T4_jtube

    num = delta_theta_K - Wd_W_m * (0.5 * T1 + T2 + T3 + T4)
    denom = R_ac_ohm_m * (T1 + (1.0 + inp.lambda_1) * T2 + (1.0 + inp.lambda_1 + inp.lambda_2) * (T3 + T4))

    warnings: List[str] = []
    # Halcom Bug #1 Guard: Check geometric consistency d_c ≈ 1.13*sqrt(S/0.85)
    d_c_actual_mm = 2.0 * inp.r_c_mm
    d_c_est_mm = 1.13 * safe_sqrt(safe_div(inp.section_mm2, 0.85, 1.0))
    if d_c_est_mm > 0 and abs(d_c_actual_mm - d_c_est_mm) / d_c_est_mm > 0.35:
        warnings.append(
            f"Cảnh báo nhất quán hình học (Halcom Bug #1): Đường kính lõi d_c = {d_c_actual_mm:.1f} mm không khớp tiết diện S = {inp.section_mm2:.0f} mm² (ước tính chuẩn ≈ {d_c_est_mm:.1f} mm)."
        )
    if inp.route_type == "overhead_line":
        warnings.append("Loại tuyến hiện tại là Đường dây trên không: Dòng mang tải phát nóng chính thức theo gió & cao độ (QCVN 26:2025 / IEEE 738) được tính tại WB09 Tab 1_Phát nóng.")
    if num <= 0.0:
        warnings.append("Tổn thất điện môi Wd vượt quá độ tăng nhiệt Δθ cho phép.")
        I_amp_base_A = 0.0
    else:
        I_amp_base_A = safe_sqrt(safe_div(num, denom, 0.0))

    f1_group = IEC_60502_GROUPING_DUCT.get(inp.n_groups, max(0.55, 1.0 - 0.09 * (inp.n_groups - 1)))
    I_amp_derated_A = I_amp_base_A * f1_group * inp.cyclic_factor_M

    W_c_load = (inp.I_load_A ** 2) * R_ac_ohm_m
    delta_theta_load = W_c_load * (T1 + (1.0 + inp.lambda_1) * T2 + (1.0 + inp.lambda_1 + inp.lambda_2) * (T3 + T4)) + Wd_W_m * (0.5 * T1 + T2 + T3 + T4)
    theta_op_C = inp.T_amb_C + safe_div(delta_theta_load, max(f1_group ** 2, 0.25))

    util_pct = safe_div(inp.I_load_A, I_amp_derated_A, 999.0 if inp.I_load_A > 0 else 0.0) * 100.0
    amp_status: Literal["PASS", "WARN", "FAIL"] = "PASS" if util_pct <= 90.0 else ("WARN" if util_pct <= 100.0 else "FAIL")
    temp_status: Literal["PASS", "WARN", "FAIL"] = "PASS" if theta_op_C <= inp.T_max_C else "FAIL"

    checks = [
        CheckItem(code="WB02-AMP", name="Dòng mang tải cho phép I_amp (sau hiệu chỉnh f1, M)", value=round(inp.I_load_A, 1), limit=round(I_amp_derated_A, 1), unit="A", utilization_pct=round(util_pct, 1), status=amp_status, standard="IEC 60287-1-1 / IEC 60502-2", message=f"I_load = {inp.I_load_A:.1f} A vs I_amp = {I_amp_derated_A:.1f} A ({util_pct:.1f}%)."),
        CheckItem(code="WB02-TEMP", name="Nhiệt độ ruột dẫn vận hành θ_op", value=round(theta_op_C, 1), limit=inp.T_max_C, unit="°C", utilization_pct=round(safe_div(theta_op_C, inp.T_max_C) * 100.0, 1), status=temp_status, standard="IEC 60287-2-1 / XLPE 90°C", message=f"θ_op = {theta_op_C:.1f}°C (giới hạn {inp.T_max_C:.0f}°C)."),
        CheckItem(code="WB02-WD", name="Tổn thất điện môi Wd (SI chuẩn Volt)", value=round(Wd_W_m, 4), limit=15.0, unit="W/m", utilization_pct=round(safe_div(Wd_W_m, 15.0) * 100.0, 1), status="PASS" if Wd_W_m <= 15.0 else "WARN", standard="IEC 60287-1-1 (Fix BUG-01)", message=f"Wd = {Wd_W_m:.4f} W/m tại U0 = {U_0_V:.0f} V."),
    ]

    remediations: List[RemediationTier] = []
    if amp_status == "FAIL" or temp_status == "FAIL":
        remediations = [
            RemediationTier(level=1, title="Chuyển nối vỏ Cross-Bonding giảm λ1 ≤ 0.03", description="Giảm tổn thất dòng xoáy vỏ kim loại bằng nối chéo vỏ tại hộp Link Box.", action_params={"lambda_1": 0.03}),
            RemediationTier(level=2, title="Cải tạo đất đắp nhiệt trở thấp (ρ_T = 0.8 K·m/W)", description="Sử dụng cát ẩm hoặc vữa nhiệt trở thấp giảm T4 từ 15–25%.", action_params={"rho_T_K_m_W": 0.8}),
            RemediationTier(level=3, title="Tăng tiết diện cáp hoặc bổ sung mạch song song", description="Chọn cấp tiết diện lớn hơn trong CatalogDB hoặc tăng số mạch.", action_params={"n_groups": inp.n_groups + 1}),
        ]

    formula_trace = [
        FormulaStep(step="1. Điện áp pha SI & Tổn thất điện môi Wd (Fix BUG-01)", latex=r"U_0 = \frac{U_n \cdot 1000}{\sqrt{3}}, \quad W_d = 2\pi f C U_0^2 \tan\delta", substituted=rf"U_0 = {U_0_V:.1f}\text{{ V}}, \ W_d = 2\pi({inp.f_Hz})({C_F_m:.3e})({U_0_V:.1f})^2({inp.tan_d})", result=f"{Wd_W_m:.4f} W/m", standard="IEC 60287-1-1:2023"),
        FormulaStep(step="2. Nhiệt trở các lớp T1, T3, T4 (Kennelly + J-Tube)", latex=r"T_1 = \frac{\rho_{\text{ins}}}{2\pi}\ln\frac{r_i}{r_c}, \quad T_4 = \frac{\rho_T}{2\pi}\ln(u+\sqrt{u^2-1})", substituted=rf"T_1 = {T1:.3f}, \ T_3 = {T3:.3f}, \ T_4 = {T4:.3f}\text{{ K·m/W}}", result=f"T_total = {T1+T2+T3+T4:.3f} K·m/W", standard="IEC 60287-2-1"),
        FormulaStep(step="3. Dòng mang tải liên tục & hệ số nhóm f1", latex=r"I_{\text{amp}} = f_1 M \sqrt{\frac{\Delta\theta - W_d(0.5T_1+T_2+T_3+T_4)}{R_{ac}[T_1+(1+\lambda_1)T_2+(1+\lambda_1+\lambda_2)(T_3+T_4)]}}", substituted=rf"I_{{\text{{amp}}}} = {f1_group:.2f} \cdot {inp.cyclic_factor_M:.2f} \cdot {I_amp_base_A:.1f}", result=f"{I_amp_derated_A:.1f} A (tải {util_pct:.1f}%)", standard="IEC 60287 / IEC 60502-2"),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "FAIL" if any(c.status == "FAIL" for c in checks) else ("WARN" if any(c.status == "WARN" for c in checks) else "PASS")
    conclusion = (
        f"Dòng mang tải cho phép I_amp = {I_amp_derated_A:.1f} A (Wd = {Wd_W_m:.4f} W/m, θ_op = {theta_op_C:.1f}°C). "
        + (f"KẾT LUẬN: ĐẠT yêu cầu mang tải (tải {util_pct:.1f}% ≤ 100%)." if overall != "FAIL" else f"KẾT LUẬN: KHÔNG ĐẠT — dòng tải {inp.I_load_A:.1f} A vượt khả năng mang tải {I_amp_derated_A:.1f} A, cần cải tạo đất đắp hoặc tăng tiết diện cáp.")
    )

    return ModuleCalcResponse(
        module_id="M02", wb_id="WB02", module_name="Dòng mang tải & Nhiệt Cáp ngầm / J-Tube", overall_status=overall,
        outputs={
            "route_type": inp.route_type,
            "U_0_V": round(U_0_V, 2), "Wd_W_m": round(Wd_W_m, 4), "R_ac_ohm_km": round(R_ac_ohm_m * 1e3, 5),
            "T1_Km_W": round(T1, 4), "T2_Km_W": round(T2, 4), "T3_Km_W": round(T3, 4), "T4_Km_W": round(T4, 4),
            "f1_group": round(f1_group, 3), "I_amp_base_A": round(I_amp_base_A, 1),
            "I_amp_derated_A": round(I_amp_derated_A, 1), "theta_op_C": round(theta_op_C, 1),
            "utilization_pct": round(util_pct, 1),
        },
        checks=checks, formula_trace=formula_trace, remediations=remediations, warnings=warnings,
        conclusion_vi=conclusion,
        downstream_exports={
            "route_type": inp.route_type,
            "S_cond_mm2": inp.section_mm2,
            "conductor_material": inp.conductor_material,
            "theta_i_C": round(min(inp.T_max_C, max(inp.T_amb_C, theta_op_C)), 1),
            "I_load_A": round(inp.I_load_A, 1),
            "I_amp_A": round(I_amp_derated_A, 1),
        },
    )


def sweep_m02(req: SweepRequest) -> SweepResponse:
    base = M02Input(**req.base_inputs)
    base_res = calculate_m02(base)
    xs = [req.x_min + i * (req.x_max - req.x_min) / (req.steps - 1) for i in range(req.steps)]
    iamp_vals, temp_vals = [], []
    for x in xs:
        d = base.model_dump()
        d[req.param_x] = x
        try:
            rr = calculate_m02(M02Input(**d))
            iamp_vals.append(rr.outputs["I_amp_derated_A"])
            temp_vals.append(rr.outputs["theta_op_C"])
        except Exception:
            iamp_vals.append(None)
            temp_vals.append(None)
    x_r = [round(x, 3) for x in xs]
    bo = base_res.outputs
    return SweepResponse(
        module_id="M02", chart_title=f"1. Ảnh hưởng của {req.param_x} đến Dòng mang tải I_amp (IEC 60287)",
        x_label=req.param_x, y_label="Dòng điện I_amp (A)", x_values=x_r,
        series=[SweepSeries(name="Dòng mang tải I_amp (A)", unit="A", data=iamp_vals, color="#2563eb")],
        thresholds=[SweepThreshold(name="Dòng tải yêu cầu I_load", value=base.I_load_A, unit="A", color="#ef4444")],
        extra_charts=[
            {
                "title": f"2. Nhiệt độ ruột dẫn vận hành θ_op (°C) theo {req.param_x}",
                "x_label": req.param_x, "y_label": "Nhiệt độ (°C)", "x_values": x_r,
                "series": [{"name": "Nhiệt độ ruột dẫn θ_op (°C)", "data": temp_vals, "color": "#dc2626"}],
                "thresholds": [{"name": f"Giới hạn XLPE {base.T_max_C:.0f}°C", "value": base.T_max_C, "unit": "°C", "color": "#f59e0b"}],
            },
            {
                "title": "3. Phân bố Nhiệt trở các lớp T1 – T4 (K·m/W — IEC 60287-2-1)",
                "x_label": "Thành phần", "y_label": "K·m/W",
                "x_values": ["T1 (XLPE)", "T2 (Đệm)", "T3 (Vỏ HDPE)", "T4 (Đất / J-Tube)"],
                "series": [{"name": "Nhiệt trở (K·m/W)", "data": [bo["T1_Km_W"], bo["T2_Km_W"], bo["T3_Km_W"], bo["T4_Km_W"]], "color": "#0891b2", "series_type": "bar"}],
                "thresholds": [],
            },
        ],
    )
