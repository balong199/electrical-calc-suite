"""
pdf_export.py — FastAPI router for customizable PDF Engineering Report preview & download.
Supports WeasyPrint (if available) OR Playwright/Chromium OR Print-Ready HTML fallback so Render & Local never fail.
"""
from __future__ import annotations
import re
import unicodedata
from typing import Any, Dict, List
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field

from app.reports.report_schemas import AVAILABLE_MODULES
from app.reports.pdf_report_engine import generate_report_html

router = APIRouter(prefix="/api/reports/pdf", tags=["PDF Engineering Report"])


def _safe_ascii_filename(raw: str, fallback: str = "PLTT_DIEN_BCNCKT.pdf") -> str:
    """Normalizes Vietnamese / Unicode characters to safe ASCII for HTTP headers (latin-1 compliant)."""
    s = (raw or "").replace("Đ", "D").replace("đ", "d")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("._-")
    if not s:
        return fallback
    if not s.lower().endswith(".pdf"):
        s += ".pdf"
    return s


class PdfReportRequest(BaseModel):
    meta: Dict[str, Any] = Field(default_factory=dict)
    selected_modules: List[str] = Field(default_factory=list)
    cable_cases: List[Dict[str, Any]] = Field(default_factory=list)
    short_circuit_cases: List[Dict[str, Any]] = Field(default_factory=list)
    feeders: List[Dict[str, Any]] = Field(default_factory=list)
    wtg_earthing_units: List[Dict[str, Any]] = Field(default_factory=list)
    ohl_ampacity_cases: List[Dict[str, Any]] = Field(default_factory=list)
    gsw_cases: List[Dict[str, Any]] = Field(default_factory=list)
    sag_tension_cases: List[Dict[str, Any]] = Field(default_factory=list)
    insulator_hardware: Dict[str, Any] = Field(default_factory=dict)
    ohl_earthing_cases: List[Dict[str, Any]] = Field(default_factory=list)


@router.get("/modules")
async def list_pdf_modules():
    """Returns all 9 selectable appendices so the React Report Builder can render dynamic checkboxes."""
    return {"version": "5.0", "modules": AVAILABLE_MODULES}


@router.post("/preview", response_class=HTMLResponse)
async def preview_pdf_report(req: PdfReportRequest):
    """Returns standalone print-ready HTML for live iframe preview or browser Ctrl+P / Save as PDF."""
    html_str, _ = generate_report_html(req.model_dump())
    return HTMLResponse(content=html_str)


@router.post("/download")
async def download_pdf_report(req: PdfReportRequest):
    """Renders real binary PDF via WeasyPrint (preferred on Render/Linux) with clean error fallback."""
    html_str, normalized = generate_report_html(req.model_dump())
    raw_name = f"PLTT_{normalized['meta'].get('doc_code', 'DIEN')}_{normalized['meta'].get('stage', 'BCNCKT')}.pdf"
    filename = _safe_ascii_filename(raw_name)
    try:
        from weasyprint import HTML  # type: ignore
        pdf_bytes = HTML(string=html_str).write_pdf()
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except (ImportError, OSError):
        # Clean fallback when WeasyPrint or system GTK/Pango libraries are unavailable (Windows / slim Linux):
        # returns print-ready HTML with exact CSS @page portrait + landscape so frontend triggers Save-as-PDF.
        return HTMLResponse(
            content=html_str,
            headers={"X-PDF-Fallback": "browser-print", "X-Suggested-Filename": filename},
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF render error: {exc}") from exc
