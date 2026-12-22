"""
Excel-Sheet Workbench Builder v3.0.
Transforms any ModuleCalcResponse + input dict into authentic multi-tab Excel Sheets
mirroring the real Excel templates discovered in reference_library/01_excel_templates/.
Every input cell is directly editable; every formula cell exposes KaTeX for the fx Formula Bar.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.core.catalog_db import ACSR_CATALOG, INSULATOR_CATALOG, OPGW_CATALOG
from app.core.response_models import (
    ExcelCellModel,
    ExcelRowModel,
    ExcelSheetModel,
    ModuleCalcResponse,
)


def _cell_lbl(ref: str, text: Any, col_span: int = 1) -> ExcelCellModel:
    return ExcelCellModel(ref=ref, value=text, cell_type="label", col_span=col_span)


def _cell_in(
    ref: str,
    val: Any,
    field_key: str,
    unit: str = "",
    input_kind: str = "number",
    options: Optional[List[Dict[str, Any]]] = None,
) -> ExcelCellModel:
    return ExcelCellModel(
        ref=ref,
        value=val,
        unit=unit,
        cell_type="input",
        field_key=field_key,
        input_kind=input_kind,  # type: ignore[arg-type]
        options=options,
    )


def _cell_fx(
    ref: str,
    val: Any,
    unit: str = "",
    latex: Optional[str] = None,
    sub: Optional[str] = None,
    std: Optional[str] = None,
) -> ExcelCellModel:
    return ExcelCellModel(
        ref=ref,
        value=val,
        unit=unit,
        cell_type="formula",
        formula_latex=latex,
        substituted_latex=sub,
        standard=std,
    )


def _cell_st(ref: str, status: str, msg: str = "") -> ExcelCellModel:
    st = status if status in ("PASS", "WARN", "FAIL") else "PASS"
    return ExcelCellModel(
        ref=ref,
        value=st,
        cell_type="status",
        status=st,  # type: ignore[arg-type]
        substituted_latex=msg,
    )


def _group_row(row_num: int, title: str, col_span: int = 6) -> ExcelRowModel:
    return ExcelRowModel(
        row_id=f"grp_{row_num}",
        row_num=row_num,
        is_group=True,
        cells=[ExcelCellModel(ref=f"A{row_num}", value=title, cell_type="group_header", col_span=col_span)],
    )


def _checks_sheet_rows(res: ModuleCalcResponse, start_row: int = 2) -> List[ExcelRowModel]:
    rows: List[ExcelRowModel] = []
    for idx, c in enumerate(res.checks):
        r = start_row + idx
        rows.append(
            ExcelRowModel(
                row_id=f"chk_{c.code}",
                row_num=r,
                cells=[
                    _cell_lbl(f"A{r}", c.code),
                    _cell_lbl(f"B{r}", c.name),
                    _cell_fx(f"C{r}", c.value if c.value is not None else "N/A", c.unit, sub=c.message, std=c.standard),
                    _cell_fx(f"D{r}", c.limit if c.limit is not None else "-", c.unit, std=c.standard),
                    _cell_fx(f"E{r}", f"{c.utilization_pct}%" if c.utilization_pct is not None else "-", "%"),
                    _cell_st(f"F{r}", c.status, c.message),
                ],
            )
        )
    return rows


def _make_appendix_sheet(
    wb_id: str,
    title: str,
    diagram_type: str,
    diagram_params: Dict[str, Any],
    param_rows: List[ExcelRowModel],
    res: ModuleCalcResponse,
) -> ExcelSheetModel:
    return ExcelSheetModel(
        sheet_id=f"{wb_id}_appendix_a4",
        name="Xuất phụ lục A4",
        sheet_kind="appendix_a4",
        color="#15803d",
        subtitle="Trang Phụ lục tính toán chuẩn in A4 (sửa trực tiếp thông số → tự động cập nhật SVG & kết luận)",
        columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Diễn giải / Tiêu chuẩn"],
        rows=param_rows,
        appendix_title=title,
        diagram_type=diagram_type,
        diagram_params=diagram_params,
        conclusion_vi=res.conclusion_vi,
    )


def attach_workbook_sheets(mod_id: str, inputs: Dict[str, Any], res: ModuleCalcResponse) -> ModuleCalcResponse:
    o = res.outputs
    ft = res.formula_trace
    sheets: List[ExcelSheetModel] = []

    if mod_id == "M01":
        # Sheet 1: 1_ThongSo_CapNgam
        s1_rows = [
            _group_row(1, "I. THÔNG SỐ HÌNH HỌC & ĐIỆN MÔI (Ô NỀN VÀNG SỬA TRỰC TIẾP)", 6),
            ExcelRowModel(row_id="m01_1", row_num=2, cells=[_cell_lbl("A2", "Un"), _cell_lbl("B2", "Điện áp danh định hệ thống"), _cell_in("C2", inputs.get("Un_kV"), "Un_kV", "kV"), _cell_lbl("D2", "kV"), _cell_lbl("E2", "IEC 60038"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m01_2", row_num=3, cells=[_cell_lbl("A3", "L"), _cell_lbl("B3", "Chiều dài tuyến cáp / ĐZ"), _cell_in("C3", inputs.get("L_km"), "L_km", "km"), _cell_lbl("D3", "km"), _cell_lbl("E3", "Thực tế tuyến"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m01_3", row_num=4, cells=[_cell_lbl("A4", "n"), _cell_lbl("B4", "Số mạch vận hành song song"), _cell_in("C4", inputs.get("n_circuits"), "n_circuits", "mạch"), _cell_lbl("D4", "mạch"), _cell_lbl("E4", "Mạch kép / đơn"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m01_4", row_num=5, cells=[_cell_lbl("A5", "r_c"), _cell_lbl("B5", "Bán kính ruột dẫn"), _cell_in("C5", inputs.get("r_c_mm"), "r_c_mm", "mm"), _cell_lbl("D5", "mm"), _cell_lbl("E5", "Catalog NSX"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m01_5", row_num=6, cells=[_cell_lbl("A6", "r_i"), _cell_lbl("B6", "Bán kính ngoài lớp cách điện XLPE"), _cell_in("C6", inputs.get("r_i_mm"), "r_i_mm", "mm"), _cell_lbl("D6", "mm"), _cell_lbl("E6", "r_i > r_c"), _cell_st("F6", "PASS")]),
            ExcelRowModel(row_id="m01_6", row_num=7, cells=[_cell_lbl("A7", "r_s"), _cell_lbl("B7", "Bán kính trung bình màn chắn"), _cell_in("C7", inputs.get("r_screen_mm"), "r_screen_mm", "mm"), _cell_lbl("D7", "mm"), _cell_lbl("E7", "r_s ≥ r_i"), _cell_st("F7", "PASS")]),
            ExcelRowModel(row_id="m01_7", row_num=8, cells=[_cell_lbl("A8", "ε_r"), _cell_lbl("B8", "Hằng số điện môi tương đối XLPE"), _cell_in("C8", inputs.get("eps_r"), "eps_r", "-"), _cell_lbl("D8", "-"), _cell_lbl("E8", "IEC 60287 (2.5)"), _cell_st("F8", "PASS")]),
            ExcelRowModel(row_id="m01_8", row_num=9, cells=[_cell_lbl("A9", "ρ_đất"), _cell_lbl("B9", "Điện trở suất đất nền"), _cell_in("C9", inputs.get("rho_soil_ohm_m"), "rho_soil_ohm_m", "Ω·m"), _cell_lbl("D9", "Ω·m"), _cell_lbl("E9", "Carson-Pollaczek"), _cell_st("F9", "PASS")]),
            _group_row(10, "II. KẾT QUẢ THÔNG SỐ ĐIỆN TÍNH TOÁN (CLICK Ô ĐỂ XEM CÔNG THỨC fx)", 6),
            ExcelRowModel(row_id="m01_c1", row_num=11, cells=[_cell_lbl("A11", "C1"), _cell_lbl("B11", "Điện dung đơn vị thứ tự thuận"), _cell_fx("C11", o["C1_uF_km"], "μF/km", ft[0].latex, ft[0].substituted, ft[0].standard), _cell_lbl("D11", "μF/km"), _cell_lbl("E11", "IEC 60287-1-1"), _cell_st("F11", "PASS")]),
            ExcelRowModel(row_id="m01_zc", row_num=12, cells=[_cell_lbl("A12", "Zc"), _cell_lbl("B12", "Tổng trở sóng đặc tính"), _cell_fx("C12", o["Zc_ohm"], "Ω", ft[1].latex, ft[1].substituted, ft[1].standard), _cell_lbl("D12", "Ω"), _cell_lbl("E12", "EMTP Travelling Wave"), _cell_st("F12", res.checks[1].status)]),
            ExcelRowModel(row_id="m01_tau", row_num=13, cells=[_cell_lbl("A13", "τ"), _cell_lbl("B13", "Thời gian truyền sóng dọc tuyến"), _cell_fx("C13", o["tau_us"], "μs", r"\tau = L\sqrt{L_1 C_1}", rf"\tau = {o['tau_us']}\ \mu\text{{s}}", "EMTP"), _cell_lbl("D13", "μs"), _cell_lbl("E13", f"v = {o['v_km_ms']} km/ms"), _cell_st("F13", "PASS")]),
            ExcelRowModel(row_id="m01_qc", row_num=14, is_total=True, cells=[_cell_lbl("A14", "Qc"), _cell_lbl("B14", "Tổng công suất phản kháng điện dung"), _cell_fx("C14", o["Qc_total_MVAr"], "MVAr", ft[2].latex, ft[2].substituted, ft[2].standard), _cell_lbl("D14", "MVAr"), _cell_lbl("E14", f"Ic = {o['Ic_total_A']} A"), _cell_st("F14", res.checks[0].status)]),
        ]
        sheets = [
            ExcelSheetModel(sheet_id="wb01_s1", name="1_Thông số Cáp & ĐZ", color="#2563eb", subtitle="Khớp bố cục BangTinh_HeThongDien_500kV (Sheet 1)", columns=["Ký hiệu", "Hạng mục thông số", "Giá trị", "Đơn vị", "Ghi chú / Tiêu chuẩn", "Đáp ứng"], rows=s1_rows),
            ExcelSheetModel(sheet_id="wb01_s2", name="2_Thứ tự Không & Sóng", color="#0891b2", subtitle="Thông số thứ tự thuận / không Carson–Pollaczek", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Công thức / Chuẩn", "Đáp ứng"], rows=[
                ExcelRowModel(row_id="m01_r1", row_num=2, cells=[_cell_lbl("A2", "R1"), _cell_lbl("B2", "Điện trở thứ tự thuận tại T_op"), _cell_fx("C2", o["R1_ohm_km"], "Ω/km"), _cell_lbl("D2", "Ω/km"), _cell_lbl("E2", "Có xét hiệu ứng mặt ngoài ys"), _cell_st("F2", "PASS")]),
                ExcelRowModel(row_id="m01_x1", row_num=3, cells=[_cell_lbl("A3", "X1"), _cell_lbl("B3", "Cảm kháng thứ tự thuận"), _cell_fx("C3", o["X1_ohm_km"], "Ω/km"), _cell_lbl("D3", "Ω/km"), _cell_lbl("E3", "ω·L1"), _cell_st("F3", "PASS")]),
                ExcelRowModel(row_id="m01_r0", row_num=4, cells=[_cell_lbl("A4", "R0"), _cell_lbl("B4", "Điện trở thứ tự không (Carson)"), _cell_fx("C4", o["R0_ohm_km"], "Ω/km"), _cell_lbl("D4", "Ω/km"), _cell_lbl("E4", "R1 + 3π²f·10⁻⁷"), _cell_st("F4", "PASS")]),
                ExcelRowModel(row_id="m01_x0", row_num=5, cells=[_cell_lbl("A5", "X0"), _cell_lbl("B5", "Cảm kháng thứ tự không (Carson)"), _cell_fx("C5", o["X0_ohm_km"], "Ω/km"), _cell_lbl("D5", "Ω/km"), _cell_lbl("E5", f"De = {o['De_m']} m"), _cell_st("F5", "PASS")]),
                ExcelRowModel(row_id="m01_sil", row_num=6, cells=[_cell_lbl("A6", "SIL"), _cell_lbl("B6", "Công suất tự nhiên tuyến (SIL)"), _cell_fx("C6", o["SIL_MW"], "MW", r"\text{SIL}=U_n^2/Z_c", rf"\text{{SIL}}={o['SIL_MW']}\text{{ MW}}"), _cell_lbl("D6", "MW"), _cell_lbl("E6", "U²/Zc"), _cell_st("F6", "PASS")]),
            ]),
            ExcelSheetModel(sheet_id="wb01_cat", name="Catalog Cáp", sheet_kind="catalog", color="#64748b", subtitle="Danh mục Cáp ngầm & Cáp biển — Nhấn '+ Thêm Cáp mới' để tự nhập cáp bất kỳ & áp dụng ngay"),
            _make_appendix_sheet("WB01", "PHỤ LỤC TÍNH TOÁN THÔNG SỐ CÁP NGẦM & ĐƯỜNG DÂY (IEC 60287 / EMTP)", "cable_cross_section", {"r_c": inputs.get("r_c_mm", 25), "r_i": inputs.get("r_i_mm", 52), "r_s": inputs.get("r_screen_mm", 54.5), "Un_kV": inputs.get("Un_kV", 500), "Zc": o["Zc_ohm"], "Qc": o["Qc_total_MVAr"]}, s1_rows[1:8], res),
        ]

    elif mod_id == "M02":
        # Mirrors DONG TAI_CAP.xls: Số liệu | Nhiệt trở | Tổn thất & Dòng tải | Catalog | Xuất phụ lục A4
        s_in = [
            _group_row(1, "THÔNG SỐ ĐẦU VÀO CÁP NGẦM & MÔI TRƯỜNG ĐẤT / J-TUBE (DONG TAI_CAP.xls)", 6),
            ExcelRowModel(row_id="m02_1", row_num=2, cells=[_cell_lbl("A2", "Un"), _cell_lbl("B2", "Điện áp danh định dây"), _cell_in("C2", inputs.get("Un_kV"), "Un_kV", "kV"), _cell_lbl("D2", "kV"), _cell_lbl("E2", "Nội bộ đổi U0 = Un·1000/√3 (BUG-01)"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m02_2", row_num=3, cells=[_cell_lbl("A3", "C"), _cell_lbl("B3", "Điện dung cáp đơn vị"), _cell_in("C3", inputs.get("C_uF_km"), "C_uF_km", "μF/km"), _cell_lbl("D3", "μF/km"), _cell_lbl("E3", "Catalog NSX"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m02_3", row_num=4, cells=[_cell_lbl("A4", "tanδ"), _cell_lbl("B4", "Góc tổn thất điện môi"), _cell_in("C4", inputs.get("tan_d"), "tan_d", "-"), _cell_lbl("D4", "-"), _cell_lbl("E4", "XLPE 0.0005–0.001"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m02_4", row_num=5, cells=[_cell_lbl("A5", "ρ_T"), _cell_lbl("B5", "Nhiệt trở suất đất nền"), _cell_in("C5", inputs.get("rho_T_K_m_W"), "rho_T_K_m_W", "K·m/W"), _cell_lbl("D5", "K·m/W"), _cell_lbl("E5", "IEC 60287-2-1"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m02_5", row_num=6, cells=[_cell_lbl("A6", "T_amb"), _cell_lbl("B6", "Nhiệt độ đất xung quanh"), _cell_in("C6", inputs.get("T_amb_C"), "T_amb_C", "°C"), _cell_lbl("D6", "°C"), _cell_lbl("E6", "25–30°C VN"), _cell_st("F6", "PASS")]),
            ExcelRowModel(row_id="m02_6", row_num=7, cells=[_cell_lbl("A7", "L_b"), _cell_lbl("B7", "Độ sâu chôn cáp"), _cell_in("C7", inputs.get("burial_depth_m"), "burial_depth_m", "m"), _cell_lbl("D7", "m"), _cell_lbl("E7", "Kennelly T4"), _cell_st("F7", "PASS")]),
            ExcelRowModel(row_id="m02_7", row_num=8, cells=[_cell_lbl("A8", "J-Tube"), _cell_lbl("B8", "Khe hở không khí J-Tube (cáp biển)"), _cell_in("C8", inputs.get("j_tube_air_gap_mm", 0), "j_tube_air_gap_mm", "mm"), _cell_lbl("D8", "mm"), _cell_lbl("E8", "0 = chôn đất trực tiếp"), _cell_st("F8", "PASS")]),
            ExcelRowModel(row_id="m02_8", row_num=9, cells=[_cell_lbl("A9", "I_load"), _cell_lbl("B9", "Dòng tải yêu cầu thiết kế"), _cell_in("C9", inputs.get("I_load_A"), "I_load_A", "A"), _cell_lbl("D9", "A"), _cell_lbl("E9", "So sánh với I_amp"), _cell_st("F9", res.checks[0].status)]),
        ]
        s_th = [
            _group_row(1, "BẢNG TÍNH NHIỆT TRỞ CÁC LỚP CÁCH ĐIỆN & MÔI TRƯỜNG (IEC 60287-2-1)", 6),
            ExcelRowModel(row_id="m02_t1", row_num=2, cells=[_cell_lbl("A2", "T1"), _cell_lbl("B2", "Nhiệt trở lớp cách điện XLPE"), _cell_fx("C2", o["T1_Km_W"], "K·m/W", ft[1].latex, rf"T_1 = {o['T1_Km_W']}\text{{ K·m/W}}"), _cell_lbl("D2", "K·m/W"), _cell_lbl("E2", "IEC 60287-2-1"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m02_t2", row_num=3, cells=[_cell_lbl("A3", "T2"), _cell_lbl("B3", "Nhiệt trở lớp đệm bán dẫn"), _cell_fx("C3", o["T2_Km_W"], "K·m/W"), _cell_lbl("D3", "K·m/W"), _cell_lbl("E3", "Bedding"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m02_t3", row_num=4, cells=[_cell_lbl("A4", "T3"), _cell_lbl("B4", "Nhiệt trở vỏ bọc ngoài HDPE"), _cell_fx("C4", o["T3_Km_W"], "K·m/W"), _cell_lbl("D4", "K·m/W"), _cell_lbl("E4", "Oversheath"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m02_t4", row_num=5, cells=[_cell_lbl("A5", "T4"), _cell_lbl("B5", "Nhiệt trở ngoài môi trường đất / J-Tube"), _cell_fx("C5", o["T4_Km_W"], "K·m/W", r"T_4 = \frac{\rho_T}{2\pi}\ln(u+\sqrt{u^2-1})", rf"T_4 = {o['T4_Km_W']}\text{{ K·m/W}}"), _cell_lbl("D5", "K·m/W"), _cell_lbl("E5", "Kennelly"), _cell_st("F5", "PASS")]),
        ]
        s_amp = [
            _group_row(1, "BẢNG TÍNH TỔN THẤT ĐIỆN MÔI Wd & DÒNG MANG TẢI I_amp (FIX BUG-01)", 6),
            ExcelRowModel(row_id="m02_wd", row_num=2, cells=[_cell_lbl("A2", "Wd"), _cell_lbl("B2", "Tổn thất điện môi (chuẩn SI Volt)"), _cell_fx("C2", o["Wd_W_m"], "W/m", ft[0].latex, ft[0].substituted, "IEC 60287-1-1"), _cell_lbl("D2", "W/m"), _cell_lbl("E2", f"U0 = {o['U_0_V']} V"), _cell_st("F2", res.checks[2].status)]),
            ExcelRowModel(row_id="m02_rac", row_num=3, cells=[_cell_lbl("A3", "Rac"), _cell_lbl("B3", "Điện trở xoay chiều tại T_max"), _cell_fx("C3", o["R_ac_ohm_km"], "Ω/km"), _cell_lbl("D3", "Ω/km"), _cell_lbl("E3", "Có xét ys + yp"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m02_f1", row_num=4, cells=[_cell_lbl("A4", "f1"), _cell_lbl("B4", "Hệ số hiệu chỉnh nhóm cáp chôn song song"), _cell_fx("C4", o["f1_group"], "-"), _cell_lbl("D4", "-"), _cell_lbl("E4", "IEC 60502-2 Annex F"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m02_iamp", row_num=5, is_total=True, cells=[_cell_lbl("A5", "I_amp"), _cell_lbl("B5", "Dòng mang tải cho phép sau hiệu chỉnh"), _cell_fx("C5", o["I_amp_derated_A"], "A", ft[2].latex, ft[2].substituted, "IEC 60287"), _cell_lbl("D5", "A"), _cell_lbl("E5", f"Tải {o['utilization_pct']}%"), _cell_st("F5", res.checks[0].status)]),
            ExcelRowModel(row_id="m02_top", row_num=6, is_total=True, cells=[_cell_lbl("A6", "θ_op"), _cell_lbl("B6", "Nhiệt độ ruột dẫn vận hành ước tính"), _cell_fx("C6", o["theta_op_C"], "°C"), _cell_lbl("D6", "°C"), _cell_lbl("E6", f"Max {inputs.get('T_max_C')}°C"), _cell_st("F6", res.checks[1].status)]),
        ]
        sheets = [
            ExcelSheetModel(sheet_id="wb02_s1", name="Số liệu", color="#2563eb", subtitle="Sheet Số liệu (khớp DONG TAI_CAP.xls)", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Ghi chú", "Trạng thái"], rows=s_in),
            ExcelSheetModel(sheet_id="wb02_s2", name="Nhiệt trở", color="#0891b2", subtitle="Sheet Nhiệt trở T1–T4 (IEC 60287-2-1)", columns=["Ký hiệu", "Thành phần nhiệt trở", "Giá trị", "Đơn vị", "Tiêu chuẩn", "Đáp ứng"], rows=s_th),
            ExcelSheetModel(sheet_id="wb02_s3", name="Tổn thất & Dòng tải", color="#16a34a", subtitle="Sheet Tổn thất Wd & Dòng mang tải I_amp", columns=["Ký hiệu", "Đại lượng", "Giá trị", "Đơn vị", "Chi tiết", "Đáp ứng"], rows=s_amp),
            ExcelSheetModel(sheet_id="wb02_cat", name="Catalog Cáp", sheet_kind="catalog", color="#64748b", subtitle="Danh mục Cáp ngầm & Cáp biển — Nhấn '+ Thêm Cáp mới' để tự nhập cáp bất kỳ & áp dụng ngay"),
            _make_appendix_sheet("WB02", "PHỤ LỤC TÍNH TOÁN DÒNG MANG TẢI CÁP NGẦM & J-TUBE (IEC 60287)", "jtube_cable", {"burial_depth_m": inputs.get("burial_depth_m", 1.5), "d_outer_mm": inputs.get("d_outer_mm", 116), "j_tube_gap": inputs.get("j_tube_air_gap_mm", 0), "I_amp": o["I_amp_derated_A"], "I_load": inputs.get("I_load_A", 950), "theta_op": o["theta_op_C"]}, s_in[1:], res),
        ]

    elif mod_id == "M03":
        # v3.2: 4 official Excel tabs (PL5 / PL6 / PL9 / LienKet_WB) + Catalog Cáp + Xuất phụ lục A4
        route_opts = [
            {"value": "onshore_cable", "label": "1. Cáp ngầm bờ (XLPE chôn đất / hào / ống)"},
            {"value": "submarine_cable", "label": "2. Cáp ngầm biển (3 lõi vỏ chì + giáp DNV-RP-F401)"},
            {"value": "overhead_line", "label": "3. Đường dây trên không (ACSR / OPGW)"},
        ]
        mat_cond_opts = [
            {"value": "Cu", "label": "Đồng Cu (K=226, β=234.5 K — IEC 60949)"},
            {"value": "Al", "label": "Nhôm Al (K=148, β=228.0 K — IEC 60949)"},
        ]
        sh_type_opts = [
            {"value": "tube_6_1", "label": "Mục 6.1: Vỏ ống kim loại (Chì / Nhôm gợn sóng)"},
            {"value": "wire_5_3", "label": "Mục 5.3: Màn chắn sợi đồng (CWS)"},
        ]
        sh_mat_opts = [
            {"value": "Pb", "label": "Vỏ chì hợp kim Pb (K=41, β=230)"},
            {"value": "Cu", "label": "Màn chắn Đồng Cu (K=226, β=234.5)"},
            {"value": "Al", "label": "Vỏ Nhôm Al (K=148, β=228)"},
            {"value": "Steel", "label": "Thép Steel (K=78, β=202)"},
        ]
        share_opts = [
            {"value": "none", "label": "Không chia dòng (100% qua màn chắn/vỏ)"},
            {"value": "resistive_G", "label": "Chia dòng điện dẫn G (Vỏ ∥ Giáp DNV-RP-F401)"},
            {"value": "complex_Z", "label": "Chia dòng tổng trở phức Z(θ_i) (R+jX)"},
        ]
        ecc_mat_opts = [
            {"value": "Cu", "label": "Đồng Cu (K=226, β=234.5)"},
            {"value": "Al", "label": "Nhôm Al (K=148, β=228)"},
            {"value": "Steel", "label": "Thép mạ kẽm (K=78, β=202)"},
        ]

        # Tab 1: PL5_NganMach_LoiCap (IEC 60949: beta=234.5, clear labels, 0.2/0.5/1.0/3.0s table)
        s_pl5: List[ExcelRowModel] = [
            _group_row(1, "PHỤ LỤC PL5: DÒNG NGẮN MẠCH LÕI DẪN — IEC 60949:2008/2023 (CHUẨN β = 234.5 K)", 6),
            ExcelRowModel(row_id="m03_p5_1", row_num=2, cells=[_cell_lbl("A2", "Vật liệu lõi"), _cell_lbl("B2", "Vật liệu lõi dẫn (IEC 60949 Bảng I)"), _cell_in("C2", inputs.get("conductor_material"), "conductor_material", "", "select", mat_cond_opts), _cell_lbl("D2", "-"), _cell_lbl("E2", f"K = {o['K_cond']} · β = {o['beta_cond']} K (IEC 60949 Bảng I)"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m03_p5_2", row_num=3, cells=[_cell_lbl("A3", "S_lõi"), _cell_lbl("B3", "Tiết diện danh định lõi dẫn S"), _cell_in("C3", inputs.get("S_cond_mm2"), "S_cond_mm2", "mm²"), _cell_lbl("D3", "mm²"), _cell_lbl("E3", f"Đường kính lõi chuẩn d_c ≈ {o['d_c_est_mm']} mm"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m03_p5_3", row_num=4, cells=[_cell_lbl("A4", "θ_i (lõi)"), _cell_lbl("B4", "Nhiệt độ làm việc ban đầu lõi dẫn θ_i"), _cell_in("C4", inputs.get("theta_i_cond_C"), "theta_i_cond_C", "°C"), _cell_lbl("D4", "°C"), _cell_lbl("E4", "Nhãn Lõi dẫn (90°C XLPE — sửa nhãn nhầm màn chắn)"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m03_p5_4", row_num=5, cells=[_cell_lbl("A5", "θ_f (lõi)"), _cell_lbl("B5", "Nhiệt độ ngắn mạch cho phép tối đa lõi dẫn θ_f"), _cell_in("C5", inputs.get("theta_f_cond_C"), "theta_f_cond_C", "°C"), _cell_lbl("D5", "°C"), _cell_lbl("E5", "250°C XLPE HVAC / 160°C PVC (IEC 60724)"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m03_p5_5", row_num=6, cells=[_cell_lbl("A6", "I_k3"), _cell_lbl("B6", "Dòng ngắn mạch 3 pha yêu cầu I_k3"), _cell_in("C6", inputs.get("Isc_3p_kA"), "Isc_3p_kA", "kA"), _cell_lbl("D6", "kA"), _cell_lbl("E6", f"I_req = max(Ik3, Ik1, Ik2E) = {o['I_req_cond_kA']} kA"), _cell_st("F6", res.checks[0].status)]),
            ExcelRowModel(row_id="m03_p5_6", row_num=7, cells=[_cell_lbl("A7", "I_k1 / I_k2E"), _cell_lbl("B7", "Dòng ngắn mạch 1 pha chạm đất I_k1 (tùy chọn)"), _cell_in("C7", inputs.get("Isc_1p_kA", 0), "Isc_1p_kA", "kA"), _cell_lbl("D7", "kA"), _cell_lbl("E7", f"Ik2E = {inputs.get('Ik2E_kA', 0)} kA"), _cell_st("F7", "PASS")]),
            ExcelRowModel(row_id="m03_p5_7", row_num=8, cells=[_cell_lbl("A8", "t"), _cell_lbl("B8", "Thời gian tồn tại dòng ngắn mạch t"), _cell_in("C8", inputs.get("t_fault_s"), "t_fault_s", "s"), _cell_lbl("D8", "s"), _cell_lbl("E8", f"Kiểm tra đoạn nhiệt t/S = {o['t_over_S_cond']} (< 0.1 s/mm²)"), _cell_st("F8", "PASS" if o["adiabatic_ok"] else "WARN")]),
            _group_row(9, "KẾT QUẢ KIỂM TRA LÕI DẪN TẠI THỜI GIAN THIẾT KẾ t (IEC 60949)", 6),
            ExcelRowModel(row_id="m03_p5_r1", row_num=10, is_total=True, cells=[_cell_lbl("A10", "I_AD (t)"), _cell_lbl("B10", f"Dòng ngắn mạch cho phép đoạn nhiệt tại t = {inputs.get('t_fault_s')} s"), _cell_fx("C10", o["I_AD_cond_kA"], "kA", ft[0].latex, ft[0].substituted, "IEC 60949 Table I"), _cell_lbl("D10", "kA"), _cell_lbl("E10", f"Yêu cầu I_AD ≥ {o['I_req_cond_kA']} kA (Tại 3s: {o['I_AD_cond_3s_kA']} kA)"), _cell_st("F10", res.checks[0].status)]),
            ExcelRowModel(row_id="m03_p5_r2", row_num=11, is_total=True, cells=[_cell_lbl("A11", "θ_actual"), _cell_lbl("B11", f"Nhiệt độ thực tế lõi dẫn khi chịu I_req = {o['I_req_cond_kA']} kA"), _cell_fx("C11", o["theta_actual_cond_C"], "°C", ft[0].latex, ft[0].substituted, "IEC 60949"), _cell_lbl("D11", "°C"), _cell_lbl("E11", f"Giới hạn cho phép θ_f ≤ {inputs.get('theta_f_cond_C')} °C"), _cell_st("F11", "PASS" if o["theta_actual_cond_C"] <= float(inputs.get("theta_f_cond_C", 250)) else "FAIL")]),
            ExcelRowModel(row_id="m03_p5_r3", row_num=12, is_total=True, cells=[_cell_lbl("A12", "S_min"), _cell_lbl("B12", "Tiết diện lõi dẫn tối thiểu yêu cầu S_min"), _cell_fx("C12", o["S_min_cond_mm2"], "mm²"), _cell_lbl("D12", "mm²"), _cell_lbl("E12", f"Tiết diện chọn S = {inputs.get('S_cond_mm2')} mm²"), _cell_st("F12", "PASS" if float(inputs.get("S_cond_mm2", 0)) >= float(o["S_min_cond_mm2"]) else "FAIL")]),
            _group_row(13, "BẢNG TRA NHANH PL5 TẠI CÁC MỐC THỜI GIAN CHUẨN: 0.2s | 0.5s | 1.0s | 3.0s", 6),
        ]
        for idx, pt in enumerate(o.get("pl5_time_table", []), start=14):
            s_pl5.append(ExcelRowModel(row_id=f"m03_p5_t{idx}", row_num=idx, cells=[
                _cell_lbl(f"A{idx}", f"t = {pt['t_s']} s"),
                _cell_lbl(f"B{idx}", f"I_AD = {pt['I_AD_kA']} kA | θ_actual = {pt['theta_actual_C']} °C"),
                _cell_fx(f"C{idx}", pt["I_AD_kA"], "kA"),
                _cell_lbl(f"D{idx}", f"S_min={pt['S_min_mm2']} mm²"),
                _cell_lbl(f"E{idx}", f"t/S = {pt['t_over_S']} s/mm² | So sánh I_req = {o['I_req_cond_kA']} kA"),
                _cell_st(f"F{idx}", pt["status"]),
            ]))

        # Tab 2: PL6_NganMach_ManChan_Giap (Sec 5.3 / Sec 6.1 true epsilon & DNV-RP-F401)
        s_pl6 = [
            _group_row(1, "PHỤ LỤC PL6: NGẮN MẠCH MÀN CHẮN / VỎ KIM LOẠI & GIÁP THÉP (IEC 60949 MỤC 5.3 / 6.1)", 6),
            ExcelRowModel(row_id="m03_s0", row_num=2, cells=[_cell_lbl("A2", "Nhánh IEC"), _cell_lbl("B2", "Chế độ tính hệ số phi đoạn nhiệt ε (IEC 60949)"), _cell_in("C2", inputs.get("sheath_type"), "sheath_type", "", "select", sh_type_opts), _cell_lbl("D2", "-"), _cell_lbl("E2", "Mục 5.3 (sợi Cu) hoặc Mục 6.1 (vỏ ống/chì/nhôm)"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m03_s1", row_num=3, cells=[_cell_lbl("A3", "Vật liệu vỏ"), _cell_lbl("B3", "Vật liệu màn chắn / vỏ kim loại"), _cell_in("C3", inputs.get("sheath_material"), "sheath_material", "", "select", sh_mat_opts), _cell_lbl("D3", "-"), _cell_lbl("E3", f"θ_i={inputs.get('theta_i_sheath_C')}°C → θ_f={inputs.get('theta_f_sheath_C')}°C"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m03_s2", row_num=4, cells=[_cell_lbl("A4", "S_vỏ"), _cell_lbl("B4", "Tiết diện màn chắn / vỏ kim loại"), _cell_in("C4", inputs.get("S_sheath_mm2"), "S_sheath_mm2", "mm²"), _cell_lbl("D4", "mm²"), _cell_lbl("E4", f"I_AD,vỏ = {o['I_AD_sheath_kA']} kA"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m03_s3", row_num=5, cells=[_cell_lbl("A5", "δ / S_1sợi"), _cell_lbl("B5", "Chiều dày vỏ ống δ (Mục 6.1)"), _cell_in("C5", inputs.get("delta_sheath_mm"), "delta_sheath_mm", "mm"), _cell_lbl("D5", "mm"), _cell_lbl("E5", f"S_1sợi = {inputs.get('S_1wire_mm2')} mm² (Mục 5.3) · F={inputs.get('F_thermal_contact')}"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m03_s4", row_num=6, cells=[_cell_lbl("A6", "Chia dòng"), _cell_lbl("B6", "Phân dòng vỏ & giáp thép (DNV-RP-F401 Cáp biển)"), _cell_in("C6", inputs.get("share_mode"), "share_mode", "", "select", share_opts), _cell_lbl("D6", "-"), _cell_lbl("E6", f"S_giáp = {inputs.get('S_armour_mm2')} mm² ({inputs.get('armour_material')})"), _cell_st("F6", "PASS")]),
            ExcelRowModel(row_id="m03_s5", row_num=7, cells=[_cell_lbl("A7", "I_chạm đất"), _cell_lbl("B7", "Dòng ngắn mạch chạm đất tổng qua vỏ/giáp"), _cell_in("C7", inputs.get("Isc_earth_kA"), "Isc_earth_kA", "kA"), _cell_lbl("D7", "kA"), _cell_lbl("E7", f"Vỏ nhận {o['k_sheath_share']*100:.1f}% = {o['I_sheath_actual_kA']} kA · Giáp {o['k_armour_share']*100:.1f}%"), _cell_st("F7", res.checks[1].status)]),
            ExcelRowModel(row_id="m03_s6", row_num=8, is_total=True, cells=[_cell_lbl("A8", "ε (thực)"), _cell_lbl("B8", "Hệ số phi đoạn nhiệt thực tính chuẩn IEC 60949"), _cell_fx("C8", o["epsilon_non_adiabatic"], "-", ft[1].latex, ft[1].substituted, "IEC 60949 Sec 5.3/6.1"), _cell_lbl("D8", "-"), _cell_lbl("E8", f"M = {o['M_factor']} (Lệch {o['epsilon_ref12_diff_pct']:+.1f}% so với giả thiết ε=1.2)"), _cell_st("F8", "PASS")]),
            ExcelRowModel(row_id="m03_s7", row_num=9, is_total=True, cells=[_cell_lbl("A9", "I_SC,vỏ"), _cell_lbl("B9", "Khả năng chịu ngắn mạch phi đoạn nhiệt vỏ/màn chắn"), _cell_fx("C9", o["I_SC_sheath_kA"], "kA", ft[1].latex, ft[1].substituted, "IEC 60949 / DNV-RP-F401"), _cell_lbl("D9", "kA"), _cell_lbl("E9", f"So sánh I_vỏ = {o['I_sheath_actual_kA']} kA (Tại 3s: {o['I_SC_sheath_3s_kA']} kA)"), _cell_st("F9", res.checks[1].status)]),
        ]

        # Tab 3: PL9_DayNoiDat_va_KepCap (Grounding ECC + IEC 61914 Dynamic Cleat Force)
        s_pl9 = [
            _group_row(1, "PHỤ LỤC PL9A: TIẾT DIỆN DÂY NỐI ĐẤT SONG SONG / ECC (IEC 60949 & IEEE STD 80)", 6),
            ExcelRowModel(row_id="m03_e1", row_num=2, cells=[_cell_lbl("A2", "Vật liệu ECC"), _cell_lbl("B2", "Vật liệu dây nối đất / dây tiếp địa song song"), _cell_in("C2", inputs.get("ecc_material"), "ecc_material", "", "select", ecc_mat_opts), _cell_lbl("D2", "-"), _cell_lbl("E2", f"θ_i={inputs.get('theta_i_ecc_C')}°C → θ_f={inputs.get('theta_f_ecc_C')}°C"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m03_e2", row_num=3, cells=[_cell_lbl("A3", "S_ECC"), _cell_lbl("B3", "Tiết diện dây nối đất lựa chọn"), _cell_in("C3", inputs.get("S_ecc_mm2"), "S_ecc_mm2", "mm²"), _cell_lbl("D3", "mm²"), _cell_lbl("E3", f"I_AD,ECC = {o['I_AD_ecc_kA']} kA @ {inputs.get('t_fault_s')} s"), _cell_st("F3", res.checks[3].status)]),
            ExcelRowModel(row_id="m03_e3", row_num=4, cells=[_cell_lbl("A4", "I_ECC"), _cell_lbl("B4", "Dòng ngắn mạch chạy qua dây nối đất"), _cell_in("C4", inputs.get("I_ecc_kA"), "I_ecc_kA", "kA"), _cell_lbl("D4", "kA"), _cell_lbl("E4", f"θ_actual,ECC = {o['theta_actual_ecc_C']} °C"), _cell_st("F4", res.checks[3].status)]),
            ExcelRowModel(row_id="m03_e4", row_num=5, is_total=True, cells=[_cell_lbl("A5", "S_min,ECC"), _cell_lbl("B5", "Tiết diện dây nối đất tối thiểu yêu cầu"), _cell_fx("C5", o["S_min_ecc_mm2"], "mm²", ft[2].latex, ft[2].substituted, "IEC 60949 / IEEE 80"), _cell_lbl("D5", "mm²"), _cell_lbl("E5", f"Chọn S_ECC = {inputs.get('S_ecc_mm2')} mm² ≥ {o['S_min_ecc_mm2']} mm²"), _cell_st("F5", res.checks[3].status)]),
            _group_row(6, "PHỤ LỤC PL9B: ỔN ĐỊNH ĐỘNG & LỰC ĐIỆN ĐỘNG KẸP CÁP (IEC 61914:2021 — CHUẨN kN/m)", 6),
            ExcelRowModel(row_id="m03_c1", row_num=7, cells=[_cell_lbl("A7", "i_p"), _cell_lbl("B7", "Dòng ngắn mạch xung kích đỉnh i_p"), _cell_in("C7", inputs.get("i_peak_kA"), "i_peak_kA", "kA"), _cell_lbl("D7", "kA"), _cell_lbl("E7", "i_p ≈ 2.55 · I_k3"), _cell_st("F7", "PASS")]),
            ExcelRowModel(row_id="m03_c2", row_num=8, cells=[_cell_lbl("A8", "S_phase"), _cell_lbl("B8", "Khoảng cách tim pha S_phase"), _cell_in("C8", inputs.get("S_phase_m"), "S_phase_m", "m"), _cell_lbl("D8", "m"), _cell_lbl("E8", f"Bố trí: {inputs.get('formation')}"), _cell_st("F8", "PASS")]),
            ExcelRowModel(row_id="m03_c3", row_num=9, cells=[_cell_lbl("A9", "L_cleat"), _cell_lbl("B9", "Khoảng cách lắp đặt giữa các kẹp cáp"), _cell_in("C9", inputs.get("cleat_spacing_m"), "cleat_spacing_m", "m"), _cell_lbl("D9", "m"), _cell_lbl("E9", f"Bước kẹp tối đa L_cleat,max = {o['L_cleat_max_m']} m"), _cell_st("F9", "PASS" if float(inputs.get("cleat_spacing_m", 0.6)) <= float(o["L_cleat_max_m"]) else "FAIL")]),
            ExcelRowModel(row_id="m03_c4", row_num=10, cells=[_cell_lbl("A10", "F_rating"), _cell_lbl("B10", "Lực chịu đựng định mức của 1 bộ kẹp cáp"), _cell_in("C10", inputs.get("cleat_rating_kN"), "cleat_rating_kN", "kN"), _cell_lbl("D10", "kN"), _cell_lbl("E10", "IEC 61914:2021"), _cell_st("F10", "PASS")]),
            ExcelRowModel(row_id="m03_c5", row_num=11, is_total=True, cells=[_cell_lbl("A11", "F_trefoil"), _cell_lbl("B11", "Lực điện động đơn vị (Trefoil / Flat)"), _cell_fx("C11", o["F_trefoil_kN_m"], "kN/m", ft[2].latex, ft[2].substituted, "IEC 61914"), _cell_lbl("D11", "kN/m"), _cell_lbl("E11", f"Flat = {o['F_flat_kN_m']} kN/m | Lực/kẹp = {o['F_per_cleat_kN']} kN"), _cell_st("F11", res.checks[2].status)]),
        ]

        # Tab 4: LienKet_WB (DAG upstream linkage from WB01/WB02/WB09 — zero external broken links)
        s_link = [
            _group_row(1, "LIÊN KẾT CHÉO DAG NỘI BỘ (ĐỒNG BỘ TRỰC TIẾP WB01 / WB02 / WB09 → WB03)", 6),
            ExcelRowModel(row_id="m03_l1", row_num=2, cells=[_cell_lbl("A2", "Loại tuyến"), _cell_lbl("B2", "Loại tuyến điện đang áp dụng (RouteType)"), _cell_in("C2", inputs.get("route_type"), "route_type", "", "select", route_opts), _cell_lbl("D2", "-"), _cell_lbl("E2", "Đồng bộ WB01 / WB02 / WB03 / WB06 / WB09"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m03_l2", row_num=3, cells=[_cell_lbl("A3", "Nguồn liên kết"), _cell_lbl("B3", "Nguồn thừa kế S, vật liệu & θ_i (DAG)"), _cell_fx("C3", o["wb_link_source"], "-"), _cell_lbl("D3", "-"), _cell_lbl("E3", "Có thể Override trực tiếp bên dưới"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m03_l3", row_num=4, cells=[_cell_lbl("A4", "Override S"), _cell_lbl("B4", "Tiết diện lõi S (thừa kế WB01/WB02/WB09)"), _cell_in("C4", inputs.get("S_cond_mm2"), "S_cond_mm2", "mm²"), _cell_lbl("D4", "mm²"), _cell_lbl("E4", f"d_c ước tính ≈ {o['d_c_est_mm']} mm (Kiểm tra nhất quán IEC 60287)"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m03_l4", row_num=5, cells=[_cell_lbl("A5", "Override θ_i"), _cell_lbl("B5", "Nhiệt độ vận hành ban đầu θ_i (từ WB02/WB09)"), _cell_in("C5", inputs.get("theta_i_cond_C"), "theta_i_cond_C", "°C"), _cell_lbl("D5", "°C"), _cell_lbl("E5", "Tự đồng bộ từ nhiệt độ ruột dẫn WB02 khi chạy DAG"), _cell_st("F5", "PASS")]),
            _group_row(6, "TỔNG HỢP 4 HẠNG MỤC KIỂM TRA WB03 (PL5 / PL6 / PL9)", 6),
        ] + _checks_sheet_rows(res, start_row=7)

        sheets = [
            ExcelSheetModel(sheet_id="wb03_pl5", name="PL5_NganMach_LoiCap", color="#2563eb", subtitle="Phụ lục PL5: Dòng ngắn mạch Lõi dẫn IEC 60949 (β=234.5 K, bảng 0.2s/0.5s/1.0s/3.0s)", columns=["Ký hiệu", "Hạng mục tính toán", "Giá trị", "Đơn vị", "Tiêu chuẩn / So sánh", "Đáp ứng"], rows=s_pl5),
            ExcelSheetModel(sheet_id="wb03_pl6", name="PL6_NganMach_ManChan_Giap", color="#7c3aed", subtitle="Phụ lục PL6: Màn chắn sợi (Mục 5.3), Vỏ ống/Chì (Mục 6.1) & Phân dòng Cáp biển DNV-RP-F401", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Diễn giải / Tiêu chuẩn", "Đáp ứng"], rows=s_pl6),
            ExcelSheetModel(sheet_id="wb03_pl9", name="PL9_DayNoiDat_va_KepCap", color="#d97706", subtitle="Phụ lục PL9: Tiết diện Dây nối đất ECC (IEC 60949/IEEE 80) & Lực kẹp cáp (IEC 61914)", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Diễn giải / Tiêu chuẩn", "Đáp ứng"], rows=s_pl9),
            ExcelSheetModel(sheet_id="wb03_link", name="LienKet_WB", color="#0891b2", subtitle="Liên kết chéo DAG nội bộ WB01/WB02/WB09 → WB03 (không còn link Excel ngoài bị gãy)", columns=["Ký hiệu / Mã", "Hạng mục liên kết", "Giá trị", "Đơn vị / GH", "Ghi chú DAG", "Đáp ứng"], rows=s_link),
            ExcelSheetModel(sheet_id="wb03_cat", name="Catalog Cáp", sheet_kind="catalog", color="#64748b", subtitle="Danh mục Cáp ngầm & Cáp biển — Nhấn '+ Thêm Cáp mới' để nhập cáp bất kỳ & áp dụng sang WB03"),
            _make_appendix_sheet(
                "WB03",
                "PHỤ LỤC PL5 / PL6 / PL9 — TÍNH TOÁN NGẮN MẠCH LÕI CÁP, MÀN CHẮN, DÂY NỐI ĐẤT & LỰC KẸP CÁP (IEC 60949 / IEC 61914)",
                "trefoil_cleat",
                {
                    "formation": inputs.get("formation", "trefoil"),
                    "S_phase_m": inputs.get("S_phase_m", 0.1),
                    "F_trefoil": o["F_trefoil_kN_m"],
                    "I_AD": o["I_AD_cond_kA"],
                    "I_SC_sheath": o["I_SC_sheath_kA"],
                    "pl5_time_table": o["pl5_time_table"],
                    "S_min_cond_mm2": o["S_min_cond_mm2"],
                    "theta_actual_cond_C": o["theta_actual_cond_C"],
                    "S_min_ecc_mm2": o["S_min_ecc_mm2"],
                    "L_cleat_max_m": o["L_cleat_max_m"],
                },
                s_pl5[1:12] + s_pl9[1:5] + s_pl9[6:11],
                res,
            ),
        ]

    elif mod_id == "M04":
        s_svl = [
            _group_row(1, "THÔNG SỐ VỎ CÁP & BỐ TRÍ TUYẾN (IEEE STD 575-2014 — FIX BUG-02)", 6),
            ExcelRowModel(row_id="m04_1", row_num=2, cells=[_cell_lbl("A2", "L_sec"), _cell_lbl("B2", "Chiều dài 1 phân đoạn vỏ cáp"), _cell_in("C2", inputs.get("L_sec_km"), "L_sec_km", "km"), _cell_lbl("D2", "km"), _cell_lbl("E2", str(inputs.get("bonding_scheme"))), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m04_2", row_num=3, cells=[_cell_lbl("A3", "S"), _cell_lbl("B3", "Khoảng cách tim pha"), _cell_in("C3", inputs.get("S_phase_mm"), "S_phase_mm", "mm"), _cell_lbl("D3", "mm"), _cell_lbl("E3", str(inputs.get("formation"))), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m04_3", row_num=4, cells=[_cell_lbl("A4", "I_load"), _cell_lbl("B4", "Dòng tải bình thường lớn nhất"), _cell_in("C4", inputs.get("I_load_A"), "I_load_A", "A"), _cell_lbl("D4", "A"), _cell_lbl("E4", "Thừa kế WB02"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m04_4", row_num=5, cells=[_cell_lbl("A5", "Isc_1p"), _cell_lbl("B5", "Dòng ngắn mạch 1 pha chạm đất"), _cell_in("C5", inputs.get("Isc_1p_kA"), "Isc_1p_kA", "kA"), _cell_lbl("D5", "kA"), _cell_lbl("E5", f"De = {o['De_m']} m"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m04_5", row_num=6, cells=[_cell_lbl("A6", "ρ_đất"), _cell_lbl("B6", "Điện trở suất đất"), _cell_in("C6", inputs.get("rho_soil_ohm_m"), "rho_soil_ohm_m", "Ω·m"), _cell_lbl("D6", "Ω·m"), _cell_lbl("E6", "Carson De"), _cell_st("F6", "PASS")]),
            _group_row(7, "KẾT QUẢ ĐIỆN ÁP CẢM ỨNG & PHỐI HỢP SVL (IEC 60099-4)", 6),
            ExcelRowModel(row_id="m04_en", row_num=8, is_total=True, cells=[_cell_lbl("A8", "Es,norm"), _cell_lbl("B8", "Điện áp cảm ứng vỏ bình thường"), _cell_fx("C8", o["E_s_norm_V"], "V", ft[1].latex, ft[1].substituted, "IEEE 575"), _cell_lbl("D8", "V"), _cell_lbl("E8", f"Giới hạn ≤ {inputs.get('limit_normal_V')} V"), _cell_st("F8", res.checks[0].status)]),
            ExcelRowModel(row_id="m04_ef", row_num=9, is_total=True, cells=[_cell_lbl("A9", "Es,fault"), _cell_lbl("B9", "Điện áp cảm ứng vỏ sự cố 1 pha"), _cell_fx("C9", o["E_s_fault_kV"], "kV", ft[2].latex, ft[2].substituted, "IEEE 575 / IEC 60099-4"), _cell_lbl("D9", "kV"), _cell_lbl("E9", f"SVL U_TOV = {inputs.get('svl_Utov_5s_kV')} kV"), _cell_st("F9", res.checks[1].status)]),
            ExcelRowModel(row_id="m04_bil", row_num=10, cells=[_cell_lbl("A10", "BIL/Upl"), _cell_lbl("B10", "Dự trữ bảo vệ cách điện vỏ HDPE"), _cell_fx("C10", o["svl_margin"], "pu"), _cell_lbl("D10", "pu"), _cell_lbl("E10", "Yêu cầu ≥ 1.25"), _cell_st("F10", res.checks[2].status)]),
        ]
        sheets = [
            ExcelSheetModel(sheet_id="wb04_s1", name="Điện áp cảm ứng & SVL", color="#2563eb", subtitle="Khớp Sheet 8_DuongDay_500kV_va_SVL", columns=["Ký hiệu", "Hạng mục", "Giá trị", "Đơn vị", "Ngưỡng / Ghi chú", "Đáp ứng"], rows=s_svl),
            ExcelSheetModel(sheet_id="wb04_chk", name="Tổng hợp Kiểm tra", color="#0891b2", subtitle="Đánh giá đạt / không đạt SVL & vỏ cáp", columns=["Mã", "Hạng mục", "Giá trị", "Giới hạn", "% Tải", "Đáp ứng"], rows=_checks_sheet_rows(res)),
            ExcelSheetModel(sheet_id="wb04_cat", name="Catalog Cáp", sheet_kind="catalog", color="#64748b", subtitle="Danh mục Cáp ngầm & Cáp biển — Nhấn '+ Thêm Cáp mới' để nhập cáp bất kỳ & áp dụng sang WB04"),
            _make_appendix_sheet("WB04", "PHỤ LỤC TÍNH TOÁN ĐIỆN ÁP CẢM ỨNG VỎ CÁP & CHỌN SVL (IEEE STD 575-2014)", "sheath_bonding", {"L_sec_km": inputs.get("L_sec_km", 0.45), "Es_norm_V": o["E_s_norm_V"], "Es_fault_kV": o["E_s_fault_kV"], "svl_Utov": inputs.get("svl_Utov_5s_kV", 10.35), "bonding": inputs.get("bonding_scheme", "cross_bonded")}, s_svl[1:6], res),
        ]

    elif mod_id == "M05":
        s_trv = [
            _group_row(1, "THÔNG SỐ ĐÓNG CẮT TRV / RRRV / TOV / CSV & VẦNG QUANG 500/220kV", 6),
            ExcelRowModel(row_id="m05_1", row_num=2, cells=[_cell_lbl("A2", "Um"), _cell_lbl("B2", "Điện áp làm việc lớn nhất"), _cell_in("C2", inputs.get("Um_kV"), "Um_kV", "kV"), _cell_lbl("D2", "kV"), _cell_lbl("E2", "IEC 62271-100"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m05_2", row_num=3, cells=[_cell_lbl("A3", "I_nm"), _cell_lbl("B3", "Dòng ngắn mạch 3 pha tại thanh cái"), _cell_in("C3", inputs.get("Isc_3p_kA"), "Isc_3p_kA", "kA"), _cell_lbl("D3", "kA"), _cell_lbl("E3", f"MC {inputs.get('CB_Isc_rated_kA')} kA"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m05_3", row_num=4, cells=[_cell_lbl("A4", "X/R"), _cell_lbl("B4", "Tỷ số X/R ngắn mạch"), _cell_in("C4", inputs.get("X_R_ratio"), "X_R_ratio", "-"), _cell_lbl("D4", "-"), _cell_lbl("E4", f"τ_dc = {o['tau_dc_ms']} ms"), _cell_st("F4", res.checks[2].status)]),
            ExcelRowModel(row_id="m05_4", row_num=5, cells=[_cell_lbl("A5", "U_cor"), _cell_lbl("B5", "Điện áp tính vầng quang"), _cell_in("C5", inputs.get("U_cor_kV"), "U_cor_kV", "kV"), _cell_lbl("D5", "kV"), _cell_lbl("E5", f"n={inputs.get('n_bundle')}, d={inputs.get('d_cond_mm')}mm"), _cell_st("F5", res.checks[4].status)]),
            _group_row(6, "KẾT QUẢ KIỂM TRA 3 NHÁNH ĐIỀU 12 QĐ 789 & VẦNG QUANG", 6),
            ExcelRowModel(row_id="m05_trv", row_num=7, is_total=True, cells=[_cell_lbl("A7", "TRV uc"), _cell_lbl("B7", "Đỉnh TRV tính toán"), _cell_fx("C7", o["uc_actual_kV"], "kVp", ft[0].latex, ft[0].substituted, "QĐ 789/QĐ-EVN"), _cell_lbl("D7", "kVp"), _cell_lbl("E7", f"{o['trv_pu']} pu (Giới hạn {o['uc_limit_kV']} kVp)"), _cell_st("F7", res.checks[0].status)]),
            ExcelRowModel(row_id="m05_rrrv", row_num=8, cells=[_cell_lbl("A8", "RRRV"), _cell_lbl("B8", "Tốc độ tăng điện áp phục hồi"), _cell_fx("C8", o["rrrv_actual_kV_us"], "kV/μs"), _cell_lbl("D8", "kV/μs"), _cell_lbl("E8", f"≤ {o['rrrv_limit_kV_us']} kV/μs"), _cell_st("F8", res.checks[1].status)]),
            ExcelRowModel(row_id="m05_cor", row_num=9, is_total=True, cells=[_cell_lbl("A9", "E_rms"), _cell_lbl("B9", "Cường độ điện trường vầng quang"), _cell_fx("C9", o["E_rms_kV_cm"], "kV/cm", ft[2].latex, ft[2].substituted, "QCVN 26:2025"), _cell_lbl("D9", "kV/cm"), _cell_lbl("E9", f"≤ 0.9·E0 = {o['E_limit_kV_cm']} kV/cm"), _cell_st("F9", res.checks[4].status)]),
        ]
        sheets = [
            ExcelSheetModel(sheet_id="wb05_s0", name="0_Tổng hợp TBA", color="#2563eb", subtitle="Khớp BangTinh_QuaDo_CapNgam_220kV_500kV", columns=["Mã", "Hạng mục", "Giá trị", "Giới hạn", "% Tải", "Đáp ứng"], rows=_checks_sheet_rows(res)),
            ExcelSheetModel(sheet_id="wb05_s2", name="2_TRV_RRRV & Vầng quang", color="#7c3aed", subtitle="Quy tắc 3 nhánh QĐ 789 + Vầng quang 0.2507 rms", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Tiêu chuẩn", "Đáp ứng"], rows=s_trv),
            ExcelSheetModel(sheet_id="wb05_cat", name="Catalog Cáp", sheet_kind="catalog", color="#64748b", subtitle="Danh mục Cáp ngầm & Cáp biển — Nhấn '+ Thêm Cáp mới' để nhập cáp bất kỳ & đồng bộ WB05"),
            _make_appendix_sheet("WB05", "PHỤ LỤC TÍNH TOÁN QUÁ ĐỘ ĐÓNG CẮT, TRV/RRRV, CSV & VẦNG QUANG TBA", "hv_substation", {"Un_kV": inputs.get("Un_kV", 500), "trv_pu": o["trv_pu"], "uc_kV": o["uc_actual_kV"], "E_rms": o["E_rms_kV_cm"], "E_lim": o["E_limit_kV_cm"], "K_li": o["K_li"]}, s_trv[1:5], res),
        ]

    elif mod_id == "M06":
        # Mirrors Drop voltage (Tuyến) | Trung tính 35kV (Ic) | Công thức | Xuất phụ lục A4
        type_labels = {"cable": "Cáp ngầm đất", "submarine": "Cáp ngầm biển", "ohl": "ĐZ trên không"}
        br_rows: List[ExcelRowModel] = [_group_row(1, f"BẢNG TÍNH TRÀO LƯU BFS MÔ HÌNH Π & SỤT ÁP CÁC ĐOẠN TUYẾN {inputs.get('Un_kV', 35)} kV (TÁCH CÁP ĐẤT / BIỂN / ĐZ)", 7)]
        for i, br in enumerate(o.get("branches", []), start=2):
            tl = type_labels.get(br["line_type"], br["line_type"])
            l_km = float(br.get("length_km", 0.0))
            l_m = float(br.get("length_m", l_km * 1000.0))
            br_rows.append(
                ExcelRowModel(
                    row_id=f"m06_br_{i}", row_num=i,
                    cells=[
                        _cell_lbl(f"A{i}", br["branch_id"]),
                        _cell_lbl(f"B{i}", f"{br['from_node']} → {br['to_node']} [{tl}]"),
                        _cell_fx(f"C{i}", f"{l_km:.3f} km ({round(l_m)} m)", "km"),
                        _cell_fx(f"D{i}", f"{float(br['I_A']):.2f} A ({float(br['loading_pct']):.1f}%)", "A"),
                        _cell_fx(f"E{i}", f"{float(br['V_to_pu']):.4f} pu (ΔU {float(br['dU_pct']):.3f}%)", "pu"),
                        _cell_fx(f"F{i}", f"{float(br['P_loss_kW']):.2f} kW | Ic={float(br['Ic_A']):.2f} A", "kW"),
                        _cell_st(f"G{i}", br["status"]),
                    ],
                )
            )
        r_b = len(br_rows) + 1
        br_rows.append(_group_row(r_b, "PHÂN TÁCH TỔN THẤT & DÒNG ĐIỆN DUNG THEO LOẠI TUYẾN (ĐẤT / BIỂN / ĐZ)", 7))
        br_rows.append(ExcelRowModel(row_id="m06_sub_land", row_num=r_b + 1, cells=[
            _cell_lbl(f"A{r_b+1}", "Cáp đất"), _cell_lbl(f"B{r_b+1}", "Tổng cáp ngầm trên đất liền"),
            _cell_lbl(f"C{r_b+1}", "-"), _cell_fx(f"D{r_b+1}", round(float(o.get("P_loss_cable_kW", 0.0)), 2), "kW"),
            _cell_lbl(f"E{r_b+1}", "kW"), _cell_fx(f"F{r_b+1}", f"Ic = {float(o['Ic_cable_A']):.2f} A", "A"), _cell_st(f"G{r_b+1}", "PASS"),
        ]))
        br_rows.append(ExcelRowModel(row_id="m06_sub_sea", row_num=r_b + 2, cells=[
            _cell_lbl(f"A{r_b+2}", "Cáp biển"), _cell_lbl(f"B{r_b+2}", "Tổng cáp ngầm biển (Submarine 33/66kV)"),
            _cell_lbl(f"C{r_b+2}", "-"), _cell_fx(f"D{r_b+2}", round(float(o.get("P_loss_submarine_kW", 0.0)), 2), "kW"),
            _cell_lbl(f"E{r_b+2}", "kW"), _cell_fx(f"F{r_b+2}", f"Ic = {float(o.get('Ic_submarine_A', 0.0)):.2f} A", "A"), _cell_st(f"G{r_b+2}", "PASS"),
        ]))
        br_rows.append(ExcelRowModel(row_id="m06_sub_ohl", row_num=r_b + 3, cells=[
            _cell_lbl(f"A{r_b+3}", "ĐZ không"), _cell_lbl(f"B{r_b+3}", "Tổng đường dây trên không (OHL)"),
            _cell_lbl(f"C{r_b+3}", "-"), _cell_fx(f"D{r_b+3}", round(float(o.get("P_loss_ohl_kW", 0.0)), 2), "kW"),
            _cell_lbl(f"E{r_b+3}", "kW"), _cell_fx(f"F{r_b+3}", f"Ic = {float(o['Ic_ohl_A']):.2f} A", "A"), _cell_st(f"G{r_b+3}", "PASS"),
        ]))
        r_tot = r_b + 4
        br_rows.append(ExcelRowModel(row_id="m06_tot", row_num=r_tot, is_total=True, cells=[
            _cell_lbl(f"A{r_tot}", "TỔNG CỘNG"), _cell_lbl(f"B{r_tot}", f"P_phát = {float(o['total_P_gen_MW']):.2f} MW"),
            _cell_fx(f"C{r_tot}", f"ΔP = {float(o['total_P_loss_kW']):.2f} kW", "kW"), _cell_fx(f"D{r_tot}", f"{float(o['loss_pct']):.3f}%", "%", ft[0].latex, ft[0].substituted),
            _cell_fx(f"E{r_tot}", f"Vmax = {float(o['V_max_pu']):.4f} pu", "pu"), _cell_fx(f"F{r_tot}", f"Ic = {float(o['Ic_total_A']):.2f} A", "A", ft[1].latex, ft[1].substituted),
            _cell_st(f"G{r_tot}", res.overall_status),
        ]))
        s_ic = [
            _group_row(1, f"KIỂM TRA CHẾ ĐỘ TRUNG TÍNH & THÔNG SỐ CHUNG {inputs.get('Un_kV', 35)} kV (QCVN 26:2025/BCT — FIX BUG-06)", 6),
            ExcelRowModel(row_id="m06_u", row_num=2, cells=[_cell_lbl("A2", "Un"), _cell_lbl("B2", "Cấp điện áp mạng thu gom"), _cell_in("C2", inputs.get("Un_kV"), "Un_kV", "kV"), _cell_lbl("D2", "kV"), _cell_lbl("E2", "22 / 35 / 66 kV Biển / 110 kV"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m06_vs", row_num=3, cells=[_cell_lbl("A3", "U_slack"), _cell_lbl("B3", "Điện áp nút nguồn (TBA)"), _cell_in("C3", inputs.get("U_slack_pu", 1.0), "U_slack_pu", "pu"), _cell_lbl("D3", "pu"), _cell_lbl("E3", "0.90 – 1.10 pu"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m06_lu", row_num=4, cells=[_cell_lbl("A4", "Đơn vị L"), _cell_lbl("B4", "Đơn vị chiều dài đoạn tuyến (m / km)"), _cell_in("C4", inputs.get("length_unit", "km"), "length_unit", "", "select", [{"value": "km", "label": "km (tự động đổi nếu >150)"}, {"value": "m", "label": "mét (m)"}]), _cell_lbl("D4", "m/km"), _cell_lbl("E4", "auto_detect_meters=True chống tràn số BFS"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m06_pf", row_num=5, cells=[_cell_lbl("A5", "Cosφ"), _cell_lbl("B5", "Hệ số công suất mặc định tổ máy"), _cell_in("C5", inputs.get("cosphi_default", 0.95), "cosphi_default", ""), _cell_lbl("D5", "-"), _cell_lbl("E5", "0.85 – 1.00"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m06_n1", row_num=6, cells=[_cell_lbl("A6", "Chế độ TT"), _cell_lbl("B6", "Chế độ nối đất trung tính"), _cell_in("C6", inputs.get("neutral_mode"), "neutral_mode", "", "select", [{"value": "isolated", "label": "Trung tính cách ly (≤10A)"}, {"value": "petersen", "label": "Cuộn Petersen"}, {"value": "ngr", "label": "Điện trở NGR"}, {"value": "solid", "label": "Nối đất trực tiếp"}]), _cell_lbl("D6", "-"), _cell_lbl("E6", str(o["fault_check_mode"])), _cell_st("F6", res.checks[0].status)]),
            ExcelRowModel(row_id="m06_n2", row_num=7, cells=[_cell_lbl("A7", "Ic_GĐ2"), _cell_lbl("B7", "Dòng điện dung cộng thêm từ GĐ2"), _cell_in("C7", inputs.get("phase2_extra_Ic_A"), "phase2_extra_Ic_A", "A"), _cell_lbl("D7", "A"), _cell_lbl("E7", "Nếu vận hành chung thanh cái"), _cell_st("F7", "PASS")]),
            ExcelRowModel(row_id="m06_n3", row_num=8, cells=[_cell_lbl("A8", "Scale P"), _cell_lbl("B8", "Hệ số công suất phát toàn mạng"), _cell_in("C8", inputs.get("power_scale"), "power_scale", "pu"), _cell_lbl("D8", "pu"), _cell_lbl("E8", "0.0 – 2.0 pu"), _cell_st("F8", "PASS")]),
            ExcelRowModel(row_id="m06_n4", row_num=9, is_total=True, cells=[_cell_lbl("A9", "Ic_tổng"), _cell_lbl("B9", "Tổng dòng điện dung chạm đất (Đất + Biển + ĐZ + GĐ2)"), _cell_fx("C9", round(float(o["Ic_total_A"]), 2), "A", ft[1].latex, ft[1].substituted, "QCVN 26:2025"), _cell_lbl("D9", "A"), _cell_lbl("E9", f"Đất {float(o['Ic_cable_A']):.2f}A + Biển {float(o.get('Ic_submarine_A', 0)):.2f}A + ĐZ {float(o['Ic_ohl_A']):.2f}A"), _cell_st("F9", res.checks[0].status)]),
        ]
        sheets = [
            ExcelSheetModel(sheet_id="wb06_drop", name="Drop voltage (Tuyến)", color="#2563eb", subtitle="Trào lưu BFS Π-model — Hỗ trợ phân nhánh & Cáp ngầm biển (Submarine)", columns=["Đoạn tuyến", "Từ → Đến [Loại]", "Chiều dài", "Dòng / Tổn thất", "Điện áp nút", "Tổn thất & Ic", "Đáp ứng"], rows=br_rows),
            ExcelSheetModel(sheet_id="wb06_ic", name="Trung tính & Ic", color="#dc2626", subtitle="Kiểm tra QCVN 26:2025/BCT (Ic > 10 A) theo cấp điện áp", columns=["Ký hiệu", "Hạng mục", "Giá trị", "Đơn vị", "Diễn giải", "Đáp ứng"], rows=s_ic),
            ExcelSheetModel(sheet_id="wb06_cat", name="Catalog Cáp", sheet_kind="catalog", color="#64748b", subtitle="Chọn hoặc '+ Thêm Cáp mới' (Cáp đất / Cáp biển) để nạp nhanh thành đoạn tuyến WB06"),
            _make_appendix_sheet("WB06", f"PHỤ LỤC TÍNH TOÁN TRÀO LƯU MẠNG THU GOM & TRUNG TÍNH {inputs.get('Un_kV', 35)} kV", "collector_tree", {"Ic_total_A": o["Ic_total_A"], "Ic_cable_A": o["Ic_cable_A"], "Ic_submarine_A": o.get("Ic_submarine_A", 0), "Ic_ohl_A": o["Ic_ohl_A"], "loss_pct": o["loss_pct"], "V_max_pu": o["V_max_pu"], "neutral_mode": inputs.get("neutral_mode", "isolated")}, s_ic[1:], res),
        ]

    elif mod_id == "M07":
        # Sheet layout: Tính Q tại POC | Cap100..Cap01 (21 điểm) | Catalog Cáp | Xuất phụ lục A4
        env_rows: List[ExcelRowModel] = [_group_row(1, "QUÉT 21 ĐIỂM VẬN HÀNH P/Pn ∈ [0.01, 1.0] (Cap100 → Cap01 — TT 05/2025/TT-BCT)", 6)]
        q_req = o["Q_req_poc_MVAr"]
        for i, pt in enumerate(o.get("envelope", []), start=2):
            ok_pt = (pt["Q_poc_max_with_svg"] >= q_req - 0.05) and (pt["Q_poc_min_with_svg"] <= -q_req + 0.05)
            env_rows.append(ExcelRowModel(row_id=f"m07_e_{i}", row_num=i, cells=[
                _cell_lbl(f"A{i}", f"Cap{int(round(pt['P_pu']*100)):02d}"),
                _cell_fx(f"B{i}", pt["P_MW"], "MW"),
                _cell_fx(f"C{i}", f"{pt['Q_poc_max_no_svg']} / {pt['Q_poc_min_no_svg']}", "MVAr"),
                _cell_fx(f"D{i}", pt["Q_poc_max_with_svg"], "MVAr"),
                _cell_fx(f"E{i}", pt["Q_poc_min_with_svg"], "MVAr"),
                _cell_st(f"F{i}", "PASS" if ok_pt else "FAIL"),
            ]))
        s_poc = [
            _group_row(1, "CẤU HÌNH NHÀ MÁY, MBA CHÍNH, ĐZ ĐẤU NỐI & SVG (TÙY CHỈNH TOÀN BỘ)", 6),
            ExcelRowModel(row_id="m07_p1", row_num=2, cells=[_cell_lbl("A2", "Pn"), _cell_lbl("B2", "Công suất đặt nhà máy"), _cell_in("C2", inputs.get("P_rated_MW"), "P_rated_MW", "MW"), _cell_lbl("D2", "MW"), _cell_lbl("E2", f"Yêu cầu ±{q_req} MVAr (±0.33 pu)"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m07_p1b", row_num=3, cells=[_cell_lbl("A3", "N_WTG"), _cell_lbl("B3", "Số lượng tổ máy (Tuabin / Inverter)"), _cell_in("C3", inputs.get("n_wtg"), "n_wtg", "tổ"), _cell_lbl("D3", "tổ"), _cell_lbl("E3", f"Q_WTG = ±{inputs.get('wtg_q_cap_full_pu')} pu"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m07_p1c", row_num=4, cells=[_cell_lbl("A4", "U_thu"), _cell_lbl("B4", "Cấp điện áp mạng thu gom"), _cell_in("C4", inputs.get("U_collector_kV"), "U_collector_kV", "kV"), _cell_lbl("D4", "kV"), _cell_lbl("E4", f"U_POC = {inputs.get('U_poc_kV')} kV"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m07_p1d", row_num=5, cells=[_cell_lbl("A5", "U_POC"), _cell_lbl("B5", "Cấp điện áp điểm đấu nối POC"), _cell_in("C5", inputs.get("U_poc_kV"), "U_poc_kV", "kV"), _cell_lbl("D5", "kV"), _cell_lbl("E5", "110 / 220 / 500 kV"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m07_p1e", row_num=6, cells=[_cell_lbl("A6", "S_MBA"), _cell_lbl("B6", "Công suất MBA chính TBA"), _cell_in("C6", inputs.get("mba_main_Sn_MVA"), "mba_main_Sn_MVA", "MVA"), _cell_lbl("D6", "MVA"), _cell_lbl("E6", f"uk = {inputs.get('mba_main_uk_pct')}%"), _cell_st("F6", "PASS")]),
            ExcelRowModel(row_id="m07_p1f", row_num=7, cells=[_cell_lbl("A7", "uk_MBA"), _cell_lbl("B7", "Điện áp ngắn mạch MBA chính"), _cell_in("C7", inputs.get("mba_main_uk_pct"), "mba_main_uk_pct", "%"), _cell_lbl("D7", "%"), _cell_lbl("E7", "Tổn thất ΔQ_MBA"), _cell_st("F7", "PASS")]),
            ExcelRowModel(row_id="m07_p1g", row_num=8, cells=[_cell_lbl("A8", "L_đấu nối"), _cell_lbl("B8", "Chiều dài ĐZ đấu nối ra POC"), _cell_in("C8", inputs.get("export_line_L_km"), "export_line_L_km", "km"), _cell_lbl("D8", "km"), _cell_lbl("E8", f"X = {inputs.get('export_line_X_ohm_km')} Ω/km"), _cell_st("F8", "PASS")]),
            ExcelRowModel(row_id="m07_p2", row_num=9, cells=[_cell_lbl("A9", "SVG"), _cell_lbl("B9", "Dung lượng SVG lắp đặt (±)"), _cell_in("C9", inputs.get("svg_installed_MVAr"), "svg_installed_MVAr", "MVAr"), _cell_lbl("D9", "MVAr"), _cell_lbl("E9", f"Tối ưu: ±{o['Q_svg_optimal_MVAr']} MVAr"), _cell_st("F9", res.overall_status)]),
            _group_row(10, "KẾT QUẢ TỔNG HỢP CÔNG SUẤT PHẢN KHÁNG & TỐI ƯU SVG (FIX BUG-07 & BUG-08)", 6),
            ExcelRowModel(row_id="m07_p3", row_num=11, cells=[_cell_lbl("A11", "Qc_cáp"), _cell_lbl("B11", "Công suất điện dung mạng thu gom (Đất/Biển/ĐZ)"), _cell_fx("C11", o["Qc_collector_kVAr"], "kVAr", ft[0].latex, ft[0].substituted, "Fix BUG-08"), _cell_lbl("D11", "kVAr"), _cell_lbl("E11", f"Chênh BUG-08: +{o['delta_Qc_bug08_kVAr']} kVAr"), _cell_st("F11", "PASS")]),
            ExcelRowModel(row_id="m07_p4", row_num=12, is_total=True, cells=[_cell_lbl("A12", "Q_SVG,opt"), _cell_lbl("B12", "Dung lượng SVG tối ưu cần thiết"), _cell_fx("C12", o["Q_svg_optimal_MVAr"], "MVAr", ft[1].latex, ft[1].substituted, "TT 05/2025"), _cell_lbl("D12", "MVAr"), _cell_lbl("E12", f"Phát +{o['Q_svg_phat_MVAr']} / Hút -{o['Q_svg_hut_MVAr']}"), _cell_st("F12", res.overall_status)]),
        ]
        sheets = [
            ExcelSheetModel(sheet_id="wb07_poc", name="Tính Q tại POC", color="#2563eb", subtitle="Cấu hình Nhà máy / TBA / MBA / SVG & kiểm toán BUG-08", columns=["Ký hiệu", "Hạng mục", "Giá trị", "Đơn vị", "Ghi chú", "Đáp ứng"], rows=s_poc),
            ExcelSheetModel(sheet_id="wb07_cap", name="Cap100..Cap01 (21 điểm)", color="#0891b2", subtitle="Đường bao P–Q toàn dải công suất", columns=["Chế độ", "P (MW)", "Q_max/min (Không SVG)", "Q_max (Có SVG)", "Q_min (Có SVG)", "Đáp ứng"], rows=env_rows),
            ExcelSheetModel(sheet_id="wb07_cat", name="Catalog Cáp", sheet_kind="catalog", color="#64748b", subtitle="Chọn hoặc '+ Thêm Cáp mới' (Cáp đất / Cáp biển) để nạp nhanh thành đoạn thu gom WB07"),
            _make_appendix_sheet("WB07", "PHỤ LỤC CÂN BẰNG CÔNG SUẤT PHẢN KHÁNG & CHỌN SVG TẠI POC (TT 05/2025/TT-BCT)", "svg_poc", {"P_rated_MW": inputs.get("P_rated_MW", 100), "Qc_MVAr": o["Qc_collector_MVAr"], "Q_svg_opt": o["Q_svg_optimal_MVAr"], "Q_svg_inst": inputs.get("svg_installed_MVAr", 25), "Q_req": q_req}, s_poc[1:9], res),
        ]

    elif mod_id == "M08":
        wen = o["wenner"]
        ns = o["nearshore"]
        off = o["offshore"]
        mode_opts = [
            {"value": "onshore_ring_square_grid", "label": "Tuabin Trên bờ (Vòng móng + Lưới vuông)"},
            {"value": "nearshore_high_pile", "label": "Tuabin Gần bờ / Bãi triều (Đài cọc cao)"},
            {"value": "offshore_monopile_jacket", "label": "Tuabin Ngoài khơi (Monopile / Jacket)"},
            {"value": "substation_ieee80", "label": "Trạm biến áp TBA (IEEE Std 80-2013)"},
        ]
        # Sheet 1: 1_Do_Wenner_2Lop
        s_wenner: List[ExcelRowModel] = [
            _group_row(1, "SHEET 1: PHÂN TÍCH ĐO WENNER 4 CỌC & MÔ HÌNH ĐẤT 2 LỚP (IEEE STD 81)", 6),
            ExcelRowModel(row_id="m08_w0", row_num=2, cells=[_cell_lbl("A2", "Chế độ"), _cell_lbl("B2", "Môi trường thiết kế đang đánh giá chính"), _cell_in("C2", inputs.get("design_mode"), "design_mode", "", "select", mode_opts), _cell_lbl("D2", "-"), _cell_lbl("E2", "Đổi chế độ → KPI & kết luận đổi theo"), _cell_st("F2", res.overall_status)]),
            ExcelRowModel(row_id="m08_w1", row_num=3, cells=[_cell_lbl("A3", "ρ1"), _cell_lbl("B3", "Điện trở suất đất lớp mặt ρ1 (sửa trực tiếp)"), _cell_in("C3", inputs.get("rho_1_ohm_m"), "rho_1_ohm_m", "Ω·m"), _cell_lbl("D3", "Ω·m"), _cell_lbl("E3", f"ρ_eff = {o['rho_eff_ohm_m']} Ω·m"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m08_w2", row_num=4, cells=[_cell_lbl("A4", "ρ2"), _cell_lbl("B4", "Điện trở suất đất lớp sâu ρ2 (sửa trực tiếp)"), _cell_in("C4", inputs.get("rho_2_ohm_m"), "rho_2_ohm_m", "Ω·m"), _cell_lbl("D4", "Ω·m"), _cell_lbl("E4", f"Hệ số phản xạ K = {wen['reflection_K']}"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m08_w3", row_num=5, cells=[_cell_lbl("A5", "H1"), _cell_lbl("B5", "Chiều dày lớp đất trên H1"), _cell_in("C5", inputs.get("h_layer1_m"), "h_layer1_m", "m"), _cell_lbl("D5", "m"), _cell_lbl("E5", f"Sai số khớp RMS = {wen['rms_error_pct']}%"), _cell_st("F5", "PASS" if wen["rms_error_pct"] <= 15.0 else "WARN")]),
            _group_row(6, "BẢNG ĐỐI CHIẾU WENNER 4 CỌC: ĐO THỰC TẾ vs MÔ HÌNH 2 LỚP SUNDE", 6),
        ]
        for idx, sp in enumerate(wen.get("spacings_m", [])):
            rn = 7 + idx
            meas_v = wen["measured_ohm_m"][idx]
            mod_v = wen["model_ohm_m"][idx]
            err_p = round(abs(mod_v - meas_v) / max(1.0, meas_v) * 100.0, 1)
            s_wenner.append(ExcelRowModel(row_id=f"m08_wpt_{idx}", row_num=rn, cells=[
                _cell_lbl(f"A{rn}", f"a = {sp} m"),
                _cell_lbl(f"B{rn}", f"Khoảng cách cọc đo Wenner {sp} m"),
                _cell_fx(f"C{rn}", meas_v, "Ω·m"),
                _cell_fx(f"D{rn}", mod_v, "Ω·m"),
                _cell_lbl(f"E{rn}", f"Sai lệch {err_p}%"),
                _cell_st(f"F{rn}", "PASS" if err_p <= 15.0 else "WARN"),
            ]))

        # Sheet 2: 2_Onshore_Vong_LuoiVuong
        on_r_ok = "PASS" if o["R_onshore_ohm"] <= 10.0 else "FAIL"
        on_em_ok = "PASS" if o["E_m_V"] <= o["U_tx_V"] else "FAIL"
        on_es_ok = "PASS" if o["E_s_V"] <= o["U_b_V"] else "FAIL"
        s_onshore = [
            _group_row(1, "SHEET 2: TUABIN TRÊN BỜ — VÒNG MÓNG + LƯỚI VUÔNG CÓ TƯƠNG HỖ Rm (SCHWARZ EQ. 53 & IEEE 80)", 6),
            ExcelRowModel(row_id="m08_o1", row_num=2, cells=[_cell_lbl("A2", "r_vòng"), _cell_lbl("B2", "Bán kính vòng tiếp địa móng tuabin (IEC 61400-24)"), _cell_in("C2", inputs.get("r_ring_m"), "r_ring_m", "m"), _cell_lbl("D2", "m"), _cell_lbl("E2", f"L_vòng = {o['L_ring_m']} m"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m08_o2", row_num=3, cells=[_cell_lbl("A3", "Lx"), _cell_lbl("B3", "Chiều dài lưới tiếp địa vuông Lx"), _cell_in("C3", inputs.get("L_x_m"), "L_x_m", "m"), _cell_lbl("D3", "m"), _cell_lbl("E3", f"L_lưới = {o['L_grid_m']} m"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m08_o3", row_num=4, cells=[_cell_lbl("A4", "Ly"), _cell_lbl("B4", "Chiều rộng lưới tiếp địa vuông Ly"), _cell_in("C4", inputs.get("L_y_m"), "L_y_m", "m"), _cell_lbl("D4", "m"), _cell_lbl("E4", f"Tổng Lc = {o['L_c_m']} m"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m08_o4", row_num=5, cells=[_cell_lbl("A5", "D"), _cell_lbl("B5", "Bước ô lưới tiếp địa (2–8 m, thu hẹp để giảm Em)"), _cell_in("C5", inputs.get("D_spacing_m"), "D_spacing_m", "m"), _cell_lbl("D5", "m"), _cell_lbl("E5", f"Độ sâu chôn h = {inputs.get('h_depth_m')} m"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m08_o5", row_num=6, cells=[_cell_lbl("A6", "h_chôn"), _cell_lbl("B6", "Độ sâu chôn lưới tiếp địa"), _cell_in("C6", inputs.get("h_depth_m"), "h_depth_m", "m"), _cell_lbl("D6", "m"), _cell_lbl("E6", f"d_dây = {inputs.get('d_cond_m')} m (A_min={o['A_min_mm2']} mm²)"), _cell_st("F6", "PASS")]),
            ExcelRowModel(row_id="m08_o6", row_num=7, cells=[_cell_lbl("A7", "ρ_đá / h_s"), _cell_lbl("B7", "Điện trở suất lớp đá dăm bề mặt ρ_s"), _cell_in("C7", inputs.get("rho_s_surface_ohm_m"), "rho_s_surface_ohm_m", "Ω·m"), _cell_lbl("D7", "Ω·m"), _cell_lbl("E7", f"Cs = {o['C_s']} (h_s={inputs.get('h_s_surface_m')} m)"), _cell_st("F7", "PASS")]),
            ExcelRowModel(row_id="m08_o7", row_num=8, cells=[_cell_lbl("A8", "h_s"), _cell_lbl("B8", "Bề dày lớp đá dăm cách điện bề mặt"), _cell_in("C8", inputs.get("h_s_surface_m"), "h_s_surface_m", "m"), _cell_lbl("D8", "m"), _cell_lbl("E8", "0.08–0.15 m nâng mạnh U_tx"), _cell_st("F8", "PASS")]),
            ExcelRowModel(row_id="m08_o8", row_num=9, cells=[_cell_lbl("A9", "n_cọc"), _cell_lbl("B9", "Số cọc tiếp địa thường bố trí quanh lưới"), _cell_in("C9", inputs.get("n_rods"), "n_rods", "cọc"), _cell_lbl("D9", "cọc"), _cell_lbl("E9", f"L_cọc={inputs.get('L_rod_m')} m | R2={o['R_2_schwarz_ohm']} Ω"), _cell_st("F9", "PASS")]),
            ExcelRowModel(row_id="m08_o9", row_num=10, cells=[_cell_lbl("A10", "Giếng sâu"), _cell_lbl("B10", "Số giếng khoan sâu bổ sung (xuyên lớp ρ2)"), _cell_in("C10", inputs.get("n_deep_wells"), "n_deep_wells", "giếng"), _cell_lbl("D10", "giếng"), _cell_lbl("E10", f"L={inputs.get('L_well_m')}m (Giảm {o['well_bug_reduction_pct']}% lỗi ngoặc)"), _cell_st("F10", "PASS")]),
            ExcelRowModel(row_id="m08_o10", row_num=11, cells=[_cell_lbl("A11", "I_f"), _cell_lbl("B11", "Dòng ngắn mạch chạm đất thiết kế I_fault"), _cell_in("C11", inputs.get("I_fault_kA"), "I_fault_kA", "kA"), _cell_lbl("D11", "kA"), _cell_lbl("E11", f"I_G = {o['I_G_A']} A (Sf={inputs.get('S_f')}, Df={inputs.get('D_f')})"), _cell_st("F11", "PASS")]),
            ExcelRowModel(row_id="m08_o11", row_num=12, cells=[_cell_lbl("A12", "t_s"), _cell_lbl("B12", "Thời gian cắt sự cố ngắn mạch t_s"), _cell_in("C12", inputs.get("t_s_s"), "t_s_s", "s"), _cell_lbl("D12", "s"), _cell_lbl("E12", f"Người {inputs.get('body_weight_kg')} kg (IEEE 80)"), _cell_st("F12", "PASS")]),
            _group_row(13, "KẾT QUẢ KIỂM TRA ONSHORE (SCHWARZ TƯƠNG HỖ Rm + OEM ≤ 10Ω / < 4Ω / IEEE 80-2013)", 6),
            ExcelRowModel(row_id="m08_or1", row_num=14, cells=[_cell_lbl("A14", "R1 / Rm"), _cell_lbl("B14", "Điện trở lưới R1 & Điện trở tương hỗ Rm (Eq. 53)"), _cell_fx("C14", f"{o['R_1_schwarz_ohm']} / {o['R_m_schwarz_ohm']}", "Ω", ft[1].latex, ft[1].substituted, "Schwarz Eq. 53"), _cell_lbl("D14", "Ω"), _cell_lbl("E14", f"k2={o['k2_schwarz']} (dấu -0.15) · R_sch={o['R_schwarz_combined_ohm']} Ω"), _cell_st("F14", "PASS")]),
            ExcelRowModel(row_id="m08_ort", row_num=15, is_total=True, cells=[_cell_lbl("A15", "R_onshore"), _cell_lbl("B15", "Điện trở nối đất tổng hợp Tuabin Trên bờ"), _cell_fx("C15", o["R_onshore_ohm"], "Ω", ft[1].latex, ft[1].substituted, "IEC 61400-24"), _cell_lbl("D15", "Ω"), _cell_lbl("E15", "OEM ≤ 10 Ω | Nội bộ < 4 Ω"), _cell_st("F15", on_r_ok)]),
            ExcelRowModel(row_id="m08_oem", row_num=16, is_total=True, cells=[_cell_lbl("A16", "Em / U_tx"), _cell_lbl("B16", "Điện áp tiếp xúc Em vs Ngưỡng cho phép U_tx"), _cell_fx("C16", o["E_m_V"], "V", ft[0].latex, ft[0].substituted, "IEEE 80-2013"), _cell_lbl("D16", "V"), _cell_lbl("E16", f"Giới hạn U_tx = {o['U_tx_V']} V"), _cell_st("F16", on_em_ok)]),
            ExcelRowModel(row_id="m08_oes", row_num=17, cells=[_cell_lbl("A17", "Es / U_b"), _cell_lbl("B17", "Điện áp bước Es vs Ngưỡng cho phép U_b"), _cell_fx("C17", o["E_s_V"], "V"), _cell_lbl("D17", "V"), _cell_lbl("E17", f"Giới hạn U_b = {o['U_b_V']} V"), _cell_st("F17", on_es_ok)]),
        ]

        # Sheet 3: 3_Nearshore_BaiTrieu
        ns_low_ok = "PASS" if ns["R_low_tide_ohm"] <= 4.0 else "FAIL"
        ns_high_ok = "PASS" if ns["R_high_tide_ohm"] <= 4.0 else "FAIL"
        ns_corr_ok = "FAIL" if ns["galvanic_alert"] else "PASS"
        s_nearshore = [
            _group_row(1, "SHEET 3: TUABIN GẦN BỜ / BÃI TRIỀU — ĐÀI CỌC CAO BTCT / CỌC THÉP (TRIỀU KIỆT & TRIỀU CƯỜNG)", 6),
            ExcelRowModel(row_id="m08_n1", row_num=2, cells=[_cell_lbl("A2", "Loại cọc"), _cell_lbl("B2", "Kết cấu cọc móng bãi triều"), _cell_in("C2", inputs.get("nearshore_pile_type"), "nearshore_pile_type", "", "select", [{"value": "rc_concrete", "label": "Cọc BTCT (có lớp bê tông bảo vệ ρ_conc)"}, {"value": "steel_pipe", "label": "Cọc ống thép (tiếp xúc trực tiếp bùn/nước)"}]), _cell_lbl("D2", "-"), _cell_lbl("E2", "IEC 61400-24 / DNV"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m08_n2", row_num=3, cells=[_cell_lbl("A3", "Vật liệu"), _cell_lbl("B3", "Vật liệu dây/vòng nối tiếp xúc nước mặn"), _cell_in("C3", inputs.get("nearshore_material"), "nearshore_material", "", "select", [{"value": "galvanized_steel", "label": "Thép mạ kẽm nhúng nóng (Khuyến nghị)"}, {"value": "ss316l", "label": "Inox 316L chống ăn mòn biển"}, {"value": "bare_copper", "label": "Đồng trần (CẤM nối chung thép trong nước mặn!)"}]), _cell_lbl("D3", "-"), _cell_lbl("E3", "CẢNH BÁO ĐỎ nếu chọn Đồng trần!" if ns["galvanic_alert"] else "Tương thích chống ăn mòn Galvanic"), _cell_st("F3", ns_corr_ok)]),
            ExcelRowModel(row_id="m08_n3", row_num=4, cells=[_cell_lbl("A4", "N_p"), _cell_lbl("B4", "Số lượng cọc móng dưới đài cọc cao"), _cell_in("C4", inputs.get("nearshore_n_piles"), "nearshore_n_piles", "cọc"), _cell_lbl("D4", "cọc"), _cell_lbl("E4", f"Hệ số che chắn nhóm η_p = {inputs.get('nearshore_eta_group')}"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m08_n4", row_num=5, cells=[_cell_lbl("A5", "D_p"), _cell_lbl("B5", "Đường kính ngoài cọc móng D_p"), _cell_in("C5", inputs.get("nearshore_D_pile_m"), "nearshore_D_pile_m", "m"), _cell_lbl("D5", "m"), _cell_lbl("E5", f"Lồng thép D_rebar = {inputs.get('nearshore_D_rebar_m')} m"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m08_n5", row_num=6, cells=[_cell_lbl("A6", "L_emb"), _cell_lbl("B6", "Chiều dài cọc ngàm sâu trong bùn sét L_emb"), _cell_in("C6", inputs.get("nearshore_L_emb_m"), "nearshore_L_emb_m", "m"), _cell_lbl("D6", "m"), _cell_lbl("E6", "25–50 m đặc thù bãi triều VN"), _cell_st("F6", "PASS")]),
            ExcelRowModel(row_id="m08_n6", row_num=7, cells=[_cell_lbl("A7", "ρ_bùn"), _cell_lbl("B7", "Điện trở suất bùn sét đáy bãi triều"), _cell_in("C7", inputs.get("nearshore_rho_mud_ohm_m"), "nearshore_rho_mud_ohm_m", "Ω·m"), _cell_lbl("D7", "Ω·m"), _cell_lbl("E7", f"ρ_bê tông = {inputs.get('nearshore_rho_conc_ohm_m')} Ω·m"), _cell_st("F7", "PASS")]),
            ExcelRowModel(row_id="m08_n7", row_num=8, cells=[_cell_lbl("A8", "ρ_nước"), _cell_lbl("B8", "Điện trở suất nước biển/nước lợ"), _cell_in("C8", inputs.get("nearshore_rho_sw_ohm_m"), "nearshore_rho_sw_ohm_m", "Ω·m"), _cell_lbl("D8", "Ω·m"), _cell_lbl("E8", "0.25–1.5 Ω·m"), _cell_st("F8", "PASS")]),
            ExcelRowModel(row_id="m08_n8", row_num=9, cells=[_cell_lbl("A9", "h_triều"), _cell_lbl("B9", "Mực nước Triều cường cực đại h_max"), _cell_in("C9", inputs.get("nearshore_h_tide_max_m"), "nearshore_h_tide_max_m", "m"), _cell_lbl("D9", "m"), _cell_lbl("E9", "So sánh với Triều kiệt h_0 = 0 m"), _cell_st("F9", "PASS")]),
            ExcelRowModel(row_id="m08_n9", row_num=10, cells=[_cell_lbl("A10", "η_p"), _cell_lbl("B10", "Hệ số sử dụng nhóm cọc (che chắn lẫn nhau)"), _cell_in("C10", inputs.get("nearshore_eta_group"), "nearshore_eta_group", "-"), _cell_lbl("D10", "-"), _cell_lbl("E10", "0.55–0.75"), _cell_st("F10", "PASS")]),
            _group_row(11, "KẾT QUẢ ĐỒNG THỜI 2 KỊCH BẢN: TRIỀU KIỆT (h0=0m, XẤU NHẤT) & TRIỀU CƯỜNG", 6),
            ExcelRowModel(row_id="m08_nr1", row_num=12, is_total=True, cells=[_cell_lbl("A12", "R_kiệt"), _cell_lbl("B12", "Điện trở nối đất Triều kiệt (h0 = 0 m — Kịch bản kiểm soát)"), _cell_fx("C12", ns["R_low_tide_ohm"], "Ω", ft[2].latex, ft[2].substituted, "IEC 61400-24"), _cell_lbl("D12", "Ω"), _cell_lbl("E12", f"1 cọc: R_bùn={ns['R_sb_1_ohm']} + R_BT={ns['R_conc_1_ohm']} Ω | GPR={ns['GPR_low_tide_V']} V"), _cell_st("F12", ns_low_ok)]),
            ExcelRowModel(row_id="m08_nr2", row_num=13, is_total=True, cells=[_cell_lbl("A13", "R_cường"), _cell_lbl("B13", f"Điện trở nối đất Triều cường (h0 = {inputs.get('nearshore_h_tide_max_m')} m)"), _cell_fx("C13", ns["R_high_tide_ohm"], "Ω"), _cell_lbl("D13", "Ω"), _cell_lbl("E13", f"R_nước 1 cọc = {ns['R_sw_1_ohm']} Ω | GPR={ns['GPR_high_tide_V']} V"), _cell_st("F13", ns_high_ok)]),
            ExcelRowModel(row_id="m08_nr3", row_num=14, cells=[_cell_lbl("A14", "Ăn mòn"), _cell_lbl("B14", "Kiểm tra Ăn mòn Galvanic Đồng–Thép (DNV-RP-B401)"), _cell_fx("C14", "CẤM ĐỒNG TRẦN" if ns["galvanic_alert"] else "AN TOÀN", "-"), _cell_lbl("D14", "-"), _cell_lbl("E14", f"Vật liệu chọn: {ns['material']}"), _cell_st("F14", ns_corr_ok)]),
        ]

        # Sheet 4: 4_Offshore_Monopile_Jacket
        off_r_ok = "PASS" if off["R_offshore_ohm"] <= 4.0 else "FAIL"
        off_gpr_ok = "PASS" if off["GPR_sea_V"] <= 500.0 else "WARN"
        off_gacp_ok = "PASS" if off["gacp_compatible"] else "FAIL"
        s_offshore = [
            _group_row(1, "SHEET 4: TUABIN NGOÀI KHƠI — MONOPILE / JACKET (DNV-RP-B401 & IEC 61400-24)", 6),
            ExcelRowModel(row_id="m08_f1", row_num=2, cells=[_cell_lbl("A2", "Loại móng"), _cell_lbl("B2", "Kết cấu móng tuabin ngoài khơi"), _cell_in("C2", inputs.get("offshore_type"), "offshore_type", "", "select", [{"value": "monopile", "label": "Móng đơn Monopile (D = 4–10 m)"}, {"value": "jacket", "label": "Móng giàn Jacket (3–4 chân thép)"}]), _cell_lbl("D2", "-"), _cell_lbl("E2", "DNV-RP-B401 / CDEGS"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m08_f2", row_num=3, cells=[_cell_lbl("A3", "D"), _cell_lbl("B3", "Đường kính ống Monopile hoặc 1 chân Jacket"), _cell_in("C3", inputs.get("offshore_D_m"), "offshore_D_m", "m"), _cell_lbl("D3", "m"), _cell_lbl("E3", f"Số chân Jacket N_leg = {inputs.get('offshore_n_legs')}"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m08_f3", row_num=4, cells=[_cell_lbl("A4", "N_leg"), _cell_lbl("B4", "Số chân móng Jacket (bỏ qua nếu Monopile)"), _cell_in("C4", inputs.get("offshore_n_legs"), "offshore_n_legs", "chân"), _cell_lbl("D4", "chân"), _cell_lbl("E4", f"Hệ số che chắn η_leg = {inputs.get('offshore_eta_leg')}"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m08_f4", row_num=5, cells=[_cell_lbl("A5", "h_nước"), _cell_lbl("B5", "Chiều sâu mực nước biển h_0"), _cell_in("C5", inputs.get("offshore_h_water_m"), "offshore_h_water_m", "m"), _cell_lbl("D5", "m"), _cell_lbl("E5", f"ρ_biển = {inputs.get('offshore_rho_sw_ohm_m')} Ω·m"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m08_f5", row_num=6, cells=[_cell_lbl("A6", "L_emb"), _cell_lbl("B6", "Chiều dài ngàm trong đáy biển L_emb"), _cell_in("C6", inputs.get("offshore_L_emb_m"), "offshore_L_emb_m", "m"), _cell_lbl("D6", "m"), _cell_lbl("E6", f"ρ_đáy biển = {inputs.get('offshore_rho_sb_ohm_m')} Ω·m"), _cell_st("F6", "PASS")]),
            ExcelRowModel(row_id="m08_f6", row_num=7, cells=[_cell_lbl("A7", "f_bare"), _cell_lbl("B7", "Hệ số diện tích trần/hư hại sơn phủ (DNV-RP-B401)"), _cell_in("C7", inputs.get("offshore_f_bare"), "offshore_f_bare", "-"), _cell_lbl("D7", "-"), _cell_lbl("E7", "0.15 = sơn epoxy mới; 1.0 = thép trần"), _cell_st("F7", "PASS")]),
            ExcelRowModel(row_id="m08_f7", row_num=8, cells=[_cell_lbl("A8", "ρ_sw"), _cell_lbl("B8", "Điện trở suất nước biển ρ_0"), _cell_in("C8", inputs.get("offshore_rho_sw_ohm_m"), "offshore_rho_sw_ohm_m", "Ω·m"), _cell_lbl("D8", "Ω·m"), _cell_lbl("E8", "0.20–0.35 Ω·m vùng biển nhiệt đới"), _cell_st("F8", "PASS")]),
            ExcelRowModel(row_id="m08_f8", row_num=9, cells=[_cell_lbl("A9", "ρ_sb"), _cell_lbl("B9", "Điện trở suất nền đất đáy biển ρ_1"), _cell_in("C9", inputs.get("offshore_rho_sb_ohm_m"), "offshore_rho_sb_ohm_m", "Ω·m"), _cell_lbl("D9", "Ω·m"), _cell_lbl("E9", f"Hệ số tương hỗ k_mut = {inputs.get('offshore_k_mut')}"), _cell_st("F9", "PASS")]),
            _group_row(10, "KẾT QUẢ TIẾP ĐỊA NGOÀI KHƠI, GPR MẶT BIỂN & DÂY NỐI ĐẲNG THẾ SÀN TRANSITION PIECE", 6),
            ExcelRowModel(row_id="m08_fr1", row_num=11, cells=[_cell_lbl("A11", "R_sw / R_sb"), _cell_lbl("B11", "Điện trở phần ngâm nước biển R_sw & ngàm đáy R_sb"), _cell_fx("C11", f"{off['R_sw_ohm']} / {off['R_sb_ohm']}", "Ω"), _cell_lbl("D11", "Ω"), _cell_lbl("E11", f"1 chân R_mp = {off['R_mp_leg_ohm']} Ω"), _cell_st("F11", "PASS")]),
            ExcelRowModel(row_id="m08_fr2", row_num=12, is_total=True, cells=[_cell_lbl("A12", "R_offshore"), _cell_lbl("B12", f"Điện trở nối đất tổng hợp ({off['offshore_type'].upper()})"), _cell_fx("C12", off["R_offshore_ohm"], "Ω", ft[2].latex, ft[2].substituted, "DNV-RP-B401"), _cell_lbl("D12", "Ω"), _cell_lbl("E12", "Yêu cầu ≤ 4.0 Ω (thường 0.01–0.35 Ω)"), _cell_st("F12", off_r_ok)]),
            ExcelRowModel(row_id="m08_fr3", row_num=13, is_total=True, cells=[_cell_lbl("A13", "GPR_biển"), _cell_lbl("B13", "Điện thế tăng GPR bề mặt biển (An toàn tàu CTV & Thợ lặn)"), _cell_fx("C13", off["GPR_sea_V"], "V"), _cell_lbl("D13", "V"), _cell_lbl("E13", f"Tại I_G = {o['I_G_A']} A (Mục tiêu ≤ 500 V)"), _cell_st("F13", off_gpr_ok)]),
            ExcelRowModel(row_id="m08_fr4", row_num=14, cells=[_cell_lbl("A14", "A_min TP"), _cell_lbl("B14", "Tiết diện dây nối đẳng thế sàn Transition Piece (Eq. 37)"), _cell_fx("C14", off["A_min_bonding_mm2"], "mm²", ft[0].latex, ft[0].substituted, "IEEE 80 Eq. 37"), _cell_lbl("D14", "mm²"), _cell_lbl("E14", "Tương thích Anode hy sinh GACP: " + ("ĐẠT" if off["gacp_compatible"] else "KHÔNG ĐẠT")), _cell_st("F14", off_gacp_ok)]),
        ]

        # Sheet 5: 5_TBA_va_TongHop (Substation IEEE 80 + All Sites + All Checks)
        s_tba_sum: List[ExcelRowModel] = [
            _group_row(1, "SHEET 5: TIẾP ĐỊA TBA (IEEE 80-2013) & TỔNG HỢP TẤT CẢ VỊ TRÍ TUABIN / TBA", 6),
        ]
        for idx, st in enumerate(o.get("sites_summary", []), start=2):
            s_tba_sum.append(ExcelRowModel(row_id=f"m08_site_{idx}", row_num=idx, cells=[
                _cell_lbl(f"A{idx}", st.get("site_id", f"TB{idx-1}")),
                _cell_fx(f"B{idx}", f"{st['rho_1_ohm_m']} / {st['rho_2_ohm_m']} Ω·m", "Ω·m"),
                _cell_fx(f"C{idx}", st["R_total_ohm"], "Ω"),
                _cell_fx(f"D{idx}", f"{st['E_m_V']} / {st['U_tx_V']} V", "V"),
                _cell_fx(f"E{idx}", f"{st['E_s_V']} / {st['U_b_V']} V", "V"),
                _cell_st(f"F{idx}", st["status"]),
            ]))
        r_chk_hdr = len(s_tba_sum) + 1
        s_tba_sum.append(_group_row(r_chk_hdr, "TỔNG HỢP KIỂM TRA TIÊU CHUẨN CHẾ ĐỘ HIỆN HÀNH (IEC 61400-24 / IEEE 80 / DNV-RP-B401)", 6))
        s_tba_sum.extend(_checks_sheet_rows(res, start_row=r_chk_hdr + 1))

        sheets = [
            ExcelSheetModel(sheet_id="wb08_s1", name="1_Do_Wenner_2Lop", color="#0891b2", subtitle="Đo Wenner 4 cọc & phân tích mô hình đất 2 lớp (ρ1, ρ2, H1 — IEEE Std 81)", columns=["Ký hiệu", "Thông số / Điểm đo", "Giá trị / Đo", "Mô hình / ĐV", "Diễn giải / Sai lệch", "Đáp ứng"], rows=s_wenner),
            ExcelSheetModel(sheet_id="wb08_s2", name="2_Onshore_Vong_LuoiVuong", color="#2563eb", subtitle="Tuabin Trên bờ: Vòng móng + Lưới vuông (Schwarz tương hỗ Rm) + Cọc/Giếng sâu + Utx/Ub", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Tiêu chuẩn / Ghi chú", "Đáp ứng"], rows=s_onshore),
            ExcelSheetModel(sheet_id="wb08_s3", name="3_Nearshore_BaiTrieu", color="#d97706", subtitle="Tuabin Gần bờ / Bãi triều: Đài cọc cao BTCT/Thép ở Triều kiệt (h=0) & Triều cường + Chống ăn mòn", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Tiêu chuẩn / Ghi chú", "Đáp ứng"], rows=s_nearshore),
            ExcelSheetModel(sheet_id="wb08_s4", name="4_Offshore_Monopile_Jacket", color="#0284c7", subtitle="Tuabin Ngoài khơi: Monopile / Jacket (f_bare DNV-RP-B401) + GPR mặt biển + GACP + Dây TP", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Tiêu chuẩn / Ghi chú", "Đáp ứng"], rows=s_offshore),
            ExcelSheetModel(sheet_id="wb08_s5", name="5_TBA_va_TongHop", color="#7c3aed", subtitle="Tiếp địa TBA (IEEE 80-2013) & Bảng tổng hợp toàn dự án (TB1..TBn, TBA)", columns=["Vị trí / Mã", "ρ1/ρ2 hoặc Hạng mục", "R_g / Tính toán", "Em/U_tx / Giới hạn", "Es/U_b / % Tải", "Đáp ứng"], rows=s_tba_sum),
            _make_appendix_sheet("WB08", "PHỤ LỤC TÍNH TOÁN TIẾP ĐỊA TUABIN GIÓ (TRÊN BỜ / GẦN BỜ / NGOÀI KHƠI) & TBA", "earthing_grid", {"L_x": inputs.get("L_x_m", 22), "L_y": inputs.get("L_y_m", 22), "D": inputs.get("D_spacing_m", 4.4), "n_wells": inputs.get("n_deep_wells", 1), "R_g": o["R_total_ohm"], "E_m": o["E_m_V"], "U_tx": o["U_tx_V"]}, s_onshore[1:9], res),
        ]

    elif mod_id == "M09":
        # Mirrors Tinh_Toan_Duong_Day_TongHop_BieuDo_IEEE_IEC_QCVN.xlsx (5 Sub-Items fully editable)
        acsr_opts = [{"value": k, "label": f"{v['name']} (R20={v['R20_ohm_km']} Ω/km, d={v['d_mm']}mm)"} for k, v in ACSR_CATALOG.items()]
        opgw_opts = [{"value": k, "label": f"{v['name']} (I²t={v['I2t_kA2s']} kA²s)"} for k, v in OPGW_CATALOG.items()]
        ins_opts = [{"value": k, "label": f"{v['name']} (D_bs={v['D_bs_mm']} mm)"} for k, v in INSULATOR_CATALOG.items()]
        s_9a = [
            _group_row(1, "HẠNG MỤC 9A: PHÁT NÓNG DÂY DẪN (QCVN 26:2025 & IEEE STD 738 — TÙY CHỈNH TOÀN BỘ)", 6),
            ExcelRowModel(row_id="m09_a0", row_num=2, cells=[_cell_lbl("A2", "Un"), _cell_lbl("B2", "Cấp điện áp đường dây"), _cell_in("C2", inputs.get("Un_kV"), "Un_kV", "kV"), _cell_lbl("D2", "kV"), _cell_lbl("E2", f"Um = {inputs.get('Um_kV')} kV (22–500 kV)"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m09_a0b", row_num=3, cells=[_cell_lbl("A3", "Dây dẫn"), _cell_lbl("B3", "Chọn dây dẫn ACSR từ Catalog"), _cell_in("C3", inputs.get("acsr_id"), "acsr_id", "", "select", acsr_opts), _cell_lbl("D3", "-"), _cell_lbl("E3", f"R20={o['R20_ohm_km']} Ω/km"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m09_a1", row_num=4, cells=[_cell_lbl("A4", "v_gió"), _cell_lbl("B4", "Tốc độ gió tính toán"), _cell_in("C4", inputs.get("wind_speed_m_s"), "wind_speed_m_s", "m/s"), _cell_lbl("D4", "m/s"), _cell_lbl("E4", f"T_mt={inputs.get('T_amb_C')}°C, T_max={inputs.get('T_cond_max_C')}°C"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m09_a1b", row_num=5, cells=[_cell_lbl("A5", "T_mt"), _cell_lbl("B5", "Nhiệt độ môi trường"), _cell_in("C5", inputs.get("T_amb_C"), "T_amb_C", "°C"), _cell_lbl("D5", "°C"), _cell_lbl("E5", f"Cao độ {inputs.get('elevation_m')} m"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m09_a2", row_num=6, cells=[_cell_lbl("A6", "I_load"), _cell_lbl("B6", "Dòng tải thiết kế ĐZ"), _cell_in("C6", inputs.get("I_load_A"), "I_load_A", "A"), _cell_lbl("D6", "A"), _cell_lbl("E6", f"I_QCVN={o['I_qcvn_A']} A | I_IEEE={o['I_ieee738_A']} A"), _cell_st("F6", res.checks[0].status)]),
        ]
        s_9b = [
            _group_row(1, "HẠNG MỤC 9B: THÔNG SỐ CHỌN DÂY CHỐNG SÉT OPGW & MA TRẬN 6 KỊCH BẢN (FIX BUG-12)", 6),
            ExcelRowModel(row_id="m09_b_in1", row_num=2, cells=[_cell_lbl("A2", "OPGW"), _cell_lbl("B2", "Chọn cáp quang chống sét OPGW"), _cell_in("C2", inputs.get("opgw_id"), "opgw_id", "", "select", opgw_opts), _cell_lbl("D2", "-"), _cell_lbl("E2", f"t_max={o['t_max_opgw_s']} s"), _cell_st("F2", res.checks[1].status)]),
            ExcelRowModel(row_id="m09_b_in2", row_num=3, cells=[_cell_lbl("A3", "I_nm 1P"), _cell_lbl("B3", "Dòng ngắn mạch 1 pha chạm đất"), _cell_in("C3", inputs.get("Isc_1p_kA"), "Isc_1p_kA", "kA"), _cell_lbl("D3", "kA"), _cell_lbl("E3", f"t_cắt = {inputs.get('t_opgw_s')} s, kp = {inputs.get('k_p_split')}"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m09_b_in3", row_num=4, cells=[_cell_lbl("A4", "t_cắt"), _cell_lbl("B4", "Thời gian chịu ngắn mạch OPGW"), _cell_in("C4", inputs.get("t_opgw_s"), "t_opgw_s", "s"), _cell_lbl("D4", "s"), _cell_lbl("E4", "0.1 – 1.0 s"), _cell_st("F4", "PASS")]),
            _group_row(5, "MA TRẬN 6 KỊCH BẢN NGẮN MẠCH OPGW", 6),
        ]
        for idx, m in enumerate(o.get("opgw_matrix", []), start=6):
            s_9b.append(ExcelRowModel(row_id=f"m09_b_{idx}", row_num=idx, cells=[_cell_lbl(f"A{idx}", m["scenario"]), _cell_lbl(f"B{idx}", o["opgw_name"]), _cell_fx(f"C{idx}", m["I_cp_kA"], "kA", ft[1].latex, ft[1].substituted), _cell_fx(f"D{idx}", m["I_req_kA"], "kA"), _cell_lbl(f"E{idx}", f"t_max={o['t_max_opgw_s']}s"), _cell_st(f"F{idx}", m["status"])]))
        s_9c = [
            _group_row(1, "HẠNG MỤC 9C: ỨNG SUẤT & ĐỘ VÕNG CARDANO + TỰ CHUYỂN L ≥ L_3k (FIX BUG-13)", 6),
            ExcelRowModel(row_id="m09_c1", row_num=2, cells=[_cell_lbl("A2", "L"), _cell_lbl("B2", "Khoảng cột thiết kế"), _cell_in("C2", inputs.get("span_L_m"), "span_L_m", "m"), _cell_lbl("D2", "m"), _cell_lbl("E2", f"L_3k = {o['L_3k_m']} m ({o['base_state']})"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m09_c2", row_num=3, cells=[_cell_lbl("A3", "H_treo"), _cell_lbl("B3", "Chiều cao điểm treo dây thấp nhất"), _cell_in("C3", inputs.get("H_attach_m"), "H_attach_m", "m"), _cell_lbl("D3", "m"), _cell_lbl("E3", f"H_đất = {o['H_ground_m']} m ≥ {o['H_qcvn_min_m']} m"), _cell_st("F3", res.checks[2].status)]),
            ExcelRowModel(row_id="m09_c2b", row_num=4, cells=[_cell_lbl("A4", "Q_tc gió"), _cell_lbl("B4", "Áp lực gió tiêu chuẩn vùng gió"), _cell_in("C4", inputs.get("Q_tc_wind_daN_m2"), "Q_tc_wind_daN_m2", "daN/m²"), _cell_lbl("D4", "daN/m²"), _cell_lbl("E4", f"Địa hình loại {inputs.get('terrain')}"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m09_c2c", row_num=5, cells=[_cell_lbl("A5", "Địa hình"), _cell_lbl("B5", "Dạng địa hình (TCVN 2737 / QCVN)"), _cell_in("C5", inputs.get("terrain"), "terrain", "", "select", [{"value": "A", "label": "Địa hình A (Trống trải / Biển)"}, {"value": "B", "label": "Địa hình B (Trung bình)"}, {"value": "C", "label": "Địa hình C (Che chắn / Đô thị)"}]), _cell_lbl("D5", "-"), _cell_lbl("E5", "Hệ số k_z"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m09_c3", row_num=6, is_total=True, cells=[_cell_lbl("A6", "f_max / σ2"), _cell_lbl("B6", "Độ võng cực đại & Ứng suất gió bão"), _cell_fx("C6", f"f={o['sag_maxT_m']}m | σ2={o['sigma_m2_daN_mm2']}", "m / daN/mm²", ft[2].latex, ft[2].substituted, "Cardano"), _cell_lbl("D6", "m"), _cell_lbl("E6", f"Residual = {o['cardano_residual']:.2e}"), _cell_st("F6", res.checks[2].status)]),
        ]
        s_9d = [
            _group_row(1, "HẠNG MỤC 9D: CHỌN CHUỖI CÁCH ĐIỆN & PHỤ KIỆN (IEC 60815)", 6),
            ExcelRowModel(row_id="m09_d1", row_num=2, cells=[_cell_lbl("A2", "Bát sứ"), _cell_lbl("B2", "Chọn loại bát cách điện"), _cell_in("C2", inputs.get("insulator_id"), "insulator_id", "", "select", ins_opts), _cell_lbl("D2", "-"), _cell_lbl("E2", f"Tỷ số đường rò = {o['creepage_ratio']}"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m09_d2", row_num=3, cells=[_cell_lbl("A3", "Mức ô nhiễm"), _cell_lbl("B3", "Cấp độ ô nhiễm môi trường"), _cell_in("C3", inputs.get("pollution_level"), "pollution_level", "", "select", [{"value": "I_Light", "label": "Cấp I — Nhẹ (16 mm/kV)"}, {"value": "II_Medium", "label": "Cấp II — Trung bình (20 mm/kV)"}, {"value": "III_Heavy", "label": "Cấp III — Nặng / Ven biển (25 mm/kV)"}, {"value": "IV_VeryHeavy", "label": "Cấp IV — Rất nặng (31 mm/kV)"}]), _cell_lbl("D3", "-"), _cell_lbl("E3", f"Lực yêu cầu F_ins = {o['F_ins_req_kN']} kN"), _cell_st("F3", res.checks[3].status)]),
            ExcelRowModel(row_id="m09_d3", row_num=4, is_total=True, cells=[_cell_lbl("A4", "Chuỗi Đỡ/Neo"), _cell_lbl("B4", "Số bát cách điện chọn (Đỡ / Neo)"), _cell_fx("C4", f"{o['n_do']} bát đỡ | {o['n_neo']} bát neo", "bát"), _cell_lbl("D4", "bát"), _cell_lbl("E4", f"p2 gió = {o['p2_wind_daN_m']} daN/m"), _cell_st("F4", res.checks[3].status)]),
        ]
        s_9e = [
            _group_row(1, "HẠNG MỤC 9E: NỐI ĐẤT CỘT ĐƯỜNG DÂY TRÊN KHÔNG (QCVN 26:2025/BCT)", 6),
            ExcelRowModel(row_id="m09_e1", row_num=2, cells=[_cell_lbl("A2", "ρ_đất"), _cell_lbl("B2", "Điện trở suất đất tại móng cột"), _cell_in("C2", inputs.get("rho_soil_ohm_m"), "rho_soil_ohm_m", "Ω·m"), _cell_lbl("D2", "Ω·m"), _cell_lbl("E2", f"Ngưỡng R_cp = {o['R_cp_ohm']} Ω"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m09_e2", row_num=3, cells=[_cell_lbl("A3", "Số tia"), _cell_lbl("B3", "Số tia tiếp địa kéo dài"), _cell_in("C3", inputs.get("n_rays"), "n_rays", "tia"), _cell_lbl("D3", "tia"), _cell_lbl("E3", "2 – 8 tia"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m09_e3", row_num=4, cells=[_cell_lbl("A4", "L_tia"), _cell_lbl("B4", "Chiều dài mỗi tia tiếp địa"), _cell_in("C4", inputs.get("L_ray_m"), "L_ray_m", "m"), _cell_lbl("D4", "m"), _cell_lbl("E4", f"San-Earth = {inputs.get('use_san_earth')}"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m09_e4", row_num=5, is_total=True, cells=[_cell_lbl("A5", "R_ht"), _cell_lbl("B5", "Điện trở nối đất cột tổng hợp"), _cell_fx("C5", o["R_ht_ohm"], "Ω"), _cell_lbl("D5", "Ω"), _cell_lbl("E5", f"Yêu cầu ≤ {o['R_cp_ohm']} Ω"), _cell_st("F5", res.checks[4].status)]),
        ]
        sheets = [
            ExcelSheetModel(sheet_id="wb09_s0", name="0_Tổng hợp 5 HM", color="#2563eb", subtitle="Khớp Tinh_Toan_Duong_Day_TongHop_BieuDo_IEEE_IEC_QCVN.xlsx", columns=["Mã", "Hạng mục", "Giá trị", "Giới hạn", "% Tải", "Đáp ứng"], rows=_checks_sheet_rows(res)),
            ExcelSheetModel(sheet_id="wb09_9a", name="1_Phát nóng", color="#16a34a", subtitle="9A: QCVN 26:2025 vs IEEE 738 (Tùy chỉnh ACSR / Gió / Nhiệt độ)", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Kết quả", "Đáp ứng"], rows=s_9a),
            ExcelSheetModel(sheet_id="wb09_9b", name="2_OPGW", color="#d97706", subtitle="9B: Chọn OPGW & Ma trận 6 kịch bản ngắn mạch", columns=["Kịch bản", "Loại dây", "I_cp (kA)", "kp·I_nm (kA)", "t_max", "Đáp ứng"], rows=s_9b),
            ExcelSheetModel(sheet_id="wb09_9c", name="3_Ứng suất Độ võng", color="#7c3aed", subtitle="9C: Nghiệm giải tích Cardano bậc 3 (Tùy chỉnh L, H_treo, Gió, Địa hình)", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Ghi chú", "Đáp ứng"], rows=s_9c),
            ExcelSheetModel(sheet_id="wb09_9d", name="4_Cách điện", color="#0891b2", subtitle="9D: Chọn bát sứ & cấp ô nhiễm IEC 60815", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Ghi chú", "Đáp ứng"], rows=s_9d),
            ExcelSheetModel(sheet_id="wb09_9e", name="5_Nối đất ĐZ", color="#dc2626", subtitle="9E: Tiếp địa móng cột ĐZ theo ρ_đất & số tia", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Ghi chú", "Đáp ứng"], rows=s_9e),
            _make_appendix_sheet("WB09", f"PHỤ LỤC THIẾT KẾ ĐƯỜNG DÂY TẢI ĐIỆN TRÊN KHÔNG {inputs.get('Un_kV', 110)} kV (5 HẠNG MỤC)", "ohl_catenary", {"span_L": inputs.get("span_L_m", 120), "sag_m": o["sag_maxT_m"], "H_attach": inputs.get("H_attach_m", 14), "H_ground": o["H_ground_m"], "n_do": o["n_do"], "n_neo": o["n_neo"], "R_ht": o["R_ht_ohm"]}, s_9a[1:] + s_9c[1:4], res),
        ]

    else:  # M10
        # Mirrors MoHinh_PTKKT_DPPA_6_CauHinh_IRR_FIRR_EIRR.xlsx
        s_six = [_group_row(1, "BẢNG TỔNG HỢP SO SÁNH 6 CẤU HÌNH NLTT & DPPA (FIX BUG-14: FCFF / FCFE / ECF)", 6)]
        for idx, c6 in enumerate(o.get("six_configs", []), start=2):
            ok6 = (c6["project_firr_pct"] or 0) > o["wacc_pct"]
            s_six.append(ExcelRowModel(row_id=f"m10_c_{idx}", row_num=idx, cells=[
                _cell_lbl(f"A{idx}", c6["label"]),
                _cell_fx(f"B{idx}", c6["project_firr_pct"] if c6["project_firr_pct"] is not None else "N/A", "%", ft[0].latex, ft[0].substituted),
                _cell_fx(f"C{idx}", c6["equity_firr_pct"] if c6["equity_firr_pct"] is not None else "N/A", "%"),
                _cell_fx(f"D{idx}", c6["eirr_pct"] if c6["eirr_pct"] is not None else "N/A", "%", ft[1].latex, ft[1].substituted),
                _cell_fx(f"E{idx}", f"{c6['lcoe_USD_MWh']} USD/MWh", "USD/MWh"),
                _cell_st(f"F{idx}", "PASS" if ok6 else "FAIL"),
            ]))
        s_in10 = [
            _group_row(1, "THÔNG SỐ ĐẦU VÀO MÔ HÌNH TÀI CHÍNH DPPA 22 KỲ (SỬA TRỰC TIẾP)", 6),
            ExcelRowModel(row_id="m10_i1", row_num=2, cells=[_cell_lbl("A2", "P_wind"), _cell_lbl("B2", "Công suất điện gió"), _cell_in("C2", inputs.get("P_wind_MW"), "P_wind_MW", "MW"), _cell_lbl("D2", "MW"), _cell_lbl("E2", f"CF={inputs.get('cf_wind_pct')}%"), _cell_st("F2", "PASS")]),
            ExcelRowModel(row_id="m10_i2", row_num=3, cells=[_cell_lbl("A3", "P_DPPA"), _cell_lbl("B3", "Giá bán điện DPPA"), _cell_in("C3", inputs.get("dppa_price_USD_MWh"), "dppa_price_USD_MWh", "USD/MWh"), _cell_lbl("D3", "USD/MWh"), _cell_lbl("E3", "NĐ 57/2025/NĐ-CP"), _cell_st("F3", "PASS")]),
            ExcelRowModel(row_id="m10_i3", row_num=4, cells=[_cell_lbl("A4", "k_loss"), _cell_lbl("B4", "Tổn thất mạng thu gom (từ WB06)"), _cell_in("C4", inputs.get("k_loss_pct"), "k_loss_pct", "%"), _cell_lbl("D4", "%"), _cell_lbl("E4", "Liên kết DAG WB06"), _cell_st("F4", "PASS")]),
            ExcelRowModel(row_id="m10_i4", row_num=5, cells=[_cell_lbl("A5", "Curtail"), _cell_lbl("B5", "Tỷ lệ cắt giảm công suất"), _cell_in("C5", inputs.get("curtailment_pct"), "curtailment_pct", "%"), _cell_lbl("D5", "%"), _cell_lbl("E5", "Giảm 50% nếu có BESS"), _cell_st("F5", "PASS")]),
            ExcelRowModel(row_id="m10_i5", row_num=6, cells=[_cell_lbl("A6", "r_debt"), _cell_lbl("B6", "Lãi suất vay thương mại"), _cell_in("C6", inputs.get("interest_rate_pct"), "interest_rate_pct", "%/năm"), _cell_lbl("D6", "%/năm"), _cell_lbl("E6", f"WACC = {o['wacc_pct']}%"), _cell_st("F6", "PASS")]),
        ]
        s_cf = [_group_row(1, "BẢNG DÒNG TIỀN 22 KỲ (Dev, XD, Năm 1..20 — MUSD)", 6)]
        periods = ["Dev", "XD"] + [f"Năm {i}" for i in range(1, len(o.get("fcff_MUSD", [])) - 1)]
        for i, per in enumerate(periods):
            r = i + 2
            s_cf.append(ExcelRowModel(row_id=f"m10_cf_{i}", row_num=r, cells=[
                _cell_lbl(f"A{r}", per),
                _cell_fx(f"B{r}", o["fcff_MUSD"][i], "MUSD"),
                _cell_fx(f"C{r}", o["fcfe_MUSD"][i], "MUSD"),
                _cell_fx(f"D{r}", o["ecf_MUSD"][i], "MUSD"),
                _cell_fx(f"E{r}", o["cum_fcff_MUSD"][i], "MUSD"),
                _cell_st(f"F{r}", "PASS" if o["cum_fcff_MUSD"][i] >= 0 else "WARN"),
            ]))
        sheets = [
            ExcelSheetModel(sheet_id="wb10_sum", name="TongHop_SoSanh (6 CH)", color="#2563eb", subtitle="Khớp MoHinh_PTKKT_DPPA_6_CauHinh_IRR_FIRR_EIRR.xlsx", columns=["Cấu hình", "Project FIRR (%)", "Equity FIRR (%)", "EIRR (%)", "LCOE", "Khả thi"], rows=s_six),
            ExcelSheetModel(sheet_id="wb10_in", name="1_Thông số DPPA", color="#0891b2", subtitle="Thông số đầu vào tài chính & kinh tế", columns=["Ký hiệu", "Thông số", "Giá trị", "Đơn vị", "Ghi chú", "Trạng thái"], rows=s_in10),
            ExcelSheetModel(sheet_id="wb10_cf", name="2_Dòng tiền 22 kỳ", color="#16a34a", subtitle="Tách bạch FCFF, FCFE, ECF (SCF=0.90)", columns=["Kỳ", "FCFF (MUSD)", "FCFE (MUSD)", "ECF (MUSD)", "FCFF Tích lũy", "Hoàn vốn"], rows=s_cf),
            _make_appendix_sheet("WB10", "PHỤ LỤC PHÂN TÍCH KINH TẾ – TÀI CHÍNH NLTT & DPPA 6 CẤU HÌNH", "dppa_summary", {"pfirr": o["project_firr_pct"], "efirr": o["equity_firr_pct"], "eirr": o["eirr_pct"], "wacc": o["wacc_pct"], "lcoe": o["lcoe_USD_MWh"], "payback": o["payback_yr"]}, s_in10[1:], res),
        ]

    res.sheets = sheets
    return res
