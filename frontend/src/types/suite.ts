export type ModuleId = "M01" | "M02" | "M03" | "M04" | "M05" | "M06" | "M07" | "M08" | "M09" | "M10";
export type WorkbookId = "WB01" | "WB02" | "WB03" | "WB04" | "WB05" | "WB06" | "WB07" | "WB08" | "WB09" | "WB10";

export const ALL_WORKBOOK_IDS: WorkbookId[] = [
  "WB01", "WB02", "WB03", "WB04", "WB05",
  "WB06", "WB07", "WB08", "WB09", "WB10",
];

export const WB_TO_MOD: Record<WorkbookId, ModuleId> = {
  WB01: "M01", WB02: "M02", WB03: "M03", WB04: "M04", WB05: "M05",
  WB06: "M06", WB07: "M07", WB08: "M08", WB09: "M09", WB10: "M10",
};

export interface CheckItem {
  code: string;
  name: string;
  value?: number | null;
  limit?: number | null;
  unit: string;
  utilization_pct?: number | null;
  status: "PASS" | "WARN" | "FAIL";
  standard: string;
  message: string;
}

export interface FormulaStep {
  step: string;
  latex: string;
  substituted: string;
  result: string;
  standard: string;
}

export interface RemediationTier {
  level: 1 | 2 | 3;
  title: string;
  description: string;
  action_params: Record<string, unknown>;
}

export interface ExcelCellModel {
  ref: string;
  value: unknown;
  unit: string;
  cell_type: "label" | "input" | "formula" | "status" | "group_header";
  field_key?: string | null;
  input_kind?: "number" | "select" | "boolean" | "text" | null;
  options?: Array<{ value: string | number; label: string }> | null;
  formula_latex?: string | null;
  substituted_latex?: string | null;
  standard?: string | null;
  status?: "PASS" | "WARN" | "FAIL" | null;
  col_span: number;
}

export interface ExcelRowModel {
  row_id: string;
  row_num: number;
  is_group: boolean;
  is_total: boolean;
  cells: ExcelCellModel[];
}

export interface ExcelSheetModel {
  sheet_id: string;
  name: string;
  sheet_kind: "grid" | "appendix_a4" | "catalog";
  color: string;
  subtitle: string;
  columns: string[];
  rows: ExcelRowModel[];
  appendix_title?: string | null;
  diagram_type?: string | null;
  diagram_params: Record<string, unknown>;
  conclusion_vi?: string | null;
}

export interface ModuleCalcResponse {
  module_id: string;
  wb_id: string;
  module_name: string;
  overall_status: "PASS" | "WARN" | "FAIL";
  outputs: Record<string, unknown>;
  checks: CheckItem[];
  formula_trace: FormulaStep[];
  remediations: RemediationTier[];
  warnings: string[];
  downstream_exports: Record<string, unknown>;
  conclusion_vi: string;
  sheets: ExcelSheetModel[];
}

export interface SweepRequest {
  base_inputs: Record<string, unknown>;
  param_x: string;
  x_min: number;
  x_max: number;
  steps?: number;
}

export interface SweepResponse {
  module_id: string;
  chart_title: string;
  x_label: string;
  y_label: string;
  x_values: number[];
  series: Array<{
    name: string;
    unit: string;
    data: Array<number | null>;
    color?: string | null;
    series_type: "line" | "bar";
  }>;
  thresholds: Array<{ name: string; value: number; unit: string; color: string }>;
  extra_charts: Array<Record<string, unknown>>;
}

export type RouteType = "onshore_cable" | "submarine_cable" | "overhead_line";

export interface ProjectContextData {
  project_name: string;
  project_code: string;
  engineer: string;
  route_type?: RouteType;
  Un_kV: number;
  Um_kV: number;
  f_Hz: number;
  Isc_3p_kA: number;
  Isc_1p_kA: number;
  Ik2E_kA: number;
  X_R_ratio: number;
  T_amb_C: number;
  rho_soil_ohm_m: number;
  rho_T_K_m_W: number;
  t_fault_s: number;
  neutral_mode: string;
}

export const DEFAULT_PROJECT_CONTEXT: ProjectContextData = {
  project_name: "Dự án Mẫu 500 kV — TBA & Cáp ngầm Siêu cao áp",
  project_code: "PRJ-500KV-01",
  engineer: "KS. Nguyễn Minh Đức",
  route_type: "onshore_cable",
  Un_kV: 500, Um_kV: 550, f_Hz: 50,
  Isc_3p_kA: 40, Isc_1p_kA: 35, Ik2E_kA: 8.47,
  X_R_ratio: 14.1, T_amb_C: 25, rho_soil_ohm_m: 100,
  rho_T_K_m_W: 1.0, t_fault_s: 0.5, neutral_mode: "solid",
};

