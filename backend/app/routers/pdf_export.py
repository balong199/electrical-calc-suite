"""
pdf_export.py — FastAPI router for customizable PDF Engineering Report preview & download.
Runs WeasyPrint in an isolated short-lived subprocess so native Cairo/Pango/FontConfig
C-heap memory is 100% reclaimed by the OS after every PDF render (prevents OOM 502 on
512 MB Render containers), with automatic fallback to Print-Ready HTML when WeasyPrint
or GTK/Pango libraries are unavailable (e.g. Windows 11 local).
"""
from __future__ import annotations

import re
import subprocess
import sys
import unicodedata
from typing import Any, Dict, List, Optional

from fastapi import APIRouter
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


_WEASYPRINT_WORKER = (
    "import sys; "
    "from weasyprint import HTML; "
    "html = sys.stdin.buffer.read().decode('utf-8'); "
    "pdf = HTML(string=html).write_pdf(); "
    "sys.stdout.buffer.write(pdf)"
)


def _render_weasyprint_isolated(html_str: str, timeout_s: int = 45) -> Optional[bytes]:
    """Compiles HTML to binary PDF in an isolated subprocess; returns None if unavailable or failed."""
    try:
        proc = subprocess.run(
            [sys.executable, "-c", _WEASYPRINT_WORKER],
            input=html_str.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout_s,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.startswith(b"%PDF-"):
            return proc.stdout
        return None
    except Exception:
        return None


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
def list_pdf_modules():
    """Returns all 9 selectable appendices so the React Report Builder can render dynamic checkboxes."""
    return {"version": "5.0", "modules": AVAILABLE_MODULES}


@router.post("/preview", response_class=HTMLResponse)
def preview_pdf_report(req: PdfReportRequest):
    """Returns standalone print-ready HTML for live iframe preview or browser Ctrl+P / Save as PDF."""
    html_str, _ = generate_report_html(req.model_dump())
    return HTMLResponse(content=html_str)


@router.post("/download")
def download_pdf_report(req: PdfReportRequest):
    """Renders real binary PDF via isolated WeasyPrint subprocess (reclaims 100% RAM) with print-ready HTML fallback."""
    html_str, normalized = generate_report_html(req.model_dump())
    raw_name = f"PLTT_{normalized['meta'].get('doc_code', 'DIEN')}_{normalized['meta'].get('stage', 'BCNCKT')}.pdf"
    filename = _safe_ascii_filename(raw_name)

    pdf_bytes = _render_weasyprint_isolated(html_str)
    if pdf_bytes is not None:
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    # Clean fallback when WeasyPrint or GTK/Pango libraries are unavailable:
    # returns print-ready HTML with exact CSS @page portrait + landscape so frontend opens Save-as-PDF dialog.
    return HTMLResponse(
        content=html_str,
        headers={"X-PDF-Fallback": "browser-print", "X-Suggested-Filename": filename},
    )
