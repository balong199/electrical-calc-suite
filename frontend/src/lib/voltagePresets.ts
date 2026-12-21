import type { WorkbookId } from "@/types/suite";

export type VoltageLevelKey = "22kV" | "35kV" | "66kV_SEA" | "110kV" | "220kV" | "500kV";

export interface VoltagePreset {
  key: VoltageLevelKey;
  label: string;
  shortLabel: string;
  tier: "MV" | "HV" | "EHV";
  Un_kV: number;
  Um_kV: number;
  neutral_mode: "isolated" | "petersen" | "ngr" | "solid";
  badgeColor: string;
  description: string;
  isSubmarine?: boolean;
  /** Default overrides applied to each workbook when switching voltage level */
  wbOverrides: Partial<Record<WorkbookId, Record<string, unknown>>>;
}

export const VOLTAGE_PRESETS: VoltagePreset[] = [
  {
    key: "22kV",
    label: "22 kV — Trung áp Phân phối / ĐMT",
    shortLabel: "22 kV",
    tier: "MV",
    Un_kV: 22,
    Um_kV: 24,
    neutral_mode: "solid",
    badgeColor: "#0ea5e9",
    description: "Lưới phân phối & thu gom 22 kV (Um = 24 kV, trung tính nối đất trực tiếp / lặp lại)",
    wbOverrides: {
      WB01: { Un_kV: 22, Um_kV: 24, I_load_A: 320, section_mm2: 240, conductor_material: "Al" },
      WB02: { Un_kV: 22, I_load_A: 320, section_mm2: 240, conductor_material: "Al" },
      WB03: { Un_kV: 22, Isc_3p_kA: 20, Isc_1p_kA: 12 },
      WB04: { Un_kV: 22, I_load_A: 320, Isc_1p_kA: 12, svl_Utov_5s_kV: 3.6, svl_Upl_kV: 10.0 },
      WB05: { Un_kV: 22, Um_kV: 24, Isc_3p_kA: 20, CB_Isc_rated_kA: 25, U_cor_kV: 24 },
      WB06: { Un_kV: 22, neutral_mode: "solid" },
      WB07: { U_collector_kV: 22, U_poc_kV: 110 },
      WB09: { Un_kV: 22, Um_kV: 24, acsr_id: "ACSR_120_19", insulator_id: "U70BS", H_attach_m: 11.5, span_L_m: 85, I_load_A: 260 },
    },
  },
  {
    key: "35kV",
    label: "35 kV — Thu gom Điện gió / Trung áp",
    shortLabel: "35 kV",
    tier: "MV",
    Un_kV: 35,
    Um_kV: 40.5,
    neutral_mode: "isolated",
    badgeColor: "#16a34a",
    description: "Mạng thu gom điện gió đất liền 35 kV (Um = 40.5 kV, kiểm tra Ic ≤ 10 A theo QCVN 26:2025)",
    wbOverrides: {
      WB01: { Un_kV: 35, Um_kV: 40.5, I_load_A: 410, section_mm2: 300, conductor_material: "Al" },
      WB02: { Un_kV: 35, I_load_A: 410, section_mm2: 300, conductor_material: "Al" },
      WB03: { Un_kV: 35, Isc_3p_kA: 25, Isc_1p_kA: 12 },
      WB04: { Un_kV: 35, I_load_A: 410, Isc_1p_kA: 12, svl_Utov_5s_kV: 4.5, svl_Upl_kV: 12.5 },
      WB05: { Un_kV: 35, Um_kV: 40.5, Isc_3p_kA: 25, CB_Isc_rated_kA: 31.5, U_cor_kV: 40.5 },
      WB06: { Un_kV: 35, neutral_mode: "isolated" },
      WB07: { U_collector_kV: 35, U_poc_kV: 110 },
      WB09: { Un_kV: 35, Um_kV: 40.5, acsr_id: "ACSR_120_19", opgw_id: "OPGW-57", insulator_id: "U70BS", H_attach_m: 14.0, span_L_m: 120, I_load_A: 320 },
    },
  },
  {
    key: "66kV_SEA",
    label: "66 kV Biển — Cáp ngầm biển Điện gió Ngoài khơi",
    shortLabel: "66 kV Biển",
    tier: "MV",
    Un_kV: 66,
    Um_kV: 72.5,
    neutral_mode: "ngr",
    badgeColor: "#0284c7",
    description: "Cáp ngầm biển 3 lõi XLPE 66 kV (Um = 72.5 kV, giáp thép, trung tính nối đất qua NGR)",
    isSubmarine: true,
    wbOverrides: {
      WB01: { Un_kV: 66, Um_kV: 72.5, I_load_A: 620, section_mm2: 630, conductor_material: "Cu" },
      WB02: { Un_kV: 66, I_load_A: 620, section_mm2: 630, conductor_material: "Cu", install_mode: "j_tube" },
      WB03: { Un_kV: 66, Isc_3p_kA: 31.5, Isc_1p_kA: 18, sheath_material: "Pb" },
      WB04: { Un_kV: 66, I_load_A: 620, Isc_1p_kA: 18, svl_Utov_5s_kV: 6.2, svl_Upl_kV: 16.0 },
      WB05: { Un_kV: 66, Um_kV: 72.5, Isc_3p_kA: 31.5, CB_Isc_rated_kA: 40, U_cor_kV: 72.5 },
      WB06: { Un_kV: 66, neutral_mode: "ngr" },
      WB07: { U_collector_kV: 66, U_poc_kV: 220 },
      WB09: { Un_kV: 66, Um_kV: 72.5, acsr_id: "ACSR_185_29", opgw_id: "OPGW-70", insulator_id: "U120B", H_attach_m: 16.0, span_L_m: 180, I_load_A: 450 },
    },
  },
  {
    key: "110kV",
    label: "110 kV — Cao áp Truyền tải & Đấu nối NMĐ",
    shortLabel: "110 kV",
    tier: "HV",
    Un_kV: 110,
    Um_kV: 123,
    neutral_mode: "solid",
    badgeColor: "#d97706",
    description: "Lưới truyền tải & đường dây đấu nối 110 kV (Um = 123 kV, trung tính nối đất trực tiếp)",
    wbOverrides: {
      WB01: { Un_kV: 110, Um_kV: 123, I_load_A: 720, section_mm2: 800, conductor_material: "Cu" },
      WB02: { Un_kV: 110, I_load_A: 720, section_mm2: 800, conductor_material: "Cu" },
      WB03: { Un_kV: 110, Isc_3p_kA: 31.5, Isc_1p_kA: 25 },
      WB04: { Un_kV: 110, I_load_A: 720, Isc_1p_kA: 25, svl_Utov_5s_kV: 6.2, svl_Upl_kV: 16.0 },
      WB05: { Un_kV: 110, Um_kV: 123, Isc_3p_kA: 31.5, CB_Isc_rated_kA: 40, U_cor_kV: 123 },
      WB06: { Un_kV: 110, neutral_mode: "solid" },
      WB07: { U_collector_kV: 35, U_poc_kV: 110 },
      WB09: { Un_kV: 110, Um_kV: 123, acsr_id: "ACSR_240_32", opgw_id: "OPGW-70", insulator_id: "U120B", H_attach_m: 18.0, span_L_m: 250, I_load_A: 550 },
    },
  },
  {
    key: "220kV",
    label: "220 kV — Cao áp Liên kết Khu vực",
    shortLabel: "220 kV",
    tier: "HV",
    Un_kV: 220,
    Um_kV: 245,
    neutral_mode: "solid",
    badgeColor: "#ea580c",
    description: "Cáp ngầm & đường dây 220 kV (Um = 245 kV, tiêu chuẩn IEC 60071 / QĐ 789/QĐ-EVN)",
    wbOverrides: {
      WB01: { Un_kV: 220, Um_kV: 245, I_load_A: 1050, section_mm2: 1200, conductor_material: "Cu" },
      WB02: { Un_kV: 220, I_load_A: 1050, section_mm2: 1200, conductor_material: "Cu" },
      WB03: { Un_kV: 220, Isc_3p_kA: 40, Isc_1p_kA: 35 },
      WB04: { Un_kV: 220, I_load_A: 1050, Isc_1p_kA: 35, svl_Utov_5s_kV: 6.2, svl_Upl_kV: 16.0 },
      WB05: { Un_kV: 220, Um_kV: 245, Isc_3p_kA: 40, CB_Isc_rated_kA: 50, U_cor_kV: 245 },
      WB06: { Un_kV: 220, neutral_mode: "solid" },
      WB07: { U_collector_kV: 35, U_poc_kV: 220 },
      WB09: { Un_kV: 220, Um_kV: 245, acsr_id: "ACSR_300_39", opgw_id: "OPGW-90", insulator_id: "U160BS", H_attach_m: 24.0, span_L_m: 320, I_load_A: 720 },
    },
  },
  {
    key: "500kV",
    label: "500 kV — Siêu cao áp Trục Bắc – Nam",
    shortLabel: "500 kV",
    tier: "EHV",
    Un_kV: 500,
    Um_kV: 550,
    neutral_mode: "solid",
    badgeColor: "#dc2626",
    description: "Siêu cao áp 500 kV (Um = 550 kV, TRV/RRRV, vầng quang, SVL vỏ cáp, ĐZ phân pha)",
    wbOverrides: {
      WB01: { Un_kV: 500, Um_kV: 550, I_load_A: 1450, section_mm2: 2000, conductor_material: "Cu" },
      WB02: { Un_kV: 500, I_load_A: 1450, section_mm2: 2000, conductor_material: "Cu" },
      WB03: { Un_kV: 500, Isc_3p_kA: 50, Isc_1p_kA: 45 },
      WB04: { Un_kV: 500, I_load_A: 1450, Isc_1p_kA: 45, svl_Utov_5s_kV: 10.35, svl_Upl_kV: 26.0 },
      WB05: { Un_kV: 500, Um_kV: 550, Isc_3p_kA: 50, CB_Isc_rated_kA: 63, U_cor_kV: 525 },
      WB06: { Un_kV: 500, neutral_mode: "solid" },
      WB07: { U_collector_kV: 35, U_poc_kV: 500 },
      WB09: { Un_kV: 500, Um_kV: 550, acsr_id: "ACSR_400_51", opgw_id: "OPGW-120", insulator_id: "U210B", H_attach_m: 32.0, span_L_m: 400, I_load_A: 900 },
    },
  },
];

