"""
WB01 / M01 — Line & Cable Electrical Parameters (IEC 60287-1-1:2023, Carson-Pollaczek, EMTP).
"""
from __future__ import annotations

import math
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, model_validator

from app.core.standards_db import EPS_0, MU_0, IEC_60949_MATERIALS
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries, SweepThreshold,
    safe_div, safe_log, safe_sqrt,
)


class M01Input(BaseModel):
    route_type: Literal["onshore_cable", "submarine_cable", "overhead_line"] = Field("onshore_cable")
    mode: Literal["cable", "ohl"] = Field("cable")
    cable_id: Optional[str] = Field("ZTT_500kV_1x1600_Cu")
    Un_kV: float = Field(500.0, gt=0)
    f_Hz: float = Field(50.0, gt=0, le=60.0)
    L_km: float = Field(10.07, gt=0)
    n_circuits: int = Field(2, ge=1, le=6)
    conductor_material: Literal["Cu", "Al"] = Field("Cu")
    section_mm2: float = Field(1600.0, gt=0)
    r_c_mm: float = Field(25.0, gt=0)
    r_i_mm: float = Field(52.125, gt=0)
    r_screen_mm: float = Field(54.48, gt=0)
    eps_r: float = Field(2.5, gt=1.0, le=12.0)
    S_phase_mm: float = Field(450.0, gt=0)
    R20_ohm_km: float = Field(0.0113, gt=0)
    T_op_C: float = Field(90.0, ge=0.0, le=120.0)
    rho_soil_ohm_m: float = Field(100.0, gt=0)
    C_override_uF_km: Optional[float] = Field(None, gt=0)
    L_override_mH_km: Optional[float] = Field(None, gt=0)

    @model_validator(mode="after")
    def check_geometry(self) -> "M01Input":
        if self.route_type == "overhead_line":
            self.mode = "ohl"
        if self.mode == "cable" and self.r_i_mm <= self.r_c_mm:
            raise ValueError(f"Bán kính ngoài cách điện r_i ({self.r_i_mm} mm) phải lớn hơn bán kính ruột dẫn r_c ({self.r_c_mm} mm).")
        if self.mode == "cable" and self.r_screen_mm < self.r_i_mm:
            raise ValueError(f"Bán kính màn chắn r_screen ({self.r_screen_mm} mm) phải lớn hơn hoặc bằng r_i ({self.r_i_mm} mm).")
        return self


