"""
Safe numeric helpers and v3.0 Excel-Sheet Workbench response models.
Supports Live Spreadsheet Grid cells (with fx KaTeX formula bar metadata),
A4 Calculation Appendix sheets, dynamic SVG diagram parameters, and automated Vietnamese conclusions.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

EPS = 1e-12


def safe_div(num: float, denom: float, fallback: float = 0.0) -> float:
    if abs(denom) <= EPS or not math.isfinite(denom) or not math.isfinite(num):
        return fallback
    val = num / denom
    return val if math.isfinite(val) else fallback


def safe_sqrt(x: float, fallback: float = 0.0) -> float:
    if not math.isfinite(x) or x <= 0.0:
        return fallback
    return math.sqrt(x)


def safe_log(x: float, fallback: float = 0.0) -> float:
    if not math.isfinite(x) or x <= EPS:
        return fallback
    return math.log(x)


class CheckItem(BaseModel):
    code: str
    name: str
    value: Optional[float] = None
    limit: Optional[float] = None
    unit: str = ""
    utilization_pct: Optional[float] = None
    status: Literal["PASS", "WARN", "FAIL"]
    standard: str = ""
    message: str = ""


class FormulaStep(BaseModel):
    step: str
    latex: str
    substituted: str
    result: str
    standard: str = ""


class RemediationTier(BaseModel):
    level: Literal[1, 2, 3]
    title: str
    description: str
    action_params: Dict[str, Any] = Field(default_factory=dict)


class ExcelCellModel(BaseModel):
    ref: str = Field(..., description="Tọa độ ô Excel, ví dụ C6")
    value: Any = Field(None, description="Giá trị hiển thị / chỉnh sửa")
    unit: str = Field("", description="Đơn vị")
    cell_type: Literal["label", "input", "formula", "status", "group_header"] = "formula"
    field_key: Optional[str] = Field(None, description="Tên trường input nếu cho phép sửa trực tiếp")
    input_kind: Optional[Literal["number", "select", "boolean", "text"]] = None
    options: Optional[List[Dict[str, Any]]] = None
    formula_latex: Optional[str] = Field(None, description="Công thức KaTeX hiện trên thanh fx")
    substituted_latex: Optional[str] = Field(None, description="Biểu thức thế số hiện trên thanh fx")
    standard: Optional[str] = None
    status: Optional[Literal["PASS", "WARN", "FAIL"]] = None
    col_span: int = 1


class ExcelRowModel(BaseModel):
    row_id: str
    row_num: int
    is_group: bool = False
    is_total: bool = False
    cells: List[ExcelCellModel]


class ExcelSheetModel(BaseModel):
    sheet_id: str
    name: str
    sheet_kind: Literal["grid", "appendix_a4", "catalog"] = "grid"
    color: str = "#2563eb"
    subtitle: str = ""
    group_headers: List[Dict[str, Any]] = Field(default_factory=list)
    columns: List[str] = Field(default_factory=list)
    rows: List[ExcelRowModel] = Field(default_factory=list)
    # Appendix A4 specific metadata
    appendix_title: Optional[str] = None
    diagram_type: Optional[str] = None
    diagram_params: Dict[str, Any] = Field(default_factory=dict)
    conclusion_vi: Optional[str] = None


class ModuleCalcResponse(BaseModel):
    module_id: str
    wb_id: str = ""
    module_name: str
    overall_status: Literal["PASS", "WARN", "FAIL"]
    outputs: Dict[str, Any]
    checks: List[CheckItem]
    formula_trace: List[FormulaStep]
    remediations: List[RemediationTier] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    downstream_exports: Dict[str, Any] = Field(default_factory=dict)
    conclusion_vi: str = ""
    sheets: List[ExcelSheetModel] = Field(default_factory=list)


class SweepRequest(BaseModel):
    base_inputs: Dict[str, Any] = Field(default_factory=dict)
    param_x: str
    x_min: float
    x_max: float
    steps: int = Field(21, ge=3, le=101)
    param_y: Optional[str] = None
    y_values: Optional[List[float]] = None


class SweepThreshold(BaseModel):
    name: str
    value: float
    unit: str = ""
    color: str = "#ef4444"


class SweepSeries(BaseModel):
    name: str
    unit: str = ""
    data: List[Optional[float]]
    color: Optional[str] = None
    series_type: Literal["line", "bar"] = "line"


class SweepResponse(BaseModel):
    module_id: str
    chart_title: str
    x_label: str
    y_label: str
    x_values: List[float]
    series: List[SweepSeries]
    thresholds: List[SweepThreshold] = Field(default_factory=list)
    extra_charts: List[Dict[str, Any]] = Field(default_factory=list)