export interface MasterCableSpec {
  cable_name: string;
  manufacturer: string;
  Un_kV: number;
  f_Hz: number;
  cores: number;
  is_submarine: boolean;
  L_km: number;
  n_circuits: number;
  // Conductor
  conductor_material: "Cu" | "Al";
  section_mm2: number;
  r_c_mm: number;
  R20_ohm_km: number;
  T_op_C: number;
  // Insulation & Dielectric
  r_i_mm: number;
  eps_r: number;
  tan_d: number;
  C_uF_km: number;
  X_ohm_km: number;
  rho_ins_K_m_W: number;
  // Screen / Sheath / Armour
  sheath_type: "tube_6_1" | "wire_5_3";
  sheath_material: "Pb" | "Cu" | "Al" | "Steel";
  S_sheath_mm2: number;
  r_screen_mm: number;
  delta_sheath_mm: number;
  S_1wire_mm2: number;
  d_outer_mm: number;
  armour_material: "Steel" | "StainlessSteel" | "Al" | "Cu";
  S_armour_mm2: number;
  jacket_BIL_kV: number;
  // Installation, Thermal & Fault
  formation: "trefoil" | "flat";
  bonding_scheme: "cross_bonded" | "single_point" | "both_ends";
  S_phase_mm: number;
  L_sec_km: number;
  burial_depth_m: number;
  T_amb_C: number;
  rho_T_K_m_W: number;
  rho_soil_ohm_m: number;
  n_groups: number;
  lambda_1: number;
  lambda_2: number;
  j_tube_air_gap_mm: number;
  I_load_A: number;
  Isc_3p_kA: number;
  Isc_1p_kA: number;
  i_peak_kA: number;
  t_fault_s: number;
  cleat_spacing_m: number;
  cleat_rating_kN: number;
}

export const DEFAULT_MASTER_CABLE: MasterCableSpec = {
  cable_name: "ZTT 500kV 1x1600mm² Cu XLPE (Tùy chỉnh)",
  manufacturer: "ZTT",
  Un_kV: 500, f_Hz: 50, cores: 1, is_submarine: false, L_km: 10.07, n_circuits: 2,
  conductor_material: "Cu", section_mm2: 1600, r_c_mm: 25.0, R20_ohm_km: 0.0113, T_op_C: 90,
  r_i_mm: 52.125, eps_r: 2.5, tan_d: 0.0005, C_uF_km: 0.1893, X_ohm_km: 0.142, rho_ins_K_m_W: 3.5,
  sheath_type: "tube_6_1", sheath_material: "Al", S_sheath_mm2: 320, r_screen_mm: 54.48,
  delta_sheath_mm: 2.6, S_1wire_mm2: 1.0, d_outer_mm: 146.0, armour_material: "Steel", S_armour_mm2: 0, jacket_BIL_kV: 37.5,
  formation: "flat", bonding_scheme: "cross_bonded", S_phase_mm: 400, L_sec_km: 0.45,
  burial_depth_m: 1.5, T_amb_C: 25, rho_T_K_m_W: 1.0, rho_soil_ohm_m: 100, n_groups: 1,
  lambda_1: 0.05, lambda_2: 0.0, j_tube_air_gap_mm: 0, I_load_A: 1200,
  Isc_3p_kA: 40, Isc_1p_kA: 18, i_peak_kA: 80, t_fault_s: 1.0, cleat_spacing_m: 0.6, cleat_rating_kN: 15,
};

export interface CustomSheetRow {
  id: string;
  symbol: string;
  label: string;
  value: string;
  unit: string;
  note: string;
  status: "PASS" | "WARN" | "FAIL";
}

export interface ProjectStateData {
  schema_version: string;
  context: ProjectContextData;
  master_cable?: MasterCableSpec;
  module_inputs: Partial<Record<WorkbookId, Record<string, unknown>>>;
  module_results: Partial<Record<WorkbookId, ModuleCalcResponse>>;
  stale_modules: Partial<Record<WorkbookId, boolean>>;
  overrides: Partial<Record<WorkbookId, Record<string, boolean>>>;
  custom_rows?: Partial<Record<WorkbookId, CustomSheetRow[]>>;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  role: string;
  department: string;
  avatar_color: string;
}

export interface HomeProjectSummary {
  id: string;
  code: string;
  name: string;
  description: string;
  voltage_level: string;
  category: string;
  visibility: "team" | "private";
  owner_id: string;
  owner_name: string;
  pass_count: number;
  warn_count: number;
  fail_count: number;
  updated_at: string;
  created_at: string;
}

export interface HomeProjectDetail extends HomeProjectSummary {
  state: ProjectStateData;
}

export interface ActivityLogItem {
  id: string;
  user_name: string;
  action: string;
  target_name: string;
  created_at: string;
}

export interface LibraryIndexData {
  scanned_at: string;
  counts: {
    excel_templates: number;
    excel_total_sheets: number;
    catalog_pdfs: number;
    extracted_catalog_entries: number;
    standards: number;
    drawings: number;
  };
  excel_templates: Array<{
    filename: string;
    size_kb: number;
    mapped_workbooks: string[];
    sheets: Array<{ name: string; max_row: number; max_col: number }>;
  }>;
  catalog_files: Array<{
    filename: string;
    manufacturer: string;
    is_submarine: boolean;
    voltages: string[];
    pages: number;
    size_mb: number;
  }>;
  standards: Array<{ filename: string; code: string; pages: number; size_mb: number }>;
  drawings: Array<{ filename: string; url: string; ext: string }>;
}

export interface CatalogData {
  schema_version?: string;
  cables: Array<Record<string, unknown>>;
  derating_factors?: Record<string, unknown>;
  acsr: Array<Record<string, unknown>>;
  opgw: Array<Record<string, unknown>>;
  insulators: Array<Record<string, unknown>>;
  arresters: Array<Record<string, unknown>>;
  transformers: Array<Record<string, unknown>>;
}
