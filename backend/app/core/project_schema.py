"""
Unified ProjectContext JSON Schema shared across all 10 Workbooks (WB01-WB10 / M01-M10).
"""
from __future__ import annotations

from typing import Dict, Any, Optional
from pydantic import BaseModel, Field, model_validator


class ProjectContext(BaseModel):
    project_name: str = Field("Dự án Điện gió & TBA 500/220/35 kV", min_length=1)
    project_code: str = Field("ECS-V3-001")
    engineer: str = Field("Kỹ sư Hệ thống Điện")

    Un_kV: float = Field(500.0, gt=0)
    Um_kV: float = Field(550.0, gt=0)
    f_Hz: float = Field(50.0, gt=0, le=60.0)
    Isc_3p_kA: float = Field(40.0, ge=0)
    Isc_1p_kA: float = Field(35.0, ge=0)
    Ik2E_kA: float = Field(8.47, ge=0)
    X_R_ratio: float = Field(14.1, gt=0)
    T_amb_C: float = Field(25.0, ge=-20.0, le=65.0)
    rho_soil_ohm_m: float = Field(100.0, gt=0)
    rho_T_K_m_W: float = Field(1.0, gt=0)
    t_fault_s: float = Field(0.5, gt=0, le=10.0)
    neutral_mode: str = Field("solid")

    @model_validator(mode="after")
    def validate_voltages(self) -> "ProjectContext":
        if self.Um_kV < self.Un_kV:
            raise ValueError(
                f"Điện áp làm việc lớn nhất Um ({self.Um_kV} kV) phải lớn hơn hoặc bằng Un ({self.Un_kV} kV)."
            )
        return self
