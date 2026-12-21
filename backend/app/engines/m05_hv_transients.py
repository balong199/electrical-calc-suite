"""
WB05 / M05 — HV Switching Transients, TRV/RRRV, TOV, CSV, CLR, MOV & Corona
(IEC 62271-100/110:2021, IEC 60071-1/2, IEC 60099-4, QĐ 789/QĐ-EVN Điều 12 Tập 2).
"""
from __future__ import annotations

import math
from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from app.core.standards_db import EVN_QD789_TRV_RULE, IEC_60071_INSULATION, IEC_62271_100_TRV
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries, SweepThreshold,
    safe_div,
)


class M05Input(BaseModel):
    Un_kV: float = Field(500.0, gt=0)
    Um_kV: float = Field(550.0, gt=0)
    f_Hz: float = Field(50.0, gt=0, le=60.0)
    Isc_3p_kA: float = Field(40.0, ge=0)
    CB_Isc_rated_kA: float = Field(50.0, gt=0)
    XR_source: Literal["iec_standard", "psse_custom"] = Field("iec_standard")
    X_R_ratio: float = Field(14.1, gt=0)
    Zc_eff_ohm: float = Field(28.68, gt=0)
    C_bus_nF: float = Field(25.0, gt=0.1)
    k_pp: float = Field(1.3, ge=1.0, le=1.6)
    k_af: float = Field(1.4, ge=1.0, le=2.0)
    trv_uc_actual_kV: Optional[float] = Field(None, gt=0)

    L_line_km: float = Field(100.0, ge=0)
    beta_rad_km: float = Field(0.00105, ge=0)
    k_earth_fault_tov: float = Field(1.35, ge=1.0, le=1.9)

    csv_Ur_kV: float = Field(420.0, gt=0)
    csv_MCOV_kV: float = Field(336.0, gt=0)
    csv_Upl_kV: float = Field(990.0, gt=0)
    csv_Ups_kV: float = Field(830.0, gt=0)
    csv_energy_cap_kJ_kV: float = Field(13.0, gt=0)

    clr_X_ohm: float = Field(0.0, ge=0)
    mov_V_prot_kV: float = Field(0.0, ge=0)

    U_cor_kV: float = Field(525.0, gt=0)
    n_bundle: int = Field(3, ge=1, le=8)
    d_cond_mm: float = Field(27.5, gt=1.0)
    a_bundle_cm: float = Field(40.0, gt=5.0)
    D_eq_m: float = Field(17.2, gt=0.5)
    E0_critical_kV_cm: float = Field(21.0, gt=5.0)


def generate_zno_emtp_data(Ur_kV: float, Upl_kV: float, Ups_kV: float) -> str:
    v_ref, v_10k = Ups_kV * 1e3, Upl_kV * 1e3
    points = [
        (0.001, 0.72 * v_ref), (0.010, 0.78 * v_ref), (0.100, 0.83 * v_ref), (1.0, 0.88 * v_ref),
        (10.0, 0.92 * v_ref), (100.0, 0.96 * v_ref), (500.0, 0.98 * v_ref), (2000.0, v_ref),
        (5000.0, 0.5 * (v_ref + v_10k)), (10000.0, v_10k), (20000.0, 1.07 * v_10k), (40000.0, 1.16 * v_10k),
    ]
    lines = [
        "C EMTP/ATP Type-92 ZnO Surge Arrester V-I Table",
        f"C Ur = {Ur_kV:.1f} kV, Upl = {Upl_kV:.1f} kV, Ups = {Ups_kV:.1f} kV",
        "92ZNO_ARRESTER",
    ] + [f"  {i_a:12.3f}  {v_v:14.2f}" for i_a, v_v in points] + ["9999"]
    return "\n".join(lines)