export interface WorkbookVoltageGroup {
  groupId: string;
  title: string;
  voltageBadge: string;
  accentColor: string;
  workbooks: WorkbookId[];
}

export const WORKBOOK_VOLTAGE_GROUPS: WorkbookVoltageGroup[] = [
  {
    groupId: "mv_collector",
    title: "Trung áp & Mạng Thu gom",
    voltageBadge: "22 · 35 · 66 kV Biển",
    accentColor: "#16a34a",
    workbooks: ["WB06", "WB07", "WB08"],
  },
  {
    groupId: "hv_ehv_cable_ohl",
    title: "Cáp ngầm & Truyền tải Cao/Siêu cao áp",
    voltageBadge: "110 · 220 · 500 kV",
    accentColor: "#dc2626",
    workbooks: ["WB01", "WB02", "WB03", "WB04", "WB05", "WB09"],
  },
  {
    groupId: "finance",
    title: "Kinh tế – Tài chính NLTT & DPPA",
    voltageBadge: "Toàn dự án",
    accentColor: "#7c3aed",
    workbooks: ["WB10"],
  },
];

export function getVoltagePreset(key: VoltageLevelKey | string): VoltagePreset {
  return VOLTAGE_PRESETS.find((p) => p.key === key) || VOLTAGE_PRESETS[1]; // default 35kV
}
