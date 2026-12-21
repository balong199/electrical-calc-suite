"""
WB10 / M10 — Renewable Energy & DPPA Financial / Economic Model (6 Configurations).
Fixes BUG-14: strictly separates FCFF, FCFE, ECF (SCF=0.90), Brent/Bisection IRR returning None + warning (0 NaN).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field
from scipy.optimize import brentq

from app.core.standards_db import VIETNAM_DPPA_STANDARDS
from app.core.response_models import (
    CheckItem, FormulaStep, ModuleCalcResponse, RemediationTier,
    SweepRequest, SweepResponse, SweepSeries, SweepThreshold,
    safe_div,
)

CONFIG_IDS = ["only_wind", "only_solar", "wind_solar", "solar_bess", "wind_solar_bess", "wind_bess"]
CONFIG_LABELS = {
    "only_wind": "Case 1: Only Wind",
    "only_solar": "Case 2: Only Solar",
    "wind_solar": "Case 3: Wind + Solar",
    "solar_bess": "Case 4: Solar + BESS",
    "wind_solar_bess": "Case 5: Wind + Solar + BESS",
    "wind_bess": "Case 6: Wind + BESS",
}


class M10Input(BaseModel):
    config_id: Literal["only_wind", "only_solar", "wind_solar", "solar_bess", "wind_solar_bess", "wind_bess"] = Field("only_wind")
    P_wind_MW: float = Field(50.0, ge=0)
    P_solar_MW: float = Field(0.0, ge=0)
    E_bess_MWh: float = Field(0.0, ge=0)
    capex_wind_MUSD_MW: float = Field(1.22, gt=0)
    capex_solar_MUSD_MW: float = Field(0.68, gt=0)
    capex_bess_MUSD_MWh: float = Field(0.24, gt=0)
    svg_capex_MUSD: float = Field(0.0, ge=0)
    bess_rep_ratio_yr10: float = Field(0.45, ge=0, le=1.0)
    cf_wind_pct: float = Field(38.5, ge=0, le=70.0)
    cf_solar_pct: float = Field(19.5, ge=0, le=35.0)
    yield_scenario: Literal["P50", "P75", "P90"] = Field("P50")
    k_loss_pct: float = Field(2.0, ge=0, le=25.0)
    curtailment_pct: float = Field(3.0, ge=0, le=50.0)
    k_deg_pct_yr: float = Field(0.5, ge=0, le=3.0)
    dppa_price_USD_MWh: float = Field(84.95, ge=0)
    opex_pct_capex: float = Field(2.0, ge=0, le=15.0)
    debt_ratio_pct: float = Field(70.0, ge=0, le=90.0)
    interest_rate_pct: float = Field(7.2, ge=0, le=20.0)
    loan_tenor_yr: int = Field(12, ge=1, le=20)
    Re_pct: float = Field(12.0, gt=0, le=30.0)
    use_cit_incentive: bool = Field(True)
    scf: float = Field(0.90, gt=0.5, le=1.2)
    economic_discount_pct: float = Field(10.0, gt=0, le=25.0)
    grid_displaced_USD_MWh: float = Field(92.0, ge=0)
    project_life_yr: int = Field(20, ge=10, le=30)


def _cit_rate(yr: int, inc: bool) -> float:
    if not inc:
        return VIETNAM_DPPA_STANDARDS["cit_standard_rate"]
    for y0, y1, rate in VIETNAM_DPPA_STANDARDS["cit_incentive_schedule"]:
        if y0 <= yr <= y1:
            return rate
    return 0.20


def solve_irr_brent(cashflows: List[float]) -> Optional[float]:
    if not cashflows or len(cashflows) < 2:
        return None
    if not (any(c < -1e-9 for c in cashflows) and any(c > 1e-9 for c in cashflows)):
        return None

    def npv(r: float) -> float:
        return sum(cf / ((1.0 + r) ** t) for t, cf in enumerate(cashflows))

    grid = [-0.45, -0.25, -0.10, -0.02, 0.0, 0.05, 0.10, 0.15, 0.25, 0.40, 0.70, 1.20, 2.50, 5.0]
    vals = [npv(g) for g in grid]
    for i in range(len(grid) - 1):
        if vals[i] == 0.0:
            return grid[i]
        if vals[i] * vals[i + 1] < 0.0:
            try:
                root = brentq(npv, grid[i], grid[i + 1], xtol=1e-9, maxiter=200)
                if math.isfinite(root):
                    return float(root)
            except Exception:
                continue
    return None


def _sim(inp: M10Input, Pw: float, Ps: float, Eb: float, cm: float = 1.0, ym: float = 1.0, pm: float = 1.0, idel: float = 0.0, cdel: float = 0.0) -> Dict[str, Any]:
    capex = (Pw * inp.capex_wind_MUSD_MW + Ps * inp.capex_solar_MUSD_MW + Eb * inp.capex_bess_MUSD_MWh + inp.svg_capex_MUSD) * cm
    eff_curt = max(0.0, min(95.0, (inp.curtailment_pct + cdel) * (0.5 if Eb > 0 else 1.0)))
    p_fac = {"P50": 1.00, "P75": 0.94, "P90": 0.89}[inp.yield_scenario]
    e_gross1 = (Pw * 8760.0 * (inp.cf_wind_pct / 100.0) + Ps * 8760.0 * (inp.cf_solar_pct / 100.0)) * p_fac * ym
    net_fac = (1.0 - inp.k_loss_pct / 100.0) * (1.0 - eff_curt / 100.0)
    bess_up = 1.04 if Eb > 0 else 1.0

    dr = inp.debt_ratio_pct / 100.0
    er = 1.0 - dr
    rd = max(0.0, (inp.interest_rate_pct + idel) / 100.0)
    re = inp.Re_pct / 100.0
    wacc = er * re + dr * rd * (1.0 - (0.08 if inp.use_cit_incentive else 0.20))

    c_dev, c_xd = 0.15 * capex, 0.85 * capex
    debt_bal = capex * dr
    ann_prin = safe_div(debt_bal, inp.loan_tenor_yr)
    ann_dep = safe_div(capex, inp.project_life_yr)
    ann_opex = capex * (inp.opex_pct_capex / 100.0)

    fcff, fcfe, ecf = [-c_dev, -c_xd], [-c_dev * er, -c_xd * er], [-c_dev * inp.scf, -c_xd * inp.scf]
    cum_fcff = [-c_dev, -(c_dev + c_xd)]
    dscr_list: List[float] = []
    pv_c_lcoe = c_dev + c_xd / (1.0 + wacc)
    pv_e = pv_ben = 0.0
    pv_cost_bc = pv_c_lcoe
    co2_f = VIETNAM_DPPA_STANDARDS["co2_emission_factor_t_per_mwh"]
    co2_p = VIETNAM_DPPA_STANDARDS["co2_shadow_price_usd_per_t"]

    for yr in range(1, inp.project_life_yr + 1):
        e_net = e_gross1 * net_fac * ((1.0 - inp.k_deg_pct_yr / 100.0) ** (yr - 1))
        rev = e_net * (inp.dppa_price_USD_MWh * pm * bess_up) * 1e-6
        bess_rep = (Eb * inp.capex_bess_MUSD_MWh * inp.bess_rep_ratio_yr10) if (Eb > 0 and yr == 10) else 0.0
        ebitda = rev - ann_opex
        ebit = ebitda - ann_dep
        tr = _cit_rate(yr, inp.use_cit_incentive)
        t_fcff = max(0.0, ebit) * tr
        cf1 = ebitda - t_fcff - bess_rep
        fcff.append(cf1)
        cum_fcff.append(cum_fcff[-1] + cf1)

        if yr <= inp.loan_tenor_yr and debt_bal > 1e-9:
            intr = debt_bal * rd
            prin = min(debt_bal, ann_prin)
            debt_bal -= prin
        else:
            intr = prin = 0.0
        t_fcfe = max(0.0, ebit - intr) * tr
        fcfe.append(ebitda - t_fcfe - intr - prin - bess_rep)
        if intr + prin > 1e-9:
            dscr_list.append(safe_div(ebitda - t_fcfe, intr + prin))

        ecf.append((e_net * inp.grid_displaced_USD_MWh + e_net * co2_f * co2_p) * 1e-6 - (ann_opex + bess_rep) * inp.scf)
        df = (1.0 + wacc) ** (yr + 1)
        pv_c_lcoe += (ann_opex + bess_rep) / df
        pv_e += e_net / df
        pv_ben += rev / df
        pv_cost_bc += (ann_opex + t_fcff + bess_rep) / df

    pf, ef, ec = solve_irr_brent(fcff), solve_irr_brent(fcfe), solve_irr_brent(ecf)
    payback = None
    for i in range(2, len(cum_fcff)):
        if cum_fcff[i] >= 0.0:
            payback = round((i - 2) + safe_div(-cum_fcff[i - 1], cum_fcff[i] - cum_fcff[i - 1]), 2)
            break

    return {
        "capex_MUSD": round(capex, 2), "wacc_pct": round(wacc * 100.0, 2),
        "e_net_yr1_GWh": round(e_gross1 * net_fac * 1e-3, 2),
        "project_firr_pct": round(pf * 100.0, 2) if pf is not None else None,
        "equity_firr_pct": round(ef * 100.0, 2) if ef is not None else None,
        "eirr_pct": round(ec * 100.0, 2) if ec is not None else None,
        "project_npv_MUSD": round(sum(c / ((1.0 + wacc) ** t) for t, c in enumerate(fcff)), 2),
        "equity_npv_MUSD": round(sum(c / ((1.0 + re) ** t) for t, c in enumerate(fcfe)), 2),
        "econ_npv_MUSD": round(sum(c / ((1.0 + inp.economic_discount_pct / 100.0) ** t) for t, c in enumerate(ecf)), 2),
        "lcoe_USD_MWh": round(safe_div(pv_c_lcoe * 1e6, pv_e), 2),
        "bc_ratio": round(safe_div(pv_ben, pv_cost_bc), 3),
        "dscr_min": round(min(dscr_list), 2) if dscr_list else None,
        "payback_yr": payback,
        "cum_fcff_MUSD": [round(v, 2) for v in cum_fcff],
        "fcff_MUSD": [round(v, 2) for v in fcff],
        "fcfe_MUSD": [round(v, 2) for v in fcfe],
        "ecf_MUSD": [round(v, 2) for v in ecf],
    }


def _cfg_cap(cid: str, ref: float) -> tuple[float, float, float]:
    return {
        "only_wind": (ref, 0.0, 0.0), "only_solar": (0.0, ref, 0.0),
        "wind_solar": (ref * 0.6, ref * 0.4, 0.0), "solar_bess": (0.0, ref, ref * 0.4),
        "wind_solar_bess": (ref * 0.5, ref * 0.5, ref * 0.4), "wind_bess": (ref, 0.0, ref * 0.4),
    }[cid]


def calculate_m10(inp: M10Input) -> ModuleCalcResponse:
    warnings: List[str] = []
    base = _sim(inp, inp.P_wind_MW, inp.P_solar_MW, inp.E_bess_MWh)
    if base["project_firr_pct"] is None:
        warnings.append("Không hoàn vốn (Project FIRR = null): Dòng tiền FCFF không đổi dấu.")
    if base["equity_firr_pct"] is None:
        warnings.append("Không hoàn vốn CSH (Equity FIRR = null): Dòng tiền FCFE không đổi dấu.")

    ref_mw = max(10.0, inp.P_wind_MW + inp.P_solar_MW)
    six = []
    for cid in CONFIG_IDS:
        pw, ps, eb = _cfg_cap(cid, ref_mw)
        s = _sim(inp, pw, ps, eb)
        six.append({"config_id": cid, "label": CONFIG_LABELS[cid], "project_firr_pct": s["project_firr_pct"], "equity_firr_pct": s["equity_firr_pct"], "eirr_pct": s["eirr_pct"], "lcoe_USD_MWh": s["lcoe_USD_MWh"], "project_npv_MUSD": s["project_npv_MUSD"]})

    bf = base["project_firr_pct"] or 0.0
    tornado = []
    for lbl, lk, hk in [
        ("Giá bán DPPA (±10%)", {"pm": 0.90}, {"pm": 1.10}),
        ("Sản lượng điện (±10%)", {"ym": 0.90}, {"ym": 1.10}),
        ("CAPEX đầu tư (±10%)", {"cm": 1.10}, {"cm": 0.90}),
        ("Lãi suất vay (±1%)", {"idel": 1.0}, {"idel": -1.0}),
        ("Curtailment (±3%)", {"cdel": 3.0}, {"cdel": -3.0}),
    ]:
        rl = _sim(inp, inp.P_wind_MW, inp.P_solar_MW, inp.E_bess_MWh, **lk)["project_firr_pct"]
        rh = _sim(inp, inp.P_wind_MW, inp.P_solar_MW, inp.E_bess_MWh, **hk)["project_firr_pct"]
        tornado.append({"driver": lbl, "low_firr_pct": rl, "high_firr_pct": rh, "delta_low": round(rl - bf, 2) if rl is not None else None, "delta_high": round(rh - bf, 2) if rh is not None else None})

    pf, ef, ec, dscr = base["project_firr_pct"], base["equity_firr_pct"], base["eirr_pct"], base["dscr_min"]
    checks = [
        CheckItem(code="WB10-PFIRR", name="Project FIRR (FCFF) > WACC", value=pf, limit=base["wacc_pct"], unit="%", utilization_pct=round(safe_div(pf or 0.0, max(base["wacc_pct"], 0.1)) * 100.0, 1), status="PASS" if (pf is not None and pf > base["wacc_pct"]) else "FAIL", standard="Luật ĐL 61/2024 / TT 12/2025", message=f"Project FIRR = {pf}% vs WACC = {base['wacc_pct']}%." if pf is not None else "Không hoàn vốn."),
        CheckItem(code="WB10-EFIRR", name="Equity FIRR (FCFE) > Re", value=ef, limit=inp.Re_pct, unit="%", utilization_pct=round(safe_div(ef or 0.0, inp.Re_pct) * 100.0, 1), status="PASS" if (ef is not None and ef > inp.Re_pct) else "FAIL", standard="NĐ 57/2025/NĐ-CP (DPPA)", message=f"Equity FIRR = {ef}% vs Re = {inp.Re_pct}%." if ef is not None else "Không hoàn vốn CSH."),
        CheckItem(code="WB10-EIRR", name="EIRR Kinh tế Quốc dân (SCF=0.90) > i_k", value=ec, limit=inp.economic_discount_pct, unit="%", utilization_pct=round(safe_div(ec or 0.0, inp.economic_discount_pct) * 100.0, 1), status="PASS" if (ec is not None and ec > inp.economic_discount_pct) else "FAIL", standard="World Bank / ADB (BUG-14)", message=f"EIRR = {ec}% vs i_k = {inp.economic_discount_pct}%." if ec is not None else "EIRR không hội tụ dương."),
        CheckItem(code="WB10-DSCR", name="Hệ số trả nợ tối thiểu DSCR_min ≥ 1.20", value=dscr, limit=1.20, unit="x", utilization_pct=round(safe_div(1.20, max(dscr or 0.01, 0.01)) * 100.0, 1), status="PASS" if (dscr is None or dscr >= 1.20) else "FAIL", standard="Project Finance", message=f"DSCR_min = {dscr}x." if dscr is not None else "Không vay vốn."),
    ]

    remediations: List[RemediationTier] = []
    if any(c.status == "FAIL" for c in checks):
        remediations = [
            RemediationTier(level=1, title="Tối ưu giá hợp đồng DPPA & giảm tổn thất k_loss", description="Đàm phán giá DPPA trực tiếp với khách hàng lớn và giảm tổn thất mạng thu gom.", action_params={"dppa_price_USD_MWh": round(inp.dppa_price_USD_MWh * 1.12, 1)}),
            RemediationTier(level=2, title="Kéo dài kỳ hạn vay (15 năm) & tiếp cận vốn xanh", description="Hạ lãi suất vay thương mại bằng nguồn tín dụng xanh JETP/ADB cải thiện DSCR.", action_params={"loan_tenor_yr": 15, "interest_rate_pct": max(5.0, inp.interest_rate_pct - 1.2)}),
            RemediationTier(level=3, title="Chuyển sang cấu hình Hybrid Wind + Solar + BESS", description="Giảm Curtailment và tăng doanh thu giờ cao điểm bằng BESS.", action_params={"config_id": "wind_solar_bess"}),
        ]

    formula_trace = [
        FormulaStep(step="1. Dòng tiền FCFF & FCFE 22 kỳ (Fix BUG-14)", latex=r"\text{FCFF}_t=\text{EBITDA}_t-T_{\text{unlev}}-\text{CAPEX}_t, \quad \text{FCFE}_t=\text{EBITDA}_t-T_{\text{lev}}-\text{DS}_t-\text{Eq}_t", substituted=rf"\text{{PFIRR}}={pf}\%, \ \text{{EFIRR}}={ef}\%, \ \text{{LCOE}}={base['lcoe_USD_MWh']}\text{{ USD/MWh}}", result=f"PFIRR={pf}% | EFIRR={ef}%", standard="NĐ 57/2025 / Brent IRR"),
        FormulaStep(step="2. Dòng tiền Kinh tế ECF (SCF = 0.90)", latex=r"\text{ECF}_t=E_t(P_{\text{grid}}+f_{\text{CO2}}P_{\text{CO2}})-\text{SCF}\cdot(\text{CAPEX}_t+\text{OPEX}_t)", substituted=rf"\text{{EIRR}}={ec}\%, \ \text{{ENPV}}={base['econ_npv_MUSD']}\text{{ MUSD}}", result=f"EIRR={ec}% | B/C={base['bc_ratio']}", standard="World Bank / ADB"),
    ]

    overall: Literal["PASS", "WARN", "FAIL"] = "FAIL" if any(c.status == "FAIL" for c in checks) else "PASS"
    conclusion = (
        f"Cấu hình {CONFIG_LABELS[inp.config_id]} (TMĐT {base['capex_MUSD']} MUSD, LCOE = {base['lcoe_USD_MWh']} USD/MWh): Project FIRR = {pf}%, Equity FIRR = {ef}%, EIRR = {ec}%, Payback = {base['payback_yr']} năm. "
        + ("KẾT LUẬN: DỰ ÁN KHẢ THI về cả tài chính (FIRR > WACC, EFIRR > Re) và kinh tế quốc dân (EIRR > 10%)." if overall == "PASS" else "KẾT LUẬN: CHƯA KHẢ THI — cần tối ưu giá DPPA, cơ cấu vốn vay hoặc cấu hình Hybrid.")
    )

    return ModuleCalcResponse(
        module_id="M10", wb_id="WB10", module_name="Kinh tế – Tài chính NLTT & DPPA 6 Cấu hình", overall_status=overall,
        outputs={"config_id": inp.config_id, "config_label": CONFIG_LABELS[inp.config_id], **base, "six_configs": six, "tornado": tornado},
        checks=checks, formula_trace=formula_trace, remediations=remediations, warnings=warnings, conclusion_vi=conclusion,
    )


def sweep_m10(req: SweepRequest) -> SweepResponse:
    base = M10Input(**req.base_inputs)
    res = calculate_m10(base)
    six, tornado, cum = res.outputs["six_configs"], res.outputs["tornado"], res.outputs["cum_fcff_MUSD"]
    periods = ["Dev", "XD"] + [f"N{i}" for i in range(1, base.project_life_yr + 1)]
    return SweepResponse(
        module_id="M10", chart_title="So sánh 6 Cấu hình NLTT/DPPA (Project FIRR, Equity FIRR, EIRR)",
        x_label="Cấu hình", y_label="Tỷ suất hoàn vốn (%)", x_values=list(range(1, 7)),
        series=[
            SweepSeries(name="Project FIRR (%)", unit="%", data=[c["project_firr_pct"] for c in six], color="#2563eb", series_type="bar"),
            SweepSeries(name="Equity FIRR (%)", unit="%", data=[c["equity_firr_pct"] for c in six], color="#10b981", series_type="bar"),
            SweepSeries(name="EIRR (%)", unit="%", data=[c["eirr_pct"] for c in six], color="#f59e0b", series_type="bar"),
        ],
        thresholds=[SweepThreshold(name=f"WACC {res.outputs['wacc_pct']}%", value=res.outputs["wacc_pct"], unit="%", color="#2563eb"), SweepThreshold(name=f"Re {base.Re_pct}%", value=base.Re_pct, unit="%", color="#ef4444")],
        extra_charts=[
            {"title": "Biểu đồ Tornado — Độ nhạy Project FIRR (%)", "x_label": "Biến", "y_label": "FIRR (%)", "x_values": [t["driver"] for t in tornado], "series": [{"name": "Bất lợi", "data": [t["low_firr_pct"] for t in tornado], "color": "#ef4444", "series_type": "bar"}, {"name": "Thuận lợi", "data": [t["high_firr_pct"] for t in tornado], "color": "#16a34a", "series_type": "bar"}], "thresholds": [{"name": "Cơ sở", "value": res.outputs["project_firr_pct"] or 0.0, "color": "#2563eb"}]},
            {"title": f"Dòng tiền tích lũy FCFF 22 kỳ (Hoàn vốn: {res.outputs['payback_yr']} năm)", "x_label": "Kỳ", "y_label": "MUSD", "x_values": periods, "series": [{"name": "FCFF Tích lũy", "data": cum, "color": "#2563eb"}], "thresholds": [{"name": "Hòa vốn (0)", "value": 0.0, "color": "#16a34a"}]},
        ],
    )
