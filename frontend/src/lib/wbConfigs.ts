import type { WorkbookId } from "@/types/suite";

export interface SweepSliderSpec {
  param: string;
  label: string;
  unit: string;
  min: number;
  max: number;
  step: number;
  sweepMin: number;
  sweepMax: number;
}

export interface WorkbookMeta {
  id: WorkbookId;
  shortName: string;
  title: string;
  standards: string;
  excelRef: string;
  catalogSource?: "cables" | "acsr" | "arresters";
  defaultSweepParam: string;
  sliders: SweepSliderSpec[];
}

export const WORKBOOK_META: Record<WorkbookId, WorkbookMeta> = {
  WB01: {
    id: "WB01", shortName: "Thông số Cáp & ĐZ", title: "WB01 — Thông số Cáp ngầm & Đường dây",
    standards: "IEC 60287-1-1:2023, Carson–Pollaczek, EMTP",
    excelRef: "BangTinh_HeThongDien_500kV_220kV (Sheet 1)",
    catalogSource: "cables", defaultSweepParam: "L_km",
    sliders: [
      { param: "L_km", label: "Chiều dài tuyến L", unit: "km", min: 1, max: 30, step: 0.5, sweepMin: 1, sweepMax: 30 },
      { param: "Un_kV", label: "Điện áp Un", unit: "kV", min: 35, max: 500, step: 5, sweepMin: 35, sweepMax: 500 },
    ],
  },
  WB02: {
    id: "WB02", shortName: "Dòng tải & J-Tube", title: "WB02 — Dòng mang tải & Nhiệt Cáp ngầm / J-Tube",
    standards: "IEC 60287-1-1/2-1, IEC 60502-2 (f1), IEC 60853-2",
    excelRef: "DONG TAI_CAP.xls (12 Sheets)",
    catalogSource: "cables", defaultSweepParam: "rho_T_K_m_W",
    sliders: [
      { param: "rho_T_K_m_W", label: "Nhiệt trở suất đất ρ_T", unit: "K·m/W", min: 0.5, max: 2.5, step: 0.1, sweepMin: 0.5, sweepMax: 2.5 },
      { param: "T_amb_C", label: "Nhiệt độ đất T_amb", unit: "°C", min: 15, max: 45, step: 1, sweepMin: 15, sweepMax: 45 },
    ],
  },
  WB03: {
    id: "WB03", shortName: "Ngắn mạch PL5/6/9", title: "WB03 — Ngắn mạch Lõi cáp (PL5), Màn chắn (PL6), Dây nối đất & Kẹp cáp (PL9)",
    standards: "IEC 60949 (β=234.5), IEC 60724, DNV-RP-F401, IEC 61914:2021",
    excelRef: "IEC 60949 PL5/PL6/PL9 & CYMCAP Short-Circuit Standard Template",
    catalogSource: "cables", defaultSweepParam: "t_fault_s",
    sliders: [
      { param: "t_fault_s", label: "Thời gian cắt t", unit: "s", min: 0.2, max: 3.0, step: 0.1, sweepMin: 0.2, sweepMax: 3.0 },
      { param: "S_cond_mm2", label: "Tiết diện lõi S", unit: "mm²", min: 70, max: 1600, step: 25, sweepMin: 70, sweepMax: 1600 },
      { param: "i_peak_kA", label: "Dòng xung kích i_p", unit: "kA", min: 20, max: 140, step: 5, sweepMin: 20, sweepMax: 140 },
    ],
  },
  WB04: {
    id: "WB04", shortName: "Vỏ cáp & SVL", title: "WB04 — Điện áp Cảm ứng Vỏ cáp & SVL",
    standards: "IEEE Std 575-2014, IEC 60099-4, QCVN 26:2025",
    excelRef: "BangTinh_HeThongDien (S8B) & DONG TAI_CAP.xls",
    catalogSource: "arresters", defaultSweepParam: "L_sec_km",
    sliders: [
      { param: "L_sec_km", label: "Chiều dài phân đoạn L_sec", unit: "km", min: 0.1, max: 1.5, step: 0.05, sweepMin: 0.1, sweepMax: 1.5 },
      { param: "I_load_A", label: "Dòng tải I_load", unit: "A", min: 200, max: 2000, step: 50, sweepMin: 200, sweepMax: 2000 },
    ],
  },
  WB05: {
    id: "WB05", shortName: "Quá độ TBA & ĐZ", title: "WB05 — Quá độ Đóng cắt 500/220/35kV (TRV, CSV, CLR)",
    standards: "IEC 62271-100:2021, IEC 60071, IEC 60099-4, QĐ 789",
    excelRef: "BangTinh_QuaDo_CapNgam_220kV_500kV.xlsx",
    catalogSource: "arresters", defaultSweepParam: "Isc_3p_kA",
    sliders: [
      { param: "Isc_3p_kA", label: "Dòng ngắn mạch I_nm", unit: "kA", min: 10, max: 63, step: 2, sweepMin: 10, sweepMax: 63 },
      { param: "U_cor_kV", label: "Điện áp vầng quang U_cor", unit: "kV", min: 450, max: 575, step: 5, sweepMin: 450, sweepMax: 575 },
    ],
  },
  WB06: {
    id: "WB06", shortName: "Tổn thất & Trung tính", title: "WB06 — Tổn thất Điện áp, Công suất & Trung tính 35kV",
    standards: "TT 05/2025/TT-BCT, QCVN 26:2025/BCT (Ic > 10A)",
    excelRef: "Tính TT điện áp ĐZ 33kV & Kiem tra ton that.xlsx",
    defaultSweepParam: "power_scale",
    sliders: [
      { param: "power_scale", label: "Hệ số công suất phát", unit: "pu", min: 0.1, max: 1.5, step: 0.05, sweepMin: 0.1, sweepMax: 1.5 },
      { param: "T_op_cable_C", label: "Nhiệt độ cáp XLPE", unit: "°C", min: 30, max: 90, step: 5, sweepMin: 30, sweepMax: 90 },
    ],
  },
  WB07: {
    id: "WB07", shortName: "CSPK & SVG tại POC", title: "WB07 — Cân bằng CSPK & Tối ưu SVG tại POC",
    standards: "TT 05/2025/TT-BCT (±0.33 Pn, cosφ = 0.95)",
    excelRef: "CSPK & SVG Optimization Template (Cap100..Cap01 — TT 05/2025)",
    defaultSweepParam: "svg_installed_MVAr",
    sliders: [
      { param: "svg_installed_MVAr", label: "Dung lượng SVG (±)", unit: "MVAr", min: 5, max: 50, step: 1, sweepMin: 5, sweepMax: 50 },
    ],
  },
  WB08: {
    id: "WB08", shortName: "Tiếp địa WTG & TBA", title: "WB08 — Tiếp địa Tuabin Gió (Trên bờ / Gần bờ / Ngoài khơi) & TBA",
    standards: "IEEE Std 80-2013, IEC 61400-24:2019, DNV-RP-B401, QCVN 26:2025",
    excelRef: "WB08 v3.1 (5 Sheets: Wenner, Onshore, Nearshore, Offshore, TBA)",
    defaultSweepParam: "t_s_s",
    sliders: [
      { param: "t_s_s", label: "Thời gian cắt sự cố t_s", unit: "s", min: 0.2, max: 1.2, step: 0.05, sweepMin: 0.2, sweepMax: 1.2 },
      { param: "D_spacing_m", label: "Bước ô lưới D (Onshore)", unit: "m", min: 2.0, max: 8.0, step: 0.4, sweepMin: 2.0, sweepMax: 8.0 },
      { param: "nearshore_h_tide_max_m", label: "Triều cường h_max (Gần bờ)", unit: "m", min: 0.0, max: 10.0, step: 0.5, sweepMin: 0.0, sweepMax: 10.0 },
      { param: "offshore_h_water_m", label: "Độ sâu nước h_0 (Ngoài khơi)", unit: "m", min: 5.0, max: 50.0, step: 2.5, sweepMin: 5.0, sweepMax: 50.0 },
      { param: "offshore_f_bare", label: "Hệ số trần sơn f_bare", unit: "pu", min: 0.05, max: 1.0, step: 0.05, sweepMin: 0.05, sweepMax: 1.0 },
    ],
  },
  WB09: {
    id: "WB09", shortName: "ĐZ Trên không 5 HM", title: "WB09 — Đường dây Tải điện Trên không 22–500kV (5 Hạng mục)",
    standards: "QCVN 26:2025, IEEE 738, TCVN 2737:2023, IEC 60815",
    excelRef: "Tinh_Toan_Duong_Day_TongHop_BieuDo_IEEE_IEC_QCVN.xlsx",
    catalogSource: "acsr", defaultSweepParam: "span_L_m",
    sliders: [
      { param: "span_L_m", label: "Khoảng cột thiết kế L", unit: "m", min: 60, max: 350, step: 10, sweepMin: 60, sweepMax: 350 },
      { param: "wind_speed_m_s", label: "Tốc độ gió v (9A)", unit: "m/s", min: 0.5, max: 3.0, step: 0.25, sweepMin: 0.5, sweepMax: 3.0 },
    ],
  },
  WB10: {
    id: "WB10", shortName: "Tài chính DPPA 6 CH", title: "WB10 — Kinh tế – Tài chính NLTT & DPPA 6 Cấu hình",
    standards: "Luật ĐL 61/2024, TT 12/2025, NĐ 57/2025/NĐ-CP",
    excelRef: "MoHinh_PTKKT_DPPA_6_CauHinh_IRR_FIRR_EIRR.xlsx",
    defaultSweepParam: "dppa_price_USD_MWh",
    sliders: [
      { param: "dppa_price_USD_MWh", label: "Giá bán DPPA", unit: "USD/MWh", min: 55, max: 105, step: 2.5, sweepMin: 55, sweepMax: 105 },
      { param: "curtailment_pct", label: "Cắt giảm Curtailment", unit: "%", min: 0, max: 20, step: 1, sweepMin: 0, sweepMax: 20 },
    ],
  },
};