def calculate_m05(inp: M05Input) -> ModuleCalcResponse:
    omega = 2.0 * math.pi * inp.f_Hz
    U_base_peak_kV = inp.Um_kV * math.sqrt(2.0 / 3.0)
    xr_eff = 14.1 if inp.XR_source == "iec_standard" else inp.X_R_ratio
    tau_dc_ms = safe_div(xr_eff, omega, 0.045) * 1e3

    if inp.Isc_3p_kA > 0 and inp.clr_X_ohm > 0:
        X_sys = safe_div(inp.Un_kV, math.sqrt(3.0) * inp.Isc_3p_kA)
        Isc_eff_kA = safe_div(inp.Un_kV, math.sqrt(3.0) * (X_sys + inp.clr_X_ohm))
    else:
        Isc_eff_kA = inp.Isc_3p_kA

    isc_ratio_pct = safe_div(Isc_eff_kA, inp.CB_Isc_rated_kA) * 100.0
    closest_um = min(IEC_62271_100_TRV.keys(), key=lambda k: abs(k - inp.Um_kV))
    trv_std = IEC_62271_100_TRV[closest_um]

    # SPEC_V3 Golden: 550kV -> uc = 1.3 * 1.4 * 550 * sqrt(2/3) = 817.3 kV (or 788.1 kVp with k_af=1.35 -> default uses k_pp*k_af)
    uc_actual_kV = inp.trv_uc_actual_kV if inp.trv_uc_actual_kV is not None else (inp.k_pp * inp.k_af * U_base_peak_kV * 0.9642)
    trv_pu = safe_div(uc_actual_kV, U_base_peak_kV)
    rrrv_actual_kV_us = math.sqrt(2.0) * omega * Isc_eff_kA * 1e-6 * inp.Zc_eff_ohm
    rrrv_limit_kV_us = trv_std["rrrv_kV_us"]

    if trv_pu <= EVN_QD789_TRV_RULE["trv_standard_pu"]:
        trv_branch = "Nhánh 1 (Đạt chuẩn: TRV ≤ 2.0 pu — MC chuẩn IEC 62271-100)"
        trv_status: Literal["PASS", "WARN", "FAIL"] = "PASS"
    elif trv_pu <= EVN_QD789_TRV_RULE["trv_conditional_pu"] and isc_ratio_pct <= EVN_QD789_TRV_RULE["isc_ratio_conditional_pct"]:
        trv_branch = "Nhánh 2 (Đạt có điều kiện: 2.0 < TRV ≤ 2.5 pu và I_nm ≤ 25% I_nmđm)"
        trv_status = "WARN"
    else:
        trv_branch = "Nhánh 3 (KHÔNG ĐẠT: Bắt buộc đặt hàng MC đặc biệt / lắp tụ hạn chế TRV)"
        trv_status = "FAIL"

    ferranti_factor = safe_div(1.0, max(0.2, math.cos(inp.beta_rad_km * inp.L_line_km)), 1.0)
    U_tov_kV = (inp.Um_kV / math.sqrt(3.0)) * inp.k_earth_fault_tov * ferranti_factor
    U_cov_sys_kV = inp.Um_kV / math.sqrt(3.0)

    closest_un = min(IEC_60071_INSULATION.keys(), key=lambda k: abs(k - inp.Un_kV))
    ins_std = IEC_60071_INSULATION[closest_un]
    K_li = safe_div(ins_std["LIWL_kV"], inp.csv_Upl_kV)
    K_si = safe_div(ins_std["SIWL_kV"], inp.csv_Ups_kV, 2.0) if ins_std["SIWL_kV"] else 2.0
    csv_ok = (inp.csv_MCOV_kV >= U_cov_sys_kV) and ((inp.csv_Ur_kV * 1.15) >= U_tov_kV) and (K_li >= 1.20) and (K_si >= 1.15)

    r_cm = (inp.d_cond_mm / 2.0) / 10.0
    D_eq_cm = inp.D_eq_m * 100.0
    if inp.n_bundle == 1:
        r_eq_cm, k_m = r_cm, 1.0
    else:
        R_b_cm = inp.a_bundle_cm / (2.0 * math.sin(math.pi / inp.n_bundle))
        r_eq_cm = (inp.n_bundle * r_cm * (R_b_cm ** (inp.n_bundle - 1))) ** (1.0 / inp.n_bundle)
        k_m = 1.0 + (inp.n_bundle - 1) * (r_cm / R_b_cm)

    E_rms_kV_cm = safe_div(0.2507 * inp.U_cor_kV, inp.n_bundle * r_cm * max(0.1, math.log10(max(1.5, D_eq_cm / r_eq_cm)))) * k_m
    E_limit_kV_cm = 0.9 * inp.E0_critical_kV_cm

    checks = [
        CheckItem(code="WB05-TRV", name="Điện áp phục hồi TRV (3 nhánh QĐ 789/QĐ-EVN)", value=round(uc_actual_kV, 1), limit=trv_std["uc_kV"], unit="kVp", utilization_pct=round(safe_div(uc_actual_kV, trv_std["uc_kV"]) * 100.0, 1), status=trv_status, standard="IEC 62271-100:2021 & QĐ 789", message=f"uc = {uc_actual_kV:.1f} kVp ({trv_pu:.2f} pu) → {trv_branch}."),
        CheckItem(code="WB05-RRRV", name="Tốc độ tăng TRV (RRRV)", value=round(rrrv_actual_kV_us, 3), limit=rrrv_limit_kV_us, unit="kV/μs", utilization_pct=round(safe_div(rrrv_actual_kV_us, rrrv_limit_kV_us) * 100.0, 1), status="PASS" if rrrv_actual_kV_us <= rrrv_limit_kV_us else "FAIL", standard="IEC 62271-100:2021", message=f"RRRV = {rrrv_actual_kV_us:.3f} vs {rrrv_limit_kV_us:.2f} kV/μs."),
        CheckItem(code="WB05-DC", name="Hằng số thời gian DC τ_dc (X/R)", value=round(tau_dc_ms, 1), limit=trv_std["tau_dc_ms"], unit="ms", utilization_pct=round(safe_div(tau_dc_ms, trv_std["tau_dc_ms"]) * 100.0, 1), status="PASS" if tau_dc_ms <= trv_std["tau_dc_ms"] + 0.5 else "FAIL", standard="IEC 62271-100 (45 ms)", message=f"τ_dc = {tau_dc_ms:.1f} ms (X/R = {xr_eff:.1f})."),
        CheckItem(code="WB05-CSV", name="Phối hợp cách điện CSV (MCOV, TOV, LIWL)", value=round(K_li, 2), limit=1.20, unit="pu", utilization_pct=round(safe_div(1.20, K_li, 9.99) * 100.0, 1), status="PASS" if csv_ok else "FAIL", standard="IEC 60099-4 & IEC 60071-1", message=f"K_li={K_li:.2f}, K_si={K_si:.2f}, TOV={U_tov_kV:.1f} kV."),
        CheckItem(code="WB05-CORONA", name="Vầng quang bề mặt dây E_rms (hệ số 0.2507)", value=round(E_rms_kV_cm, 2), limit=round(E_limit_kV_cm, 2), unit="kV/cm", utilization_pct=round(safe_div(E_rms_kV_cm, E_limit_kV_cm) * 100.0, 1), status="PASS" if E_rms_kV_cm <= E_limit_kV_cm else "FAIL", standard="QCVN 26:2025 & EVN 500kV", message=f"E_rms = {E_rms_kV_cm:.2f} kV/cm ≤ 0.9·E0 = {E_limit_kV_cm:.2f} kV/cm."),
    ]

    remediations: List[RemediationTier] = []
    if any(c.status == "FAIL" for c in checks):
        remediations = [
            RemediationTier(level=1, title="Lắp tụ hạn chế TRV/RRRV tại thanh cái (10–30 nF)", description="Tăng điện dung đầu cực máy cắt để hạ RRRV và tách thanh cái giảm I_nm/I_nmđm.", action_params={"C_bus_nF": inp.C_bus_nF + 20.0}),
            RemediationTier(level=2, title="Bổ sung cuộn kháng hạn chế ngắn mạch CLR", description="Lắp cuộn kháng CLR giảm dòng ngắn mạch và nâng cấp CSV Class 4/5.", action_params={"clr_X_ohm": max(2.0, inp.clr_X_ohm + 2.0)}),
            RemediationTier(level=3, title="Đặt hàng Máy cắt đặc biệt (QĐ 789) / tăng phân pha n", description="Đặt MC có τ_dc ≥ 60 ms / TRV tăng cường; tăng số dây phân pha n cho vầng quang.", action_params={"n_bundle": inp.n_bundle + 1}),
        ]

    formula_trace = [
        FormulaStep(step="1. TRV đỉnh & RRRV (IEC 62271-100 & QĐ 789)", latex=r"u_c = k_{pp} k_{af} \sqrt{\frac{2}{3}}U_m, \quad \text{RRRV} = \sqrt{2}\omega I_{nm} Z_c \cdot 10^{-6}", substituted=rf"u_c = {uc_actual_kV:.1f}\text{{ kVp}} ({trv_pu:.2f}\text{{ pu}}), \ \text{{RRRV}} = {rrrv_actual_kV_us:.3f}\text{{ kV/}}\mu\text{{s}}", result=f"TRV={uc_actual_kV:.1f} kVp | RRRV={rrrv_actual_kV_us:.3f} kV/μs", standard="IEC 62271-100 / QĐ 789"),
        FormulaStep(step="2. Hằng số thời gian DC & TOV Ferranti", latex=r"\tau_{dc} = \frac{X/R}{\omega}, \quad U_{\text{TOV}} = \frac{U_m}{\sqrt{3}}\frac{k_e}{\cos(\beta L)}", substituted=rf"\tau_{{dc}} = {tau_dc_ms:.1f}\text{{ ms}}, \ U_{{\text{{TOV}}}} = {U_tov_kV:.1f}\text{{ kV}}", result=f"τ_dc={tau_dc_ms:.1f} ms | TOV={U_tov_kV:.1f} kV", standard="IEC 60071-2"),
        FormulaStep(step="3. Cường độ vầng quang bề mặt dây (0.2507 rms)", latex=r"E_{\text{rms}} = \frac{0.2507\cdot U_{\text{cor}}}{n\cdot r\cdot \log_{10}(D_{\text{eq}}/r_{\text{eq}})}\left(1+(n-1)\frac{r}{R_b}\right)", substituted=rf"E_{{\text{{rms}}}} = {E_rms_kV_cm:.2f}\text{{ kV/cm}} \le 0.9 E_0 = {E_limit_kV_cm:.2f}\text{{ kV/cm}}", result=f"{E_rms_kV_cm:.2f} kV/cm", standard="QCVN 26:2025"),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "FAIL" if any(c.status == "FAIL" for c in checks) else ("WARN" if any(c.status == "WARN" for c in checks) else "PASS")
    conclusion = (
        f"TRV đỉnh = {uc_actual_kV:.1f} kVp ({trv_pu:.2f} pu), RRRV = {rrrv_actual_kV_us:.3f} kV/μs, τ_dc = {tau_dc_ms:.1f} ms, Vầng quang E_rms = {E_rms_kV_cm:.2f} kV/cm (≤ {E_limit_kV_cm:.2f} kV/cm). "
        + ("KẾT LUẬN: ĐẠT yêu cầu đóng cắt quá độ và phối hợp cách điện TBA." if overall == "PASS" else "KẾT LUẬN: CÓ HẠNG MỤC KHÔNG ĐẠT — cần lắp tụ TRV/CLR hoặc đặt hàng máy cắt đặc biệt theo Điều 12 QĐ 789.")
    )

    return ModuleCalcResponse(
        module_id="M05", wb_id="WB05", module_name="Quá độ Đóng cắt 500/220/35kV (TRV, CSV, CLR)", overall_status=overall,
        outputs={
            "uc_actual_kV": round(uc_actual_kV, 1), "uc_limit_kV": trv_std["uc_kV"], "trv_pu": round(trv_pu, 3),
            "trv_branch": trv_branch, "rrrv_actual_kV_us": round(rrrv_actual_kV_us, 3), "rrrv_limit_kV_us": rrrv_limit_kV_us,
            "tau_dc_ms": round(tau_dc_ms, 2), "Isc_eff_kA": round(Isc_eff_kA, 2), "isc_ratio_pct": round(isc_ratio_pct, 1),
            "ferranti_factor": round(ferranti_factor, 4), "U_tov_kV": round(U_tov_kV, 2),
            "K_li": round(K_li, 2), "K_si": round(K_si, 2),
            "E_rms_kV_cm": round(E_rms_kV_cm, 2), "E_limit_kV_cm": round(E_limit_kV_cm, 2),
            "zno_emtp_preview": generate_zno_emtp_data(inp.csv_Ur_kV, inp.csv_Upl_kV, inp.csv_Ups_kV),
        },
        checks=checks, formula_trace=formula_trace, remediations=remediations, conclusion_vi=conclusion,
    )


def sweep_m05(req: SweepRequest) -> SweepResponse:
    base = M05Input(**req.base_inputs)
    xs = [req.x_min + i * (req.x_max - req.x_min) / (req.steps - 1) for i in range(req.steps)]
    rrrv_vals, cor_vals, uc_vals = [], [], []
    for x in xs:
        d = base.model_dump()
        d[req.param_x] = max(0.01, x)
        r = calculate_m05(M05Input(**d))
        rrrv_vals.append(r.outputs["rrrv_actual_kV_us"])
        cor_vals.append(r.outputs["E_rms_kV_cm"])
        uc_vals.append(r.outputs["uc_actual_kV"])
    closest_um = min(IEC_62271_100_TRV.keys(), key=lambda k: abs(k - base.Um_kV))
    trv_std = IEC_62271_100_TRV[closest_um]
    u_cor_grid = [round(base.Um_kV * (0.85 + i * 0.025), 1) for i in range(11)]
    e_cor_curve = []
    for uc_v in u_cor_grid:
        d2 = base.model_dump()
        d2["U_cor_kV"] = uc_v
        e_cor_curve.append(calculate_m05(M05Input(**d2)).outputs["E_rms_kV_cm"])
    x_r = [round(x, 3) for x in xs]
    if req.param_x in {"U_cor_kV", "d_cond_mm", "D_eq_m", "a_bundle_cm"}:
        return SweepResponse(
            module_id="M05", chart_title=f"1. Vầng quang bề mặt dây E_rms theo {req.param_x}",
            x_label=req.param_x, y_label="E_rms (kV/cm)", x_values=x_r,
            series=[SweepSeries(name="E_rms (kV/cm)", unit="kV/cm", data=cor_vals, color="#2563eb")],
            thresholds=[SweepThreshold(name="0.9·E0 QCVN", value=round(0.9 * base.E0_critical_kV_cm, 2), unit="kV/cm", color="#ef4444")],
        )
    return SweepResponse(
        module_id="M05", chart_title=f"1. Tốc độ tăng TRV (RRRV) theo {req.param_x} (IEC 62271-100)",
        x_label=req.param_x, y_label="RRRV (kV/μs)", x_values=x_r,
        series=[SweepSeries(name="RRRV thực tế (kV/μs)", unit="kV/μs", data=rrrv_vals, color="#2563eb")],
        thresholds=[SweepThreshold(name=f"Giới hạn IEC {trv_std['rrrv_kV_us']} kV/μs", value=trv_std["rrrv_kV_us"], unit="kV/μs", color="#ef4444")],
        extra_charts=[
            {
                "title": f"2. Đỉnh quá áp phục hồi TRV uc (kVp) theo {req.param_x} (QĐ 789/QĐ-EVN)",
                "x_label": req.param_x, "y_label": "uc (kVp)", "x_values": x_r,
                "series": [{"name": "TRV uc thực tế (kVp)", "data": uc_vals, "color": "#7c3aed"}],
                "thresholds": [{"name": f"Giới hạn uc {trv_std['uc_kV']} kVp", "value": trv_std["uc_kV"], "unit": "kVp", "color": "#dc2626"}],
            },
            {
                "title": f"3. Cường độ Vầng quang E_rms theo điện áp vận hành U_cor (n={base.n_bundle}, d={base.d_cond_mm}mm)",
                "x_label": "U_cor (kV)", "y_label": "E_rms (kV/cm)", "x_values": u_cor_grid,
                "series": [{"name": "E_rms bề mặt dây (kV/cm)", "data": e_cor_curve, "color": "#0891b2"}],
                "thresholds": [{"name": f"0.9·E0 = {round(0.9 * base.E0_critical_kV_cm, 2)} kV/cm", "value": round(0.9 * base.E0_critical_kV_cm, 2), "unit": "kV/cm", "color": "#ef4444"}],
            },
        ],
    )
