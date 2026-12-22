#!/usr/bin/env python3
"""
Pass 1: Deep Scanner for local reference_library/ and cable catalog folders.
Scans ALL .pdf, .xlsx, .xls, .csv files recursively, builds an inventory of every
cable table/voltage/sheath/size found, and outputs a structured extraction manifest
so Antigravity can merge any extra local SKUs into backend/app/data/cable_catalog_master.json.
"""
import json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MASTER_PATH = ROOT / "backend" / "app" / "data" / "cable_catalog_master.json"
SEARCH_DIRS = [
    ROOT / "reference_library",
    ROOT / "cable_catalog",
    ROOT / "cable catalog",
]

STANDARD_SIZES = [16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300, 400, 500, 630, 800, 1000, 1200, 1400, 1600, 2000, 2500]
VOLT_PAT = re.compile(r"(0\.6/1|6/10|12/20|12\.7/22|18/30|20/35|26/35|36/66|38/66|64/110|76/132|87/161|127/220|127/230|290/500)\s*(?:\([0-9.]+\))?\s*kV", re.I)

def scan_pdf(path: Path):
    hits = {"file": str(path.relative_to(ROOT)), "type": "pdf", "pages": 0, "voltages": set(), "sheaths": set(), "sizes_found": set(), "page_summaries": []}
    try:
        import pdfplumber
        with pdfplumber.open(str(path)) as pdf:
            hits["pages"] = len(pdf.pages)
            for idx, page in enumerate(pdf.pages, 1):
                txt = page.extract_text() or ""
                vs = set(m.group(0) for m in VOLT_PAT.finditer(txt))
                shs = set(k for k in ["CAS", "SAS", "LEAD", "CWS", "SWA", "DSTA", "HYJQF41", "HYJSAF41", "CORRUGATED", "SMOOTH", "COPPER WIRE"] if k in txt.upper())
                szs = [s for s in STANDARD_SIZES if re.search(rf"\b{s}\b", txt)]
                if vs or (len(szs) >= 4):
                    hits["voltages"].update(vs)
                    hits["sheaths"].update(shs)
                    hits["sizes_found"].update(szs)
                    hits["page_summaries"].append({"page": idx, "voltages": sorted(vs), "sheaths": sorted(shs), "sizes_count": len(szs)})
    except ImportError:
        hits["error"] = "pdfplumber not installed (run: pip install pdfplumber pypdf)"
    except Exception as e:
        hits["error"] = str(e)
    hits["voltages"] = sorted(hits["voltages"])
    hits["sheaths"] = sorted(hits["sheaths"])
    hits["sizes_found"] = sorted(hits["sizes_found"])
    return hits

def scan_excel(path: Path):
    hits = {"file": str(path.relative_to(ROOT)), "type": path.suffix.lstrip("."), "sheets": []}
    try:
        if path.suffix.lower() == ".xlsx":
            import openpyxl
            wb = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
            hits["sheets"] = wb.sheetnames
        else:
            import xlrd
            wb = xlrd.open_workbook(str(path))
            hits["sheets"] = wb.sheet_names()
    except Exception as e:
        hits["error"] = str(e)
    return hits

def main():
    inventory = []
    for d in SEARCH_DIRS:
        if not d.exists():
            continue
        for p in sorted(d.rglob("*")):
            if p.is_file():
                ext = p.suffix.lower()
                if ext == ".pdf":
                    inventory.append(scan_pdf(p))
                elif ext in (".xlsx", ".xls"):
                    inventory.append(scan_excel(p))
    out_file = ROOT / "scripts" / "cable_scan_inventory_pass1.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump({"scanned_files": len(inventory), "files": inventory}, f, ensure_ascii=False, indent=2)
    print(f"[PASS 1] Scanned {len(inventory)} catalog/reference files -> {out_file}")
    for item in inventory:
        print(f"  - {item['file']} ({item['type']}): voltages={item.get('voltages', item.get('sheets'))}")

if __name__ == "__main__":
    main()
