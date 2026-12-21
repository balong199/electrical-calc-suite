"""
Report Exporters v3.0:
- Word (.docx) via python-docx (A4 engineering calculation appendix)
- Excel (.xlsx) via openpyxl with REAL dynamic Excel formulas (=COUNTA, =COUNTIF, =IF, =SUM, =MAX, =AVERAGE)
"""
from __future__ import annotations

import io
from datetime import datetime
from typing import Any, Dict

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.core.dag_resolver import MODULE_META


def build_docx_report(project_name: str, context: Dict[str, Any], modules_results: Dict[str, Dict[str, Any]]) -> bytes:
    doc = Document()
    title = doc.add_heading("PHỤ LỤC THUYẾT MINH TÍNH TOÁN KỸ THUẬT ĐIỆN & TÀI CHÍNH NLTT", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    sub = doc.add_paragraph(f"Dự án: {project_name}")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].bold = True
    sub.runs[0].font.size = Pt(13)

    meta_p = doc.add_paragraph(f"Ngày xuất: {datetime.now().strftime('%d/%m/%Y %H:%M')} | Chuẩn IEC / IEEE / QCVN 26:2025/BCT / TT 05/2025/TT-BCT")
    meta_p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading("1. Thông số Chung Hệ thống (ProjectContext)", level=1)
    ctx_table = doc.add_table(rows=1, cols=3)
    ctx_table.style = "Table Grid"
    for i, h in enumerate(["Thông số", "Giá trị", "Ghi chú"]):
        ctx_table.rows[0].cells[i].text = h
    for k, v in context.items():
        r = ctx_table.add_row().cells
        r[0].text, r[1].text, r[2].text = str(k), str(v), "Đồng bộ qua DAG"

    doc.add_heading("2. Kết quả Chi tiết theo Workbook (WB01–WB10)", level=1)
    for mod_id in sorted(modules_results.keys()):
        res = modules_results[mod_id]
        wb_id = res.get("wb_id") or MODULE_META.get(mod_id, {}).get("wb_id", mod_id)
        mod_name = res.get("module_name") or MODULE_META.get(mod_id, {}).get("name", mod_id)
        doc.add_heading(f"{wb_id} ({mod_id}): {mod_name} — [{res.get('overall_status', 'PASS')}]", level=2)

        if res.get("conclusion_vi"):
            p_c = doc.add_paragraph(res["conclusion_vi"])
            p_c.runs[0].italic = True

        checks = res.get("checks", [])
        if checks:
            tbl = doc.add_table(rows=1, cols=6)
            tbl.style = "Table Grid"
            for idx, h in enumerate(["Mã", "Hạng mục", "Giá trị", "Giới hạn", "% Tải", "Kết quả"]):
                tbl.rows[0].cells[idx].text = h
            for c in checks:
                r = tbl.add_row().cells
                r[0].text = str(c.get("code", ""))
                r[1].text = str(c.get("name", ""))
                r[2].text = f"{c.get('value', '-')} {c.get('unit', '')}".strip()
                r[3].text = f"{c.get('limit', '-')} {c.get('unit', '')}".strip()
                r[4].text = f"{c.get('utilization_pct', '-')}%" if c.get("utilization_pct") is not None else "-"
                r[5].text = str(c.get("status", ""))

        for step in res.get("formula_trace", []):
            p = doc.add_paragraph(style="List Bullet")
            p.add_run(f"{step.get('step', '')}: ").bold = True
            p.add_run(f"{step.get('result', '')} [{step.get('standard', '')}]")

        for rem in res.get("remediations", []):
            p = doc.add_paragraph(style="List Bullet")
            p.add_run(f"Gợi ý Cấp {rem.get('level')}: {rem.get('title')} — ").bold = True
            p.add_run(str(rem.get("description", "")))

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def build_xlsx_report(project_name: str, context: Dict[str, Any], modules_results: Dict[str, Dict[str, Any]]) -> bytes:
    wb = Workbook()
    ws_sum = wb.active
    ws_sum.title = "TongHop_10Workbooks"

    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    bold_font = Font(bold=True)
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws_sum["A1"] = f"BẢNG TÍNH KỸ THUẬT ĐIỆN EXCEL WORKBENCH v3.0 — {project_name}"
    ws_sum["A1"].font = Font(bold=True, size=13, color="1E3A8A")

    for col_idx, text in enumerate(["Workbook", "Tên Nhóm Tính toán", "Số Hạng mục", "Đạt (PASS)", "Lỗi (FAIL)", "Tỷ lệ Đạt (%)", "Trạng thái"], start=1):
        cell = ws_sum.cell(row=3, column=col_idx, value=text)
        cell.fill, cell.font, cell.alignment, cell.border = header_fill, header_font, Alignment(horizontal="center"), border

    row_cursor = 4
    for mod_id in sorted(modules_results.keys()):
        res = modules_results[mod_id]
        wb_id = res.get("wb_id") or mod_id
        sheet_name = wb_id[:31]
        ws_mod = wb.create_sheet(title=sheet_name)
        ws_mod["A1"] = f"{wb_id}: {res.get('module_name', mod_id)}"
        ws_mod["A1"].font = Font(bold=True, size=12, color="1E3A8A")

        for c_i, h in enumerate(["Mã", "Hạng mục Kiểm tra", "Giá trị", "Giới hạn", "Đơn vị", "% Tải (Công thức)", "Trạng thái", "Tiêu chuẩn"], start=1):
            c = ws_mod.cell(row=3, column=c_i, value=h)
            c.fill, c.font, c.border = header_fill, header_font, border

        checks = res.get("checks", [])
        r_m = 4
        for chk in checks:
            ws_mod.cell(row=r_m, column=1, value=chk.get("code", "")).border = border
            ws_mod.cell(row=r_m, column=2, value=chk.get("name", "")).border = border
            val, lim = chk.get("value"), chk.get("limit")
            ws_mod.cell(row=r_m, column=3, value=val if isinstance(val, (int, float)) else 0).border = border
            ws_mod.cell(row=r_m, column=4, value=lim if isinstance(lim, (int, float)) else 0).border = border
            ws_mod.cell(row=r_m, column=5, value=chk.get("unit", "")).border = border
            ws_mod.cell(row=r_m, column=6, value=f"=IF(D{r_m}=0,0,ROUND(C{r_m}/D{r_m}*100,1))").border = border
            ws_mod.cell(row=r_m, column=7, value=chk.get("status", "PASS")).border = border
            ws_mod.cell(row=r_m, column=8, value=chk.get("standard", "")).border = border
            r_m += 1

        last_chk_row = max(4, r_m - 1)
        ws_mod.cell(row=r_m + 1, column=1, value="TỔNG KẾT").font = bold_font
        ws_mod.cell(row=r_m + 1, column=2, value="Số hạng mục PASS:").font = bold_font
        ws_mod.cell(row=r_m + 1, column=3, value=f'=COUNTIF(G4:G{last_chk_row},"PASS")')
        ws_mod.cell(row=r_m + 1, column=5, value="Tải max (%):").font = bold_font
        ws_mod.cell(row=r_m + 1, column=6, value=f"=MAX(F4:F{last_chk_row})")

        if res.get("conclusion_vi"):
            ws_mod.cell(row=r_m + 3, column=1, value="KẾT LUẬN:").font = bold_font
            ws_mod.cell(row=r_m + 3, column=2, value=res["conclusion_vi"])

        ws_sum.cell(row=row_cursor, column=1, value=wb_id).border = border
        ws_sum.cell(row=row_cursor, column=2, value=res.get("module_name", mod_id)).border = border
        ws_sum.cell(row=row_cursor, column=3, value=f"=COUNTA('{sheet_name}'!G4:G{last_chk_row})").border = border
        ws_sum.cell(row=row_cursor, column=4, value=f'=COUNTIF(\'{sheet_name}\'!G4:G{last_chk_row},"PASS")').border = border
        ws_sum.cell(row=row_cursor, column=5, value=f'=COUNTIF(\'{sheet_name}\'!G4:G{last_chk_row},"FAIL")').border = border
        ws_sum.cell(row=row_cursor, column=6, value=f"=IF(C{row_cursor}=0,100,ROUND(D{row_cursor}/C{row_cursor}*100,1))").border = border
        ws_sum.cell(row=row_cursor, column=7, value=f'=IF(E{row_cursor}>0,"FAIL","PASS")').border = border
        row_cursor += 1

    if row_cursor > 4:
        last_s = row_cursor - 1
        ws_sum.cell(row=row_cursor + 1, column=2, value="TỔNG CỘNG TOÀN DỰ ÁN").font = bold_font
        ws_sum.cell(row=row_cursor + 1, column=3, value=f"=SUM(C4:C{last_s})").font = bold_font
        ws_sum.cell(row=row_cursor + 1, column=4, value=f"=SUM(D4:D{last_s})").font = bold_font
        ws_sum.cell(row=row_cursor + 1, column=5, value=f"=SUM(E4:E{last_s})").font = bold_font
        ws_sum.cell(row=row_cursor + 1, column=6, value=f"=AVERAGE(F4:F{last_s})").font = bold_font

    for ws in wb.worksheets:
        for col in ws.columns:
            max_len = max((len(str(cell.value or "")) for cell in col), default=12)
            ws.column_dimensions[col[0].column_letter].width = min(45, max(14, max_len + 3))

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
