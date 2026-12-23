"""
FastAPI Application v3.0 — Electrical Engineering Excel-Sheet Workbench + Multi-User Home Center.
- Strict JSONResponse (allow_nan=False) preventing NaN / Infinity
- Reference Library Ingestor endpoints (/api/v1/library/index, /api/v1/library/rescan, /api/v1/assets/drawings/{name})
- Multi-User Home Center SQLite endpoints (/api/v1/auth/*, /api/v1/projects/*, /api/v1/activity)
- 10 Workbooks (WB01..WB10 & M01..M10 aliases) with Excel Sheet Tabs + A4 Appendix + Sweep + Export
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Type

from fastapi import FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field, ValidationError

from app.core.catalog_db import (
    delete_custom_cable,
    filter_cables,
    get_derating_factors,
    get_full_catalog,
    save_custom_cable,
)
from app.core.dag_resolver import (
    MODULE_IDS,
    MODULE_META,
    WB_IDS,
    get_dag_graph,
    get_impacted_by_context_fields,
    normalize_module_id,
)
from app.core.home_center_db import (
    clone_project,
    create_project,
    delete_project,
    demo_switch_user,
    get_project_detail,
    get_user_by_token,
    init_home_center_db,
    list_activity_logs,
    list_projects,
    list_team_users,
    login_user,
    register_user,
    save_project_state,
)
from app.core.library_ingestor import (
    REF_LIB_DIR,
    load_library_index,
    run_full_library_scan,
)
from app.core.response_models import ModuleCalcResponse, SweepRequest, SweepResponse
from app.core.sheet_builder import attach_workbook_sheets
from app.core.standards_db import (
    EVN_QD789_TRV_RULE,
    IEC_60071_INSULATION,
    IEC_60724_LIMITS,
    IEC_60815_POLLUTION,
    IEC_60949_MATERIALS,
    IEC_60949_MEDIA,
    IEC_62271_100_TRV,
    QCVN_26_2025,
    VIETNAM_DPPA_STANDARDS,
)

from app.engines.m01_line_cable import M01Input, calculate_m01, sweep_m01
from app.engines.m02_ampacity import M02Input, calculate_m02, sweep_m02
from app.engines.m03_short_circuit import M03Input, calculate_m03, sweep_m03
from app.engines.m04_sheath_svl import M04Input, calculate_m04, sweep_m04
from app.engines.m05_hv_transients import M05Input, calculate_m05, generate_zno_emtp_data, sweep_m05
from app.engines.m06_collector_flow import M06Input, calculate_m06, sweep_m06
from app.engines.m07_reactive_poc import M07Input, calculate_m07, sweep_m07
from app.engines.m08_earthing import M08Input, calculate_m08, sweep_m08
from app.engines.m09_ohl_design import M09Input, calculate_m09, sweep_m09
from app.engines.m10_dppa_financial import M10Input, calculate_m10, sweep_m10
from app.reports.exporters import build_docx_report, build_xlsx_report
from app.routers import pdf_export


class StrictJSONResponse(JSONResponse):
    def render(self, content: Any) -> bytes:
        return json.dumps(content, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


init_home_center_db()

app = FastAPI(
    title="Electrical Engineering Excel-Sheet Workbench & Home Center API (v3.0)",
    version="3.0.0",
    default_response_class=StrictJSONResponse,
)

_raw_origins = os.getenv("ALLOWED_ORIGINS", "*").strip()
_allowed_origins = [o.strip().rstrip("/") for o in _raw_origins.split(",") if o.strip()] if _raw_origins else ["*"]
_is_wildcard_cors = "*" in _allowed_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if _is_wildcard_cors else _allowed_origins,
    allow_credentials=not _is_wildcard_cors,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-PDF-Fallback", "X-Suggested-Filename", "Content-Disposition"],
)
app.include_router(pdf_export.router)


def _format_vietnamese_errors(errors: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    formatted = []
    for err in errors:
        loc = ".".join(str(x) for x in err.get("loc", []))
        err_type = err.get("type", "")
        raw_msg = err.get("msg", "")
        if "greater_than_equal" in err_type:
            vn_msg = f"Trường '{loc}' phải lớn hơn hoặc bằng {err.get('ctx', {}).get('ge', 0)}."
        elif "greater_than" in err_type:
            vn_msg = f"Trường '{loc}' phải là số dương (> {err.get('ctx', {}).get('gt', 0)})."
        elif "less_than_equal" in err_type:
            vn_msg = f"Trường '{loc}' vượt quá giới hạn tối đa (≤ {err.get('ctx', {}).get('le', '')})."
        elif "missing" in err_type:
            vn_msg = f"Thiếu trường dữ liệu bắt buộc '{loc}'."
        else:
            vn_msg = f"Lỗi dữ liệu tại '{loc}': {raw_msg}"
        formatted.append({"field": loc, "message": vn_msg, "type": err_type})
    return formatted


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> StrictJSONResponse:
    return StrictJSONResponse(
        status_code=422,
        content={"error": "Dữ liệu đầu vào không hợp lệ (HTTP 422)", "details": _format_vietnamese_errors(exc.errors())},
    )


MODULE_REGISTRY: Dict[str, Dict[str, Any]] = {
    "M01": {"model": M01Input, "calc": calculate_m01, "sweep": sweep_m01},
    "M02": {"model": M02Input, "calc": calculate_m02, "sweep": sweep_m02},
    "M03": {"model": M03Input, "calc": calculate_m03, "sweep": sweep_m03},
    "M04": {"model": M04Input, "calc": calculate_m04, "sweep": sweep_m04},
    "M05": {"model": M05Input, "calc": calculate_m05, "sweep": sweep_m05},
    "M06": {"model": M06Input, "calc": calculate_m06, "sweep": sweep_m06},
    "M07": {"model": M07Input, "calc": calculate_m07, "sweep": sweep_m07},
    "M08": {"model": M08Input, "calc": calculate_m08, "sweep": sweep_m08},
    "M09": {"model": M09Input, "calc": calculate_m09, "sweep": sweep_m09},
    "M10": {"model": M10Input, "calc": calculate_m10, "sweep": sweep_m10},
}


def _extract_token(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    if authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return authorization.strip()


def _require_user(authorization: Optional[str]) -> Dict[str, Any]:
    user = get_user_by_token(_extract_token(authorization))
    if not user:
        # Fallback to default team admin if no header sent (for direct API testing)
        users = list_team_users()
        if users:
            return users[0]
        raise HTTPException(status_code=401, detail="Vui lòng đăng nhập vào Home Center.")
    return user


# ============================================================================
# HEALTH, CATALOG, STANDARDS, DAG & REFERENCE LIBRARY
# ============================================================================
@app.get("/health")
def health() -> Dict[str, Any]:
    return {"status": "ok", "version": "5.0.0", "modules": MODULE_IDS, "workbooks": WB_IDS}


class CustomCableReq(BaseModel):
    id: Optional[str] = None
    name: str = Field(..., min_length=2)
    manufacturer: str = Field("Custom / Tự nhập")
    Un_kV: float = Field(35.0, gt=0)
    cores: int = Field(3, ge=1, le=4)
    conductor_material: str = Field("Cu")
    section_mm2: float = Field(300.0, gt=0)
    r_c_mm: float = Field(10.2, gt=0)
    r_i_mm: float = Field(20.7, gt=0)
    d_outer_mm: float = Field(98.0, gt=0)
    R20_ohm_km: float = Field(0.0601, gt=0)
    R90_ohm_km: Optional[float] = Field(None, gt=0)
    X_ohm_km: float = Field(0.115, ge=0)
    C_uF_km: float = Field(0.245, ge=0)
    eps_r: float = Field(2.5, gt=0.5)
    tan_d: float = Field(0.001, ge=0)
    sheath_material: str = Field("Cu")
    sheath_section_mm2: float = Field(50.0, gt=0)
    sheath_r_mean_mm: float = Field(22.0, gt=0)
    sheath_thickness_mm: float = Field(1.2, gt=0)
    I_amp_A: float = Field(520.0, gt=0)
    is_submarine: bool = Field(False)
    notes: str = Field("")


@app.get("/api/v1/catalog")
def api_catalog() -> Dict[str, Any]:
    return get_full_catalog()


@app.get("/api/catalog/cables")
@app.get("/api/v1/catalog/cables")
def api_filter_cables(
    environment: Optional[str] = Query(None),
    application: Optional[str] = Query(None),
    voltage_class: Optional[str] = Query(None),
    u_n_kV: Optional[float] = Query(None),
    sheath_code: Optional[str] = Query(None),
    manufacturer: Optional[str] = Query(None),
    screen_type: Optional[str] = Query(None),
    area_mm2: Optional[float] = Query(None),
    q: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
) -> Dict[str, Any]:
    return filter_cables(
        environment=environment,
        application=application,
        voltage_class=voltage_class,
        u_n_kV=u_n_kV,
        sheath_code=sheath_code,
        manufacturer=manufacturer,
        screen_type=screen_type,
        area_mm2=area_mm2,
        q=q,
        search=search,
    )


@app.get("/api/catalog/derating-factors")
@app.get("/api/v1/catalog/derating-factors")
def api_derating_factors() -> Dict[str, Any]:
    return get_derating_factors()


@app.post("/api/v1/catalog/cables")
def api_add_custom_cable(req: CustomCableReq) -> Dict[str, Any]:
    data = req.model_dump()
    if data.get("R90_ohm_km") is None:
        alpha = 0.00393 if data["conductor_material"].upper() == "CU" else 0.00403
        data["R90_ohm_km"] = round(data["R20_ohm_km"] * (1.0 + alpha * 70.0), 5)
    saved = save_custom_cable(data)
    return {"cable": saved, "catalog": get_full_catalog()}


@app.delete("/api/v1/catalog/cables/{cable_id}")
def api_delete_custom_cable(cable_id: str) -> Dict[str, Any]:
    ok = delete_custom_cable(cable_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy mã cáp tự tạo '{cable_id}'.")
    return {"deleted": True, "catalog": get_full_catalog()}


@app.get("/api/v1/standards")
def api_standards() -> Dict[str, Any]:
    return {
        "iec_60949_materials": IEC_60949_MATERIALS, "iec_60949_media": IEC_60949_MEDIA,
        "iec_60724_limits": IEC_60724_LIMITS, "iec_60071_insulation": IEC_60071_INSULATION,
        "iec_62271_100_trv": IEC_62271_100_TRV, "evn_qd789_trv_rule": EVN_QD789_TRV_RULE,
        "qcvn_26_2025": QCVN_26_2025, "iec_60815_pollution": IEC_60815_POLLUTION,
        "vietnam_dppa": VIETNAM_DPPA_STANDARDS,
    }


@app.get("/api/v1/library/index")
def api_library_index() -> Dict[str, Any]:
    return load_library_index()


@app.post("/api/v1/library/rescan")
def api_library_rescan() -> Dict[str, Any]:
    return run_full_library_scan()


@app.get("/api/v1/assets/drawings/{filename}")
def api_get_drawing(filename: str) -> Response:
    safe_name = Path(filename).name
    fpath = REF_LIB_DIR / "04_drawings_diagrams" / safe_name
    if not fpath.exists() or not fpath.is_file():
        raise HTTPException(status_code=404, detail=f"Không tìm thấy hình vẽ '{safe_name}'.")
    return FileResponse(str(fpath))


@app.get("/api/v1/dag")
def api_dag() -> Dict[str, Any]:
    return get_dag_graph()


class DagImpactRequest(BaseModel):
    changed_fields: List[str] = []


@app.post("/api/v1/dag/impact")
def api_dag_impact(req: DagImpactRequest) -> Dict[str, List[str]]:
    return get_impacted_by_context_fields(req.changed_fields)


# ============================================================================
# MULTI-USER HOME CENTER (AUTH + WORKSPACES + ACTIVITY)
# ============================================================================
class RegisterReq(BaseModel):
    email: str = Field(..., min_length=4)
    password: str = Field(..., min_length=4)
    full_name: str = Field(..., min_length=2)
    role: str = "Kỹ sư Thiết kế"
    department: str = "Phòng Hệ thống Điện"


class LoginReq(BaseModel):
    email: str
    password: str


class DemoSwitchReq(BaseModel):
    user_id: str


@app.get("/api/v1/auth/team")
def api_team_users() -> List[Dict[str, Any]]:
    return list_team_users()


@app.post("/api/v1/auth/register")
def api_register(req: RegisterReq) -> Any:
    try:
        return register_user(req.email, req.password, req.full_name, req.role, req.department)
    except ValueError as exc:
        return StrictJSONResponse(status_code=400, content={"error": str(exc)})


@app.post("/api/v1/auth/login")
def api_login(req: LoginReq) -> Any:
    try:
        return login_user(req.email, req.password)
    except ValueError as exc:
        return StrictJSONResponse(status_code=401, content={"error": str(exc)})


@app.post("/api/v1/auth/demo-switch")
def api_demo_switch(req: DemoSwitchReq) -> Any:
    try:
        return demo_switch_user(req.user_id)
    except ValueError as exc:
        return StrictJSONResponse(status_code=404, content={"error": str(exc)})


@app.get("/api/v1/auth/me")
def api_auth_me(authorization: Optional[str] = Header(None)) -> Dict[str, Any]:
    user = get_user_by_token(_extract_token(authorization))
    if not user:
        users = list_team_users()
        return {"authenticated": False, "user": users[0] if users else None}
    return {"authenticated": True, "user": user}


class CreateProjectReq(BaseModel):
    name: str = Field(..., min_length=2)
    code: str = Field("ECS-2026", min_length=2)
    description: str = ""
    voltage_level: str = "220/35 kV"
    category: str = "Điện gió & TBA"
    visibility: str = "team"
    initial_state: Optional[Dict[str, Any]] = None


class SaveProjectReq(BaseModel):
    state: Dict[str, Any]
    visibility: Optional[str] = None


@app.get("/api/v1/projects")
def api_list_projects(authorization: Optional[str] = Header(None)) -> List[Dict[str, Any]]:
    user = get_user_by_token(_extract_token(authorization))
    return list_projects(user["id"] if user else None)


@app.post("/api/v1/projects")
def api_create_project(req: CreateProjectReq, authorization: Optional[str] = Header(None)) -> Dict[str, Any]:
    user = _require_user(authorization)
    return create_project(user, req.name, req.code, req.description, req.voltage_level, req.category, req.visibility, req.initial_state)


@app.get("/api/v1/projects/{project_id}")
def api_get_project(project_id: str) -> Dict[str, Any]:
    proj = get_project_detail(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Không tìm thấy dự án.")
    return proj


@app.put("/api/v1/projects/{project_id}")
def api_save_project(project_id: str, req: SaveProjectReq, authorization: Optional[str] = Header(None)) -> Dict[str, Any]:
    user = _require_user(authorization)
    try:
        return save_project_state(project_id, user, req.state, req.visibility)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/v1/projects/{project_id}/clone")
def api_clone_project(project_id: str, authorization: Optional[str] = Header(None)) -> Dict[str, Any]:
    user = _require_user(authorization)
    try:
        return clone_project(project_id, user)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.delete("/api/v1/projects/{project_id}")
def api_delete_project(project_id: str, authorization: Optional[str] = Header(None)) -> Dict[str, str]:
    user = _require_user(authorization)
    delete_project(project_id, user)
    return {"status": "deleted"}


@app.get("/api/v1/activity")
def api_activity() -> List[Dict[str, Any]]:
    return list_activity_logs(15)


# ============================================================================
# 10 WORKBOOK CALCULATION, SWEEP & EXPORT ENDPOINTS (WB01..WB10 / M01..M10)
# ============================================================================
@app.get("/api/v1/defaults/{module_id}")
def api_module_defaults(module_id: str) -> Dict[str, Any]:
    mid = normalize_module_id(module_id)
    if mid not in MODULE_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy Workbook '{module_id}'.")
    model_cls: Type[BaseModel] = MODULE_REGISTRY[mid]["model"]
    return {"module_id": mid, "wb_id": MODULE_META[mid]["wb_id"], "meta": MODULE_META[mid], "defaults": model_cls().model_dump()}


@app.post("/api/v1/calc/{module_id}", response_model=ModuleCalcResponse)
def api_calc_module(module_id: str, payload: Dict[str, Any]) -> Any:
    mid = normalize_module_id(module_id)
    if mid not in MODULE_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy Workbook '{module_id}'.")
    entry = MODULE_REGISTRY[mid]
    model_cls: Type[BaseModel] = entry["model"]
    calc_fn: Callable[[Any], ModuleCalcResponse] = entry["calc"]
    try:
        validated = model_cls(**payload)
    except ValidationError as exc:
        return StrictJSONResponse(status_code=422, content={"error": f"Dữ liệu đầu vào {mid} không hợp lệ (HTTP 422)", "details": _format_vietnamese_errors(exc.errors())})
    try:
        res = calc_fn(validated)
        return attach_workbook_sheets(mid, validated.model_dump(), res)
    except ValueError as exc:
        return StrictJSONResponse(status_code=422, content={"error": f"Vi phạm ràng buộc kỹ thuật {mid}", "details": [{"field": "business_rule", "message": str(exc), "type": "value_error"}]})


@app.post("/api/v1/sweep/{module_id}", response_model=SweepResponse)
def api_sweep_module(module_id: str, req: SweepRequest) -> Any:
    mid = normalize_module_id(module_id)
    if mid not in MODULE_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy Workbook '{module_id}'.")
    sweep_fn: Callable[[SweepRequest], SweepResponse] = MODULE_REGISTRY[mid]["sweep"]
    try:
        return sweep_fn(req)
    except ValidationError as exc:
        return StrictJSONResponse(status_code=422, content={"error": f"Tham số quét {mid} không hợp lệ (HTTP 422)", "details": _format_vietnamese_errors(exc.errors())})
    except ValueError as exc:
        return StrictJSONResponse(status_code=422, content={"error": f"Lỗi quét tham số {mid}", "details": [{"field": "sweep", "message": str(exc), "type": "value_error"}]})


class ReportRequest(BaseModel):
    project_name: str = "Dự án Điện gió & TBA 500/220/35 kV"
    context: Dict[str, Any] = {}
    modules_results: Dict[str, Dict[str, Any]] = {}


@app.post("/api/v1/export/{wb_id}")
def api_export_workbook(wb_id: str, payload: Dict[str, Any], format: str = Query("xlsx")) -> Response:
    mid = normalize_module_id(wb_id)
    if mid not in MODULE_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy Workbook '{wb_id}'.")
    model_cls: Type[BaseModel] = MODULE_REGISTRY[mid]["model"]
    calc_fn: Callable[[Any], ModuleCalcResponse] = MODULE_REGISTRY[mid]["calc"]
    validated = model_cls(**payload)
    res = attach_workbook_sheets(mid, validated.model_dump(), calc_fn(validated))
    if format.lower() == "docx":
        data = build_docx_report(f"Phụ lục {res.wb_id}", {}, {mid: res.model_dump()})
        return Response(content=data, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={"Content-Disposition": f'attachment; filename="{res.wb_id}_PhuLuc.docx"'})
    data = build_xlsx_report(f"Bảng tính {res.wb_id}", {}, {mid: res.model_dump()})
    return Response(content=data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f'attachment; filename="{res.wb_id}_BangTinh.xlsx"'})


@app.post("/api/v1/reports/docx")
def api_export_docx(req: ReportRequest) -> Response:
    content = build_docx_report(req.project_name, req.context, req.modules_results)
    return Response(content=content, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={"Content-Disposition": 'attachment; filename="ThuyetMinh_KyThuatDien_V3.docx"'})


@app.post("/api/v1/reports/xlsx")
def api_export_xlsx(req: ReportRequest) -> Response:
    content = build_xlsx_report(req.project_name, req.context, req.modules_results)
    return Response(content=content, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": 'attachment; filename="BangTinh_KyThuatDien_V3.xlsx"'})


class ZnORequest(BaseModel):
    Ur_kV: float = 420.0
    Upl_kV: float = 990.0
    Ups_kV: float = 830.0


@app.post("/api/v1/reports/zno", response_class=PlainTextResponse)
def api_export_zno(req: ZnORequest) -> Response:
    text = generate_zno_emtp_data(req.Ur_kV, req.Upl_kV, req.Ups_kV)
    return Response(content=text.encode("utf-8"), media_type="text/plain; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="ZnOdata_EMTP.txt"'})
