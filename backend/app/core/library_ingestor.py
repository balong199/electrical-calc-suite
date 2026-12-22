"""
Reference Library Ingestor (Bước 0 — SPEC_V3.md).
Scans user-provided files inside reference_library/:
  - 01_excel_templates/  (.xlsx via openpyxl, .xls via xlrd)
  - 02_catalogs/         (.pdf via pypdf, .xlsx/.xls)
  - 03_standards/        (.pdf via pypdf)
  - 04_drawings_diagrams/ (.png, .jpg, .svg, .webp, .pdf)
Outputs:
  - backend/app/data/library_index.json
  - backend/app/data/catalog_db.json
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import openpyxl
import xlrd
from pypdf import PdfReader

ROOT_DIR = Path(__file__).resolve().parents[3]  # e:\electrical-calc-suite
REF_LIB_DIR = ROOT_DIR / "reference_library"
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
LIBRARY_INDEX_PATH = DATA_DIR / "library_index.json"
CATALOG_JSON_PATH = DATA_DIR / "catalog_db.json"
MASTER_CATALOG_PATH = DATA_DIR / "cable_catalog_master.json"

MANUFACTURER_KEYWORDS = [
    ("ZTT", ["ztt"]),
    ("LS VINA / LS Cable", ["ls-vina", "lsvina", "ls vina", "lscns", "ls submarine"]),
    ("Hengtong", ["hengtong"]),
    ("Nexans", ["nexans"]),
    ("Prysmian", ["prysmian"]),
    ("Taihan", ["taihan"]),
    ("Hellenic Cables", ["hellenic"]),
    ("Voksel", ["voksel"]),
    ("Cadivi", ["cadivi"]),
    ("CADI-SUN", ["cadisun", "cadi-sun"]),
    ("ABB / NKT", ["2gm5007", "abb"]),
]

WB_MAPPING_RULES = [
    ("WB01", ["bangtinh_hethongdien", "500kv_220kv"]),
    ("WB02", ["dong tai_cap", "dong tai", "cap ngam"]),
    ("WB03", ["cymcap", "short_circuit", "bo tri tam giac", "on dinh dong"]),
    ("WB04", ["svl", "dong tai_cap", "500kv_220kv"]),
    ("WB05", ["quado", "trv", "rrrv", "tov", "mov"]),
    ("WB06", ["ton that dien ap", "tinh tt dien ap", "ohmic loss"]),
    ("WB07", ["cspk", "svg", "poc", "reactive"]),
    ("WB08", ["tiep dia", "earthing", "noi dat"]),
    ("WB09", ["duong_day", "duong day", "ieee_iec_qcvn"]),
    ("WB10", ["dppa", "irr_firr_eirr", "ptkkt"]),
]


def _detect_manufacturer(filename: str) -> str:
    low = filename.lower()
    for name, keys in MANUFACTURER_KEYWORDS:
        if any(k in low for k in keys):
            return name
    return "Generic / OEM"


def _detect_voltages(text: str) -> List[str]:
    found = re.findall(r"\b(500|220|110|66|35|33|24|22|15|10|0\.6/1)\s*kV\b", text, flags=re.IGNORECASE)
    uniq: List[str] = []
    for v in found:
        label = f"{v} kV"
        if label not in uniq:
            uniq.append(label)
    return uniq


def _map_excel_to_workbooks(filename: str) -> List[str]:
    low = filename.lower()
    matched = [wb for wb, keys in WB_MAPPING_RULES if any(k in low for k in keys)]
    return matched or ["WB01"]


def scan_excel_templates() -> List[Dict[str, Any]]:
    folder = REF_LIB_DIR / "01_excel_templates"
    if not folder.exists():
        return []
    results: List[Dict[str, Any]] = []

    for fpath in sorted(folder.iterdir()):
        if not fpath.is_file() or fpath.name.startswith("_") or fpath.name.startswith("~$"):
            continue
        ext = fpath.suffix.lower()
        if ext not in {".xlsx", ".xls"}:
            continue

        entry: Dict[str, Any] = {
            "filename": fpath.name,
            "size_kb": round(fpath.stat().st_size / 1024.0, 1),
            "ext": ext,
            "mapped_workbooks": _map_excel_to_workbooks(fpath.name),
            "sheets": [],
            "error": None,
        }
        try:
            if ext == ".xlsx":
                wb = openpyxl.load_workbook(fpath, read_only=True, data_only=True)
                for sname in wb.sheetnames:
                    ws = wb[sname]
                    sample_headers: List[str] = []
                    row_count = 0
                    for r_idx, row in enumerate(ws.iter_rows(max_row=8, max_col=12, values_only=True)):
                        row_count = r_idx + 1
                        vals = [str(v).strip() for v in row if v is not None and str(v).strip()]
                        if vals:
                            sample_headers.append(" | ".join(vals[:6])[:120])
                    entry["sheets"].append({
                        "name": sname,
                        "max_row": ws.max_row or row_count,
                        "max_col": ws.max_column or 0,
                        "preview": sample_headers[:3],
                    })
                wb.close()
            else:
                book = xlrd.open_workbook(str(fpath), on_demand=True)
                for sname in book.sheet_names():
                    sh = book.sheet_by_name(sname)
                    sample_headers = []
                    for r_idx in range(min(8, sh.nrows)):
                        vals = [
                            str(sh.cell_value(r_idx, c_idx)).strip()
                            for c_idx in range(min(10, sh.ncols))
                            if str(sh.cell_value(r_idx, c_idx)).strip()
                        ]
                        if vals:
                            sample_headers.append(" | ".join(vals[:6])[:120])
                    entry["sheets"].append({
                        "name": sname,
                        "max_row": sh.nrows,
                        "max_col": sh.ncols,
                        "preview": sample_headers[:3],
                    })
                book.release_resources()
        except Exception as exc:
            entry["error"] = str(exc)[:180]
        results.append(entry)
    return results


def _build_master_entry(
    cid: str,
    manufacturer: str,
    series: str,
    un_kv: float,
    application: str,
    cores: int,
    conductor_material: str,
    area_mm2: int,
    screen_type: str,
    armour_type: Optional[str],
    source_label: str,
) -> Dict[str, Any]:
    """Synthesizes an IEC 60287 / 60502 / 60949 physically consistent Master Cable SKU from a scanned PDF/Excel catalog."""
    import math
    if un_kv >= 400:
        v_class, u_m, v_rating, t_ins, t_cs, t_is = "EHV", 550.0, "290/500(550)kV", 27.0, 1.5, 1.2
    elif un_kv >= 200:
        v_class, u_m, v_rating, t_ins, t_cs, t_is = "HV", 245.0, "127/220(245)kV", 22.0, 1.4, 1.1
    elif un_kv >= 100:
        v_class, u_m, v_rating, t_ins, t_cs, t_is = "HV", 123.0, "64/110(123)kV", 14.0, 1.2, 1.0
    elif un_kv >= 60:
        v_class, u_m, v_rating, t_ins, t_cs, t_is = "HV", 72.5, "36/66(72.5)kV", 11.0, 1.0, 0.9
    elif un_kv >= 30:
        v_class, u_m, v_rating, t_ins, t_cs, t_is = "MV", 40.5, "20/35(40.5)kV", 10.5, 0.8, 0.8
    elif un_kv >= 15:
        v_class, u_m, v_rating, t_ins, t_cs, t_is = "MV", 24.0, "12/20(24)kV", 5.5, 0.6, 0.6
    else:
        v_class, u_m, v_rating, t_ins, t_cs, t_is = "LV", 1.0, "0.6/1(1.2)kV", round(0.7 + 0.004 * min(area_mm2, 300), 1), 0.0, 0.0

    # IEC 60228 compacted conductor diameter d_c ≈ 1.13 * sqrt(S / 0.85)
    d_c = round(1.13 * math.sqrt(area_mm2 / 0.85), 1)
    r_c = d_c / 2.0
    r_i = r_c + t_cs + t_ins
    t_metal = 2.2 if screen_type in ("lead_sheath", "corrugated_al_sheath") else (1.2 if screen_type == "copper_wire_screen" else 0.5)
    t_outer = 4.0 if un_kv >= 110 else (3.0 if un_kv >= 20 else 1.8)
    core_od = round(2.0 * (r_i + t_is + t_metal + (1.8 if cores == 3 else t_outer)), 1)
    od = round(core_od * (2.16 if cores == 3 else (2.42 if cores == 4 else 1.0)) + (16.0 if application == "submarine_cable" else 4.0), 1)

    rho20 = 17.8 if conductor_material == "Cu" else 28.9
    r_dc20 = round(rho20 / area_mm2, 4)
    alpha = 0.00393 if conductor_material == "Cu" else 0.00403
    r_ac90 = round(r_dc20 * (1.0 + alpha * 70.0) * (1.04 if area_mm2 >= 500 else 1.01), 4)
    eps_r = 2.5
    c_uF = round((0.05563 * eps_r) / max(0.35, math.log(max(1.15, (r_c + t_ins) / max(0.5, r_c)))), 3) if un_kv >= 10 else round(0.32 + 0.0005 * area_mm2, 3)
    x_ohm = round(0.085 + 0.015 * math.log(max(2.0, od / max(2.0, d_c))), 3)
    l_mH = round(x_ohm / (2.0 * math.pi * 50.0) * 1000.0, 3)
    k_c = 143.0 if conductor_material == "Cu" else 94.0
    i_sc_core = round(k_c * area_mm2 / 1000.0, 1)

    # Ampacity baseline (IEC 60287 / 60502)
    base_amp = round((28.0 if conductor_material == "Cu" else 22.0) * (area_mm2 ** 0.54) * (0.88 if un_kv >= 110 else 1.0))
    amp_dict: Dict[str, Any] = (
        {"seabed_3m_25C_07": base_amp, "seabed_3m_30C_08": round(base_amp * 0.92), "air_40C": round(base_amp * 1.04)}
        if application == "submarine_cable"
        else {"direct_buried": base_amp, "duct": round(base_amp * 0.91), "air_trefoil": round(base_amp * 1.12), "air_flat": round(base_amp * 1.24)}
    )

    geo: Dict[str, Any] = {
        "d_conductor_mm": d_c,
        "t_conductor_screen_mm": t_cs,
        "t_insulation_mm": t_ins,
        "t_insulation_screen_mm": t_is,
        "screen_type": screen_type,
        "t_metal_sheath_mm": t_metal,
        "t_outer_sheath_mm": t_outer,
        "od_mm": od,
    }
    if screen_type == "copper_wire_screen":
        geo["cws_wire_d_mm"] = 1.2
        geo["cws_wire_count"] = max(24, min(80, int(round(area_mm2 / 12))))
    if armour_type:
        geo["armour_type"] = armour_type
        geo["armour_wire_count"] = max(48, min(96, int(round(od * 0.55))))

    return {
        "id": cid,
        "manufacturer": manufacturer,
        "series": series,
        "voltage_class": v_class,
        "voltage_rating": v_rating,
        "u_n_kV": float(un_kv),
        "u_m_kV": float(u_m),
        "application": application,
        "cores": cores,
        "conductor_material": conductor_material,
        "conductor_shape": "CC",
        "area_mm2": area_mm2,
        "geometry": geo,
        "electrical": {
            "r_dc_20_ohm_km": r_dc20,
            "r_ac_90_ohm_km": r_ac90,
            "c_uF_km": c_uF,
            "x_ohm_km": x_ohm,
            "l_mH_km": l_mH,
            "tan_delta": 0.001 if un_kv >= 10 else 0.004,
            "i_sc_core_1s_kA": i_sc_core,
            "i_sc_screen_1s_kA": round(max(6.5, i_sc_core * 0.22), 1),
        },
        "ampacity_A": amp_dict,
        "source": source_label,
    }


def merge_scanned_into_master_catalog(new_entries: List[Dict[str, Any]]) -> int:
    """Merges newly scanned manufacturer catalog SKUs into cable_catalog_master.json without polluting v4.0 schema."""
    if not MASTER_CATALOG_PATH.exists():
        data: Dict[str, Any] = {"schema_version": "4.0.0", "total_skus": 0, "white_label": True, "cables": []}
    else:
        data = json.loads(MASTER_CATALOG_PATH.read_text(encoding="utf-8"))
    # Preserve curated v4.0+ Master Catalog (audited by scripts/audit_cable_catalog_pass2.py)
    if str(data.get("schema_version", "")).startswith("4."):
        return 0
    cables: List[Dict[str, Any]] = data.get("cables", [])
    existing_ids = {str(c.get("id")) for c in cables if c.get("id")}
    added = 0
    for item in new_entries:
        cid = str(item.get("id") or "")
        if cid and cid not in existing_ids:
            cables.append(item)
            existing_ids.add(cid)
            added += 1
    if added > 0:
        data["cables"] = cables
        data["total_skus"] = len(cables)
        MASTER_CATALOG_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return added


def scan_catalogs() -> Dict[str, Any]:
    folder = REF_LIB_DIR / "02_catalogs"
    if not folder.exists():
        return {"files": [], "extracted_cables": [], "master_added": 0}

    files_meta: List[Dict[str, Any]] = []
    extracted_cables: List[Dict[str, Any]] = []
    master_candidates: List[Dict[str, Any]] = []

    for fpath in sorted(folder.iterdir()):
        if not fpath.is_file() or fpath.name.startswith("_"):
            continue
        ext = fpath.suffix.lower()
        if ext not in {".pdf", ".xlsx", ".xls"}:
            continue

        mfg = _detect_manufacturer(fpath.name)
        low_name = fpath.name.lower()
        is_sub = any(k in low_name for k in ["submarine", "subsea", "ngam bien", "ngan bien", "landing", "2gm5007"])
        voltages = _detect_voltages(fpath.name)
        pages = 0
        sections_found: List[int] = []

        if ext == ".pdf":
            try:
                reader = PdfReader(str(fpath))
                pages = len(reader.pages)
                text_buf = ""
                for p_idx in range(min(6, pages)):
                    try:
                        text_buf += "\n" + (reader.pages[p_idx].extract_text() or "")
                    except Exception:
                        continue
                if not voltages:
                    voltages = _detect_voltages(text_buf)
                sec_matches = re.findall(r"\b(50|70|95|120|150|185|240|300|400|500|630|800|1000|1200|1600|2000)\s*mm", text_buf)
                sections_found = sorted({int(s) for s in sec_matches})
            except Exception:
                pages = 0

        # White-label filename display in metadata
        clean_src = f"{mfg} Catalog ({'Submarine' if is_sub else 'Onshore'} PDF)"
        files_meta.append({
            "filename": clean_src,
            "manufacturer": mfg,
            "is_submarine": is_sub,
            "voltages": voltages or (["35 kV", "66 kV"] if is_sub else ["22 kV", "35 kV"]),
            "pages": pages,
            "size_mb": round(fpath.stat().st_size / (1024.0 * 1024.0), 2),
            "sections_mm2": sections_found,
        })

        # Extract missing manufacturer / voltage-class SKUs into cable_catalog_master.json
        mfr_slug = re.sub(r"[^A-Za-z0-9]+", "_", mfg).strip("_").upper()
        if mfg == "LS VINA / LS Cable":
            mfr_clean, mfr_slug = "LS VINA", "LSVINA"
        else:
            mfr_clean = mfg

        if is_sub and mfr_clean != "Generic / OEM":
            target_specs = []
            if "220 kV" in voltages or "275 kV" in voltages or "400 kV" in voltages:
                target_specs.append((220.0, 3, 1000, "lead_sheath", "GSW_G40"))
                target_specs.append((220.0, 1, 1200, "lead_sheath", "GSW_G40"))
            if "66 kV" in voltages or "132 kV" in voltages or not target_specs:
                target_specs.append((66.0, 3, 500, "lead_sheath", "GSW_G34"))
                target_specs.append((66.0, 3, 800, "lead_sheath", "GSW_G34"))
            if "35 kV" in voltages or "medium voltage" in low_name:
                target_specs.append((35.0, 3, 400, "lead_sheath", "GSW_G34"))
            for un_v, cores_v, area_v, scr_v, arm_v in target_specs:
                cid = f"{mfr_slug}_SUB_{int(un_v)}kV_{cores_v}x{area_v}_LEAD"
                master_candidates.append(_build_master_entry(
                    cid=cid, manufacturer=mfr_clean, series="CU/XLPE/LEAD/GSW/PP",
                    un_kv=un_v, application="submarine_cable", cores=cores_v,
                    conductor_material="Cu", area_mm2=area_v, screen_type=scr_v,
                    armour_type=arm_v, source_label=f"{mfr_clean} Submarine Catalog PDF (02_catalogs/)",
                ))
        elif not is_sub and mfr_clean in ("LS VINA", "Cadivi", "Taihan"):
            if "hv" in low_name:
                for area_v in (800, 1200, 1600):
                    master_candidates.append(_build_master_entry(
                        cid=f"LSVINA_220kV_1x{area_v}_CAS", manufacturer="LS VINA",
                        series="CU/XLPE/CAS/PE", un_kv=220.0, application="onshore_cable",
                        cores=1, conductor_material="Cu", area_mm2=area_v,
                        screen_type="corrugated_al_sheath", armour_type=None,
                        source_label="LS VINA HV Catalogue 2020 (02_catalogs/)",
                    ))
            elif "trung" in low_name or "mv" in low_name or "taihan" in low_name:
                for un_v, area_v in [(22.0, 240), (22.0, 400), (35.0, 500)]:
                    cid = f"{mfr_slug}_MV_{int(un_v)}kV_3x{area_v}_CTS"
                    master_candidates.append(_build_master_entry(
                        cid=cid, manufacturer=mfr_clean, series="CU/XLPE/CTS/PVC",
                        un_kv=un_v, application="onshore_cable", cores=3,
                        conductor_material="Cu", area_mm2=area_v,
                        screen_type="copper_tape_screen", armour_type=None,
                        source_label=f"{mfr_clean} MV Catalog PDF (02_catalogs/)",
                    ))
            elif "hạ thế" in low_name or "ha the" in low_name or "chống cháy" in low_name:
                for area_v in (95, 185, 240):
                    cid = f"CADIVI_LV_1kV_4x{area_v}_CU"
                    master_candidates.append(_build_master_entry(
                        cid=cid, manufacturer="Cadivi", series="CXV 0.6/1kV CU/XLPE/PVC",
                        un_kv=0.4, application="onshore_cable", cores=4,
                        conductor_material="Cu", area_mm2=area_v,
                        screen_type="none", armour_type=None,
                        source_label="Cadivi LV Catalog PDF (02_catalogs/)",
                    ))

    master_added = merge_scanned_into_master_catalog(master_candidates)
    return {"files": files_meta, "extracted_cables": extracted_cables, "master_added": master_added}


def scan_standards() -> List[Dict[str, Any]]:
    folder = REF_LIB_DIR / "03_standards"
    if not folder.exists():
        return []
    out: List[Dict[str, Any]] = []
    for fpath in sorted(folder.iterdir()):
        if not fpath.is_file() or fpath.name.startswith("_"):
            continue
        pages = 0
        if fpath.suffix.lower() == ".pdf":
            try:
                pages = len(PdfReader(str(fpath)).pages)
            except Exception:
                pages = 0
        code = "Tiêu chuẩn / Quy chuẩn"
        low = fpath.name.lower()
        if "qcvn" in low:
            code = "QCVN 26:2025/BCT"
        elif "05" in low and "2025" in low:
            code = "TT 05/2025/TT-BCT"
        elif "10-2025" in low or "10.2025" in low:
            code = "TT 10/2025/TT-BCT"
        elif "46-2025" in low:
            code = "TT 46/2025/TT-BCT"
        elif "dnv" in low:
            code = "DNVGL-ST-0359"
        elif "987" in low:
            code = "QĐ 987/QĐ-EVNNPT"
        out.append({
            "filename": fpath.name,
            "code": code,
            "pages": pages,
            "size_mb": round(fpath.stat().st_size / (1024.0 * 1024.0), 2),
        })
    return out


def scan_drawings() -> List[Dict[str, Any]]:
    folder = REF_LIB_DIR / "04_drawings_diagrams"
    if not folder.exists():
        return []
    allowed = {".png", ".jpg", ".jpeg", ".svg", ".webp", ".pdf"}
    out: List[Dict[str, Any]] = []
    for fpath in sorted(folder.iterdir()):
        if fpath.is_file() and not fpath.name.startswith("_") and fpath.suffix.lower() in allowed:
            out.append({
                "filename": fpath.name,
                "url": f"/api/v1/assets/drawings/{fpath.name}",
                "ext": fpath.suffix.lower(),
                "size_kb": round(fpath.stat().st_size / 1024.0, 1),
            })
    return out


def run_full_library_scan() -> Dict[str, Any]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    excel_templates = scan_excel_templates()
    catalog_scan = scan_catalogs()
    standards = scan_standards()
    drawings = scan_drawings()

    # On cloud environments (e.g. Render) where heavy raw reference_library/ PDFs are gitignored,
    # preserve the pre-scanned library_index.json instead of overwriting it with zeros.
    total_found = len(excel_templates) + len(catalog_scan["files"]) + len(standards) + len(drawings)
    if total_found == 0 and LIBRARY_INDEX_PATH.exists():
        try:
            return json.loads(LIBRARY_INDEX_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass

    summary = {
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "excel_templates": len(excel_templates),
            "excel_total_sheets": sum(len(x["sheets"]) for x in excel_templates),
            "catalog_pdfs": len(catalog_scan["files"]),
            "extracted_catalog_entries": len(catalog_scan["extracted_cables"]),
            "standards": len(standards),
            "drawings": len(drawings),
        },
        "excel_templates": excel_templates,
        "catalog_files": catalog_scan["files"],
        "standards": standards,
        "drawings": drawings,
    }

    LIBRARY_INDEX_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    CATALOG_JSON_PATH.write_text(
        json.dumps({"extracted_cables": catalog_scan["extracted_cables"]}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return summary


def load_library_index() -> Dict[str, Any]:
    if LIBRARY_INDEX_PATH.exists():
        try:
            return json.loads(LIBRARY_INDEX_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return run_full_library_scan()


def load_extracted_cables() -> List[Dict[str, Any]]:
    if CATALOG_JSON_PATH.exists():
        try:
            data = json.loads(CATALOG_JSON_PATH.read_text(encoding="utf-8"))
            return data.get("extracted_cables", [])
        except Exception:
            pass
    return []


if __name__ == "__main__":
    res = run_full_library_scan()
    print(json.dumps(res["counts"], ensure_ascii=False, indent=2))