def calculate_m01(inp: M01Input) -> ModuleCalcResponse:
    warnings: List[str] = []
    # Halcom Bug #1 Guard: Check geometric consistency d_c ≈ 1.13*sqrt(S / k_fill)
    d_c_actual_mm = 2.0 * inp.r_c_mm
    d_c_est_mm = 1.13 * safe_sqrt(safe_div(inp.section_mm2, 0.85, 1.0))
    if d_c_est_mm > 0 and abs(d_c_actual_mm - d_c_est_mm) / d_c_est_mm > 0.35:
        warnings.append(
            f"Cảnh báo nhất quán hình học (Halcom Bug #1): Đường kính lõi d_c = {d_c_actual_mm:.1f} mm lệch >35% so với tiết diện S = {inp.section_mm2:.0f} mm² (ước tính chuẩn d_c ≈ {d_c_est_mm:.1f} mm). Hãy kiểm tra lại CatalogDB."
        )
    U_V = inp.Un_kV * 1e3
    U_ph_V = U_V / math.sqrt(3.0)
    f = inp.f_Hz
    omega = 2.0 * math.pi * f
    L_m = inp.L_km * 1e3
    r_c_m = inp.r_c_mm * 1e-3
    r_i_m = inp.r_i_mm * 1e-3
    r_s_m = inp.r_screen_mm * 1e-3
    gmd_m = inp.S_phase_mm * 1e-3
    R20_ohm_m = inp.R20_ohm_km * 1e-3

    alpha_20 = IEC_60949_MATERIALS[inp.conductor_material]["alpha_20"]
    R_dc_T_ohm_m = R20_ohm_m * (1.0 + alpha_20 * (inp.T_op_C - 20.0))
    xs2 = safe_div(8.0 * math.pi * f * 1e-7, R_dc_T_ohm_m, 0.0)
    ys = safe_div(xs2 ** 2, 192.0 + 0.8 * (xs2 ** 2), 0.0)
    R1_ohm_m = R_dc_T_ohm_m * (1.0 + ys)

    if inp.mode == "cable":
        C1_F_m = inp.C_override_uF_km * 1e-9 if inp.C_override_uF_km else safe_div(2.0 * math.pi * EPS_0 * inp.eps_r, safe_log(r_i_m / r_c_m, 1.0))
        L1_H_m = inp.L_override_mH_km * 1e-6 if inp.L_override_mH_km else (MU_0 / (2.0 * math.pi)) * safe_log(r_s_m / r_c_m, 0.5)
        L_pf_H_m = (MU_0 / (2.0 * math.pi)) * safe_log(gmd_m / (0.7788 * r_c_m), 1.0)
    else:
        gmr_m = 0.7788 * r_c_m
        L1_H_m = inp.L_override_mH_km * 1e-6 if inp.L_override_mH_km else (MU_0 / (2.0 * math.pi)) * safe_log(gmd_m / gmr_m, 1.0)
        L_pf_H_m = L1_H_m
        C1_F_m = inp.C_override_uF_km * 1e-9 if inp.C_override_uF_km else safe_div(2.0 * math.pi * EPS_0, safe_log(gmd_m / r_c_m, 1.0))

    X1_ohm_m = omega * L_pf_H_m
    B1_S_m = omega * C1_F_m
    Zc_ohm = safe_sqrt(safe_div(L1_H_m, C1_F_m, 0.0))
    v_m_s = safe_div(1.0, safe_sqrt(L1_H_m * C1_F_m), 0.0)
    tau_s = safe_div(L_m, v_m_s, 0.0)

    Ic_per_circuit_A = omega * C1_F_m * L_m * U_ph_V
    Ic_total_A = Ic_per_circuit_A * inp.n_circuits
    Qc_per_circuit_VAr = omega * C1_F_m * L_m * (U_V ** 2)
    Qc_total_VAr = Qc_per_circuit_VAr * inp.n_circuits

    De_m = 658.5 * safe_sqrt(safe_div(inp.rho_soil_ohm_m, f, 1.0))
    R0_ohm_m = R1_ohm_m + 3.0 * (math.pi ** 2) * f * 1e-7
    X0_ohm_m = omega * (MU_0 / (2.0 * math.pi)) * (safe_log(De_m / (0.7788 * r_c_m), 1.0) + 2.0 * safe_log(De_m / max(gmd_m, 1e-3), 1.0))

    C1_uF_km = C1_F_m * 1e9
    L1_mH_km = L1_H_m * 1e6
    Qc_total_MVAr = Qc_total_VAr * 1e-6
    tau_us = tau_s * 1e6
    v_km_ms = v_m_s * 1e-6
    SIL_MW = safe_div(inp.Un_kV ** 2, Zc_ohm, 0.0)

    qc_limit = 100.0 if inp.Un_kV >= 220.0 else 15.0
    qc_status: Literal["PASS", "WARN", "FAIL"] = "PASS" if Qc_total_MVAr <= qc_limit else "WARN"
    zc_min, zc_max = (15.0, 80.0) if inp.mode == "cable" else (200.0, 500.0)

    checks = [
        CheckItem(
            code="WB01-QC", name="Công suất phản kháng điện dung tổng Qc",
            value=round(Qc_total_MVAr, 2), limit=qc_limit, unit="MVAr",
            utilization_pct=round(safe_div(Qc_total_MVAr, qc_limit) * 100.0, 1),
            status=qc_status, standard="IEC 60287 / TT 05/2025/TT-BCT",
            message=f"Tổng Qc = {Qc_total_MVAr:.2f} MVAr ({inp.n_circuits} mạch x {inp.L_km} km). " + ("Cần bố trí kháng bù ngang hạn chế quá áp Ferranti." if qc_status == "WARN" else "Trong ngưỡng vận hành chuẩn."),
        ),
        CheckItem(
            code="WB01-ZC", name="Tổng trở sóng đặc tính Zc",
            value=round(Zc_ohm, 2), limit=zc_max, unit="Ω",
            utilization_pct=round(safe_div(Zc_ohm, zc_max) * 100.0, 1),
            status="PASS" if (zc_min <= Zc_ohm <= zc_max) else "WARN",
            standard="EMTP/ATP Travelling Wave Model",
            message=f"Zc = {Zc_ohm:.2f} Ω (dải chuẩn {zc_min:.0f}–{zc_max:.0f} Ω).",
        ),
    ]

    remediations: List[RemediationTier] = []
    if qc_status != "PASS":
        remediations = [
            RemediationTier(level=1, title="Đóng kháng bù ngang (Shunt Reactor) 60–80% Qc", description=f"Lắp kháng bù ngang khoảng {0.7*Qc_total_MVAr:.1f} MVAr để chống quá áp Ferranti khi mang tải thấp.", action_params={}),
            RemediationTier(level=2, title="Phân đoạn kháng bù tại hai đầu tuyến cáp", description="Chia đều công suất kháng bù tại hai đầu TBA để giữ điện áp không vượt Um.", action_params={}),
            RemediationTier(level=3, title="Kiểm tra phối hợp quá độ đóng cắt (WB05) & bù SVG (WB07)", description="Liên kết thông số Zc, τ và Qc sang WB05 để mô phỏng TRV/TOV.", action_params={}),
        ]

    formula_trace = [
        FormulaStep(step="1. Điện dung đơn vị C1 (IEC 60287-1-1)", latex=r"C_1 = \frac{2\pi \varepsilon_0 \varepsilon_r}{\ln(r_i / r_c)}", substituted=rf"C_1 = \frac{{2\pi \cdot 8.854\times 10^{{-12}} \cdot {inp.eps_r}}}{{\ln({inp.r_i_mm}/{inp.r_c_mm})}}", result=f"{C1_uF_km:.4f} μF/km", standard="IEC 60287-1-1:2023"),
        FormulaStep(step="2. Tổng trở sóng Zc & Thời gian truyền sóng τ", latex=r"Z_c = \sqrt{\frac{L_1}{C_1}}, \quad \tau = L\sqrt{L_1 C_1}", substituted=rf"Z_c = \sqrt{{\frac{{{L1_mH_km:.4f}\times 10^{{-3}}}}{{{C1_uF_km:.4f}\times 10^{{-6}}}}}}", result=f"Zc = {Zc_ohm:.2f} Ω, τ = {tau_us:.2f} μs", standard="EMTP / Carson-Pollaczek"),
        FormulaStep(step="3. Công suất phản kháng điện dung tổng Qc", latex=r"Q_c = n \cdot \omega C_1 L U_n^2", substituted=rf"Q_c = {inp.n_circuits} \cdot 2\pi({inp.f_Hz}) \cdot {C1_uF_km:.4f}\times 10^{{-6}} \cdot {inp.L_km} \cdot {inp.Un_kV}^2", result=f"{Qc_total_MVAr:.2f} MVAr (Ic = {Ic_total_A:.1f} A)", standard="IEC 60287 / TT 05/2025"),
        FormulaStep(step="4. Chiều sâu đất tương đương Carson-Pollaczek", latex=r"D_e = 658.5\sqrt{\frac{\rho_{\text{soil}}}{f}}", substituted=rf"D_e = 658.5\sqrt{{\frac{{{inp.rho_soil_ohm_m}}}{{{inp.f_Hz}}}}}", result=f"{De_m:.1f} m", standard="Carson-Pollaczek"),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "WARN" if any(c.status == "WARN" for c in checks) else "PASS"
    conclusion = (
        f"Tuyến {'cáp ngầm' if inp.mode=='cable' else 'ĐZ trên không'} {inp.Un_kV:.0f} kV ({inp.n_circuits} mạch x {inp.L_km} km) có điện dung C1 = {C1_uF_km:.4f} μF/km, tổng trở sóng Zc = {Zc_ohm:.2f} Ω, thời gian truyền sóng τ = {tau_us:.2f} μs và tổng công suất điện dung Qc = {Qc_total_MVAr:.2f} MVAr. "
        + ("KẾT LUẬN: Cần xem xét bố trí kháng bù ngang để khống chế quá áp Ferranti." if overall == "WARN" else "KẾT LUẬN: Thông số điện tuyến cáp/ĐZ ĐẠT yêu cầu thiết kế.")
    )

    return ModuleCalcResponse(
        module_id="M01", wb_id="WB01", module_name="Thông số Cáp ngầm & Đường dây", overall_status=overall,
        outputs={
            "route_type": inp.route_type,
            "d_c_actual_mm": round(d_c_actual_mm, 2), "d_c_est_mm": round(d_c_est_mm, 2),
            "R1_ohm_km": round(R1_ohm_m * 1e3, 5), "X1_ohm_km": round(X1_ohm_m * 1e3, 5),
            "C1_uF_km": round(C1_uF_km, 4), "L1_mH_km": round(L1_mH_km, 4),
            "B1_uS_km": round(B1_S_m * 1e6, 3), "R0_ohm_km": round(R0_ohm_m * 1e3, 5),
            "X0_ohm_km": round(X0_ohm_m * 1e3, 5), "Zc_ohm": round(Zc_ohm, 2),
            "v_km_ms": round(v_km_ms, 2), "tau_us": round(tau_us, 2),
            "Ic_per_circuit_A": round(Ic_per_circuit_A, 2), "Ic_total_A": round(Ic_total_A, 2),
            "Qc_per_circuit_MVAr": round(Qc_per_circuit_VAr * 1e-6, 2), "Qc_total_MVAr": round(Qc_total_MVAr, 2),
            "De_m": round(De_m, 1), "SIL_MW": round(SIL_MW, 1),
        },
        checks=checks, formula_trace=formula_trace, remediations=remediations, warnings=warnings,
        conclusion_vi=conclusion,
        downstream_exports={
            "route_type": inp.route_type, "S_cond_mm2": inp.section_mm2, "conductor_material": inp.conductor_material,
            "R1_ohm_km": round(R1_ohm_m * 1e3, 5), "X1_ohm_km": round(X1_ohm_m * 1e3, 5),
            "C1_uF_km": round(C1_uF_km, 4), "Zc_ohm": round(Zc_ohm, 2), "tau_us": round(tau_us, 2), "Qc_total_MVAr": round(Qc_total_MVAr, 2),
        },
    )


def sweep_m01(req: SweepRequest) -> SweepResponse:
    base = M01Input(**req.base_inputs)
    xs = [req.x_min + i * (req.x_max - req.x_min) / (req.steps - 1) for i in range(req.steps)]
    qc_vals, ic_vals, tau_vals, zc_vals = [], [], [], []
    for x in xs:
        d = base.model_dump()
        d[req.param_x] = max(0.001, x)
        r = calculate_m01(M01Input(**d))
        qc_vals.append(r.outputs["Qc_total_MVAr"])
        ic_vals.append(r.outputs["Ic_total_A"])
        tau_vals.append(r.outputs["tau_us"])
        zc_vals.append(r.outputs["Zc_ohm"])
    limit_qc = 100.0 if base.Un_kV >= 220.0 else 15.0
    x_r = [round(x, 3) for x in xs]
    return SweepResponse(
        module_id="M01", chart_title=f"1. Tương quan Công suất điện dung Qc & Dòng Ic theo {req.param_x}",
        x_label=req.param_x, y_label="Qc (MVAr) / Ic (A)", x_values=x_r,
        series=[SweepSeries(name="Qc tổng (MVAr)", unit="MVAr", data=qc_vals, color="#2563eb"), SweepSeries(name="Dòng điện dung Ic (A)", unit="A", data=ic_vals, color="#10b981")],
        thresholds=[SweepThreshold(name="Ngưỡng kháng bù Qc", value=limit_qc, unit="MVAr", color="#f59e0b")],
        extra_charts=[
            {
                "title": f"2. Thời gian truyền sóng τ (μs) & Tổng trở sóng Zc (Ω) theo {req.param_x}",
                "x_label": req.param_x, "y_label": "τ (μs) / Zc (Ω)", "x_values": x_r,
                "series": [
                    {"name": "Thời gian truyền sóng τ (μs)", "data": tau_vals, "color": "#7c3aed"},
                    {"name": "Tổng trở sóng Zc (Ω)", "data": zc_vals, "color": "#0284c7"},
                ],
                "thresholds": [],
            }
        ],
    )
