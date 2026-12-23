"use client";

import React, { useEffect, useState } from "react";

export type ProjectEnv = "ONSHORE" | "NEARSHORE" | "OFFSHORE";

export interface WtgEarthingRow {
  wtg_id: string;
  site_type: ProjectEnv;
  foundation_type?: string;
  I_sc_ka: number;
  s_selected_mm2: number;
  rho_1?: number;
  rho_2?: number;
  H_m?: number;
  rho_seawater?: number;
  rho_seabed?: number;
  water_depth_m?: number;
  pile_diameter_m?: number;
  pile_embed_m?: number;
  n_piles?: number;
  R_limit_ohm: number;
}

export interface PdfReportBuilderModalProps {
  isOpen: boolean;
  onClose: () => void;
  apiBaseUrl?: string;
  /** Optional live workbook state injected from WB01..WB10 so user does not re-enter numbers */
  workbookState?: Record<string, any>;
}

const MODULE_CATALOG = [
  { id: "PL01_CABLE_SELECTION", code: "PL-01", label: "Lựa chọn Cáp ngầm (Bờ / Gần bờ / Biển & J-Tube)", wb: "WB01/WB02", orient: "A4 Đứng" },
  { id: "PL02_CABLE_SHORT_CIRCUIT", code: "PL-02", label: "Dòng ngắn mạch Lõi cáp & Màn chắn (IEC 60949)", wb: "WB03", orient: "A4 Đứng" },
  { id: "PL03_VOLTAGE_DROP_LOSS", code: "PL-03", label: "Bảng tính Tổn thất Điện áp & Mang tải Lưới gom", wb: "WB06", orient: "A4 Ngang" },
  { id: "PL04_WTG_EARTHING", code: "PL-04", label: "Tính toán Nối đất Tuabin Gió (Multi-WTG On/Near/Offshore)", wb: "WB08", orient: "A4 Đứng" },
  { id: "PL05_OHL_AMPACITY", code: "PL-05", label: "Khả năng tải Dây dẫn trần theo Phát nóng (QCVN 26:2025/BCT)", wb: "WB09", orient: "A4 Đứng" },
  { id: "PL06_GSW_SHORT_CIRCUIT", code: "PL-06", label: "Khả năng chịu Ngắn mạch Dây chống sét (OPGW / TK)", wb: "WB09", orient: "A4 Đứng" },
  { id: "PL07_SAG_TENSION", code: "PL-07", label: "Bảng tính Ứng suất & Độ võng Dây dẫn / DCS (10 Chế độ)", wb: "WB09", orient: "A4 Ngang" },
  { id: "PL08_INSULATOR_HARDWARE", code: "PL-08", label: "Tính chọn Cách điện & Phụ kiện Đường dây (BTLT / Thép)", wb: "WB09", orient: "A4 Ngang" },
  { id: "PL09_OHL_TOWER_EARTHING", code: "PL-09", label: "Tính toán Nối đất Cột Đường dây trên không", wb: "WB08/WB09", orient: "A4 Đứng" },
];

const DEFAULT_WTG_ROWS: WtgEarthingRow[] = [
  { wtg_id: "WTG 1.1", site_type: "ONSHORE", I_sc_ka: 8.47, s_selected_mm2: 70, rho_1: 216, rho_2: 673, H_m: 3.2, R_limit_ohm: 4.0 },
  { wtg_id: "WTG-NS-01", site_type: "NEARSHORE", foundation_type: "Monopile", I_sc_ka: 12.5, s_selected_mm2: 95, rho_seawater: 0.25, rho_seabed: 2.5, water_depth_m: 8, pile_diameter_m: 6.5, pile_embed_m: 25, n_piles: 1, R_limit_ohm: 1.0 },
];

export const PdfReportBuilderModal: React.FC<PdfReportBuilderModalProps> = ({
  isOpen,
  onClose,
  apiBaseUrl = "",
  workbookState = {},
}) => {
  const [projectName, setProjectName] = useState(workbookState?.meta?.project_name || "NHÀ MÁY ĐIỆN GIÓ MẪU");
  const [ownerName, setOwnerName] = useState(workbookState?.meta?.owner_name || "CHỦ ĐẦU TƯ DỰ ÁN");
  const [stage, setStage] = useState(workbookState?.meta?.stage || "BCNCKT");
  const [env, setEnv] = useState<ProjectEnv>(workbookState?.meta?.environment || "ONSHORE");
  const [voltageKv, setVoltageKv] = useState<number>(workbookState?.meta?.voltage_kv || 35);
  const [docCode, setDocCode] = useState(workbookState?.meta?.doc_code || "PLTT-DIEN-01");
  const [selectedModules, setSelectedModules] = useState<string[]>(MODULE_CATALOG.map((m) => m.id));
  const [wtgList, setWtgList] = useState<WtgEarthingRow[]>(
    Array.isArray(workbookState?.wtg_earthing_units) && workbookState.wtg_earthing_units.length > 0
      ? workbookState.wtg_earthing_units
      : DEFAULT_WTG_ROWS
  );
  const [previewHtml, setPreviewHtml] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [statusNotice, setStatusNotice] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Sync latest workbook meta & live WTG units whenever modal is opened
  useEffect(() => {
    if (!isOpen) return;
    if (workbookState?.meta?.project_name) setProjectName(String(workbookState.meta.project_name));
    if (workbookState?.meta?.owner_name) setOwnerName(String(workbookState.meta.owner_name));
    if (workbookState?.meta?.doc_code) setDocCode(String(workbookState.meta.doc_code));
    if (workbookState?.meta?.environment) setEnv(workbookState.meta.environment as ProjectEnv);
    if (workbookState?.meta?.voltage_kv) setVoltageKv(Number(workbookState.meta.voltage_kv));
    if (Array.isArray(workbookState?.wtg_earthing_units) && workbookState.wtg_earthing_units.length > 0) {
      setWtgList(workbookState.wtg_earthing_units);
    }
    setErrorMsg(null);
    setStatusNotice(null);
  }, [isOpen, workbookState]);

  if (!isOpen) return null;

  const toggleModule = (id: string) => {
    setSelectedModules((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleEnvChange = (nextEnv: ProjectEnv) => {
    setEnv(nextEnv);
    if (nextEnv === "OFFSHORE") {
      if (!wtgList.some((w) => w.site_type === "OFFSHORE")) {
        setWtgList((prev) => [
          ...prev,
          {
            wtg_id: "WTG-OS-01",
            site_type: "OFFSHORE",
            foundation_type: "Jacket 4-leg",
            I_sc_ka: 16.0,
            s_selected_mm2: 120,
            rho_seawater: 0.25,
            rho_seabed: 1.8,
            water_depth_m: 28,
            pile_diameter_m: 2.4,
            pile_embed_m: 35,
            n_piles: 4,
            R_limit_ohm: 1.0,
          },
        ]);
      }
    } else if (nextEnv === "NEARSHORE") {
      if (!wtgList.some((w) => w.site_type === "NEARSHORE")) {
        setWtgList((prev) => [
          ...prev,
          {
            wtg_id: "WTG-NS-01",
            site_type: "NEARSHORE",
            foundation_type: "Monopile",
            I_sc_ka: 12.5,
            s_selected_mm2: 95,
            rho_seawater: 0.25,
            rho_seabed: 2.5,
            water_depth_m: 8,
            pile_diameter_m: 6.5,
            pile_embed_m: 25,
            n_piles: 1,
            R_limit_ohm: 1.0,
          },
        ]);
      }
    }
  };

  const applyPreset = (preset: "ALL_ONSHORE" | "OFFSHORE" | "CABLE_ONLY" | "EARTHING_ONLY") => {
    if (preset === "ALL_ONSHORE") {
      handleEnvChange("ONSHORE");
      setSelectedModules(MODULE_CATALOG.map((m) => m.id));
    } else if (preset === "OFFSHORE") {
      handleEnvChange("OFFSHORE");
      setSelectedModules(["PL01_CABLE_SELECTION", "PL02_CABLE_SHORT_CIRCUIT", "PL03_VOLTAGE_DROP_LOSS", "PL04_WTG_EARTHING"]);
    } else if (preset === "CABLE_ONLY") {
      setSelectedModules(["PL01_CABLE_SELECTION", "PL02_CABLE_SHORT_CIRCUIT", "PL03_VOLTAGE_DROP_LOSS"]);
    } else {
      setSelectedModules(["PL04_WTG_EARTHING", "PL09_OHL_TOWER_EARTHING"]);
    }
  };

  const addWtgRow = (siteType: ProjectEnv) => {
    const idx = wtgList.length + 1;
    if (siteType === "ONSHORE") {
      setWtgList([...wtgList, { wtg_id: `WTG 1.${idx}`, site_type: "ONSHORE", I_sc_ka: 8.47, s_selected_mm2: 70, rho_1: 180, rho_2: 600, H_m: 3.5, R_limit_ohm: 4.0 }]);
    } else {
      setWtgList([...wtgList, { wtg_id: `WTG-${siteType === "OFFSHORE" ? "OS" : "NS"}-0${idx}`, site_type: siteType, foundation_type: siteType === "OFFSHORE" ? "Jacket 4-leg" : "Monopile", I_sc_ka: 14.0, s_selected_mm2: 95, rho_seawater: 0.25, rho_seabed: 2.0, water_depth_m: siteType === "OFFSHORE" ? 28 : 8, pile_diameter_m: siteType === "OFFSHORE" ? 2.4 : 6.5, pile_embed_m: 30, n_piles: siteType === "OFFSHORE" ? 4 : 1, R_limit_ohm: 1.0 }]);
    }
  };

  const buildPayload = () => {
    const baseState = { ...workbookState };
    // If user switched environment inside modal away from current workbook environment,
    // allow backend autofill_request() to generate matching Onshore/Nearshore/Offshore cable cases (incl. J-Tube)
    if (workbookState?.meta?.environment && workbookState.meta.environment !== env) {
      delete baseState.cable_cases;
    }
    return {
      ...baseState,
      meta: {
        project_name: projectName,
        owner_name: ownerName,
        stage,
        environment: env,
        voltage_kv: voltageKv,
        doc_code: docCode,
        include_cover: true,
        include_toc: true,
      },
      selected_modules: selectedModules,
      wtg_earthing_units: wtgList,
    };
  };

  const handlePreview = async () => {
    setLoading(true);
    setErrorMsg(null);
    setStatusNotice(null);
    try {
      const res = await fetch(`${apiBaseUrl}/api/reports/pdf/preview`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(buildPayload()),
      });
      if (!res.ok) throw new Error(`Lỗi tạo bản xem trước (HTTP ${res.status})`);
      const htmlText = await res.text();
      setPreviewHtml(htmlText);
      setStatusNotice(`Đã tạo bản xem trước ${env} (${selectedModules.length} phụ lục) thành công.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Không thể tạo bản xem trước PDF.");
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadPdf = async () => {
    setLoading(true);
    setErrorMsg(null);
    setStatusNotice(null);
    try {
      const res = await fetch(`${apiBaseUrl}/api/reports/pdf/download`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(buildPayload()),
      });
      if (!res.ok) throw new Error(`Lỗi xuất PDF (HTTP ${res.status})`);
      const contentType = res.headers.get("content-type") || "";
      if (contentType.includes("application/pdf")) {
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `PLTT_${docCode}_${stage}.pdf`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
        setStatusNotice(`Đã tải tệp PDF chuẩn BCNCKT (${env} · ${selectedModules.length} phụ lục).`);
      } else {
        // Browser print-to-PDF fallback (preserves exact @page portrait + landscape)
        const htmlText = await res.text();
        setPreviewHtml(htmlText);
        const w = window.open("", "_blank");
        if (w) {
          w.document.open();
          w.document.write(htmlText);
          w.document.close();
          setTimeout(() => w.print(), 400);
          setStatusNotice("Đã mở bản in chuẩn A4 Đứng/Ngang (chọn Save as PDF để lưu tệp PDF).");
        } else {
          setStatusNotice("Đã nạp bản Print-Ready A4 vào khung Xem trước (trình duyệt chặn popup — hãy dùng Ctrl+P để lưu PDF).");
        }
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Không thể xuất tệp PDF.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
      <div className="flex max-h-[92vh] w-full max-w-6xl flex-col overflow-hidden rounded-xl border border-slate-700 bg-slate-900 text-slate-100 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-700 bg-slate-800 px-5 py-3">
          <div>
            <h2 className="text-base font-bold text-amber-400">Xuất Báo cáo Phụ lục Tính toán Điện (PDF Chuẩn BCNCKT / TKCS)</h2>
            <p className="text-xs text-slate-400">Tự chọn từng phụ lục, hỗ trợ Onshore / Nearshore / Offshore, tự động đồng bộ WB01–WB10 &amp; điền thông số thiếu</p>
          </div>
          <button type="button" onClick={onClose} className="rounded-md bg-slate-700 px-3 py-1 text-xs font-semibold hover:bg-slate-600">Đóng</button>
        </div>

        {(errorMsg || statusNotice) && (
          <div className={`px-5 py-1.5 text-xs font-medium border-b ${errorMsg ? "bg-rose-950/80 border-rose-700 text-rose-200" : "bg-emerald-950/80 border-emerald-700 text-emerald-200"}`}>
            {errorMsg ? `⚠ ${errorMsg}` : `✓ ${statusNotice}`}
          </div>
        )}

        <div className="grid flex-1 grid-cols-1 gap-4 overflow-y-auto p-5 lg:grid-cols-12">
          {/* Left Configuration Column */}
          <div className="space-y-4 lg:col-span-6">
            <div className="grid grid-cols-2 gap-2.5 rounded-lg border border-slate-700 bg-slate-800/60 p-3 text-xs">
              <label className="col-span-2">
                <span className="text-slate-400">Tên dự án</span>
                <input value={projectName} onChange={(e) => setProjectName(e.target.value)} className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-2.5 py-1.5 text-slate-100" />
              </label>
              <label>
                <span className="text-slate-400">Chủ đầu tư</span>
                <input value={ownerName} onChange={(e) => setOwnerName(e.target.value)} className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-2.5 py-1.5 text-slate-100" />
              </label>
              <label>
                <span className="text-slate-400">Mã hiệu hồ sơ</span>
                <input value={docCode} onChange={(e) => setDocCode(e.target.value)} className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-2.5 py-1.5 text-slate-100" />
              </label>
              <label>
                <span className="text-slate-400">Môi trường dự án</span>
                <select value={env} onChange={(e) => handleEnvChange(e.target.value as ProjectEnv)} className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-2 py-1.5 text-slate-100">
                  <option value="ONSHORE">Trên bờ (Onshore)</option>
                  <option value="NEARSHORE">Gần bờ (Nearshore)</option>
                  <option value="OFFSHORE">Ngoài khơi (Offshore)</option>
                </select>
              </label>
              <div className="grid grid-cols-2 gap-2">
                <label>
                  <span className="text-slate-400">Giai đoạn</span>
                  <select value={stage} onChange={(e) => setStage(e.target.value)} className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-2 py-1.5 text-slate-100">
                    <option value="TKCS">TKCS</option>
                    <option value="BCNCKT">BCNCKT</option>
                    <option value="TKKT">TKKT</option>
                    <option value="BVTC">BVTC</option>
                  </select>
                </label>
                <label>
                  <span className="text-slate-400">Điện áp (kV)</span>
                  <select value={voltageKv} onChange={(e) => setVoltageKv(Number(e.target.value))} className="mt-1 w-full rounded border border-slate-600 bg-slate-900 px-2 py-1.5 text-slate-100">
                    {[22, 35, 66, 110, 220, 500].map((v) => <option key={v} value={v}>{v} kV</option>)}
                  </select>
                </label>
              </div>
            </div>

            {/* Module Selector */}
            <div className="rounded-lg border border-slate-700 bg-slate-800/60 p-3">
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-bold uppercase text-sky-400">Chọn Phụ lục xuất vào PDF ({selectedModules.length}/9)</span>
                <div className="flex flex-wrap gap-1">
                  <button type="button" onClick={() => applyPreset("ALL_ONSHORE")} className="rounded bg-slate-700 px-2 py-0.5 text-[11px] hover:bg-slate-600">Full Trên bờ</button>
                  <button type="button" onClick={() => applyPreset("OFFSHORE")} className="rounded bg-slate-700 px-2 py-0.5 text-[11px] hover:bg-slate-600">Near/Offshore</button>
                  <button type="button" onClick={() => applyPreset("CABLE_ONLY")} className="rounded bg-slate-700 px-2 py-0.5 text-[11px] hover:bg-slate-600">Chỉ Cáp &amp; Tổn thất</button>
                  <button type="button" onClick={() => applyPreset("EARTHING_ONLY")} className="rounded bg-slate-700 px-2 py-0.5 text-[11px] hover:bg-slate-600">Chỉ Tiếp địa</button>
                </div>
              </div>
              <div className="space-y-1.5">
                {MODULE_CATALOG.map((m) => (
                  <label key={m.id} className="flex cursor-pointer items-center justify-between rounded border border-slate-700/80 bg-slate-900/70 px-2.5 py-1.5 text-xs hover:border-sky-500">
                    <div className="flex items-center gap-2">
                      <input type="checkbox" checked={selectedModules.includes(m.id)} onChange={() => toggleModule(m.id)} className="h-3.5 w-3.5 accent-amber-400" />
                      <span className="font-bold text-amber-300">{m.code}</span>
                      <span>{m.label}</span>
                    </div>
                    <span className="text-[10px] text-slate-400">{m.wb} · {m.orient}</span>
                  </label>
                ))}
              </div>
            </div>

            {/* Dynamic WTG Earthing Matrix */}
            {selectedModules.includes("PL04_WTG_EARTHING") && (
              <div className="rounded-lg border border-slate-700 bg-slate-800/60 p-3 text-xs">
                <div className="mb-2 flex items-center justify-between">
                  <span className="font-bold uppercase text-emerald-400">Danh sách Tuabin Tiếp địa ({wtgList.length} vị trí)</span>
                  <div className="flex gap-1">
                    <button type="button" onClick={() => addWtgRow("ONSHORE")} className="rounded bg-emerald-700 px-2 py-0.5 text-[11px] hover:bg-emerald-600">+ Onshore</button>
                    <button type="button" onClick={() => addWtgRow("NEARSHORE")} className="rounded bg-sky-700 px-2 py-0.5 text-[11px] hover:bg-sky-600">+ Nearshore</button>
                    <button type="button" onClick={() => addWtgRow("OFFSHORE")} className="rounded bg-indigo-700 px-2 py-0.5 text-[11px] hover:bg-indigo-600">+ Offshore</button>
                  </div>
                </div>
                <div className="max-h-36 space-y-1 overflow-y-auto">
                  {wtgList.map((w, i) => (
                    <div key={i} className="flex items-center justify-between rounded bg-slate-900 px-2 py-1">
                      <span className="font-semibold text-slate-200">{w.wtg_id}</span>
                      <span className="text-slate-400">{w.site_type} · Isc={w.I_sc_ka}kA · Cu {w.s_selected_mm2}mm² · R&lt;{w.R_limit_ohm}Ω</span>
                      <button type="button" onClick={() => setWtgList(wtgList.filter((_, idx) => idx !== i))} className="text-rose-400 hover:underline">Xóa</button>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Right Live Preview Column */}
          <div className="flex flex-col rounded-lg border border-slate-700 bg-slate-950 lg:col-span-6">
            <div className="flex items-center justify-between border-b border-slate-800 px-3 py-2 text-xs">
              <span className="font-semibold text-slate-300">Xem trước định dạng PDF (Live Print Preview)</span>
              <div className="flex gap-2">
                <button type="button" disabled={loading || selectedModules.length === 0} onClick={handlePreview} className="rounded bg-sky-600 px-3 py-1 font-semibold text-white hover:bg-sky-500 disabled:opacity-50">
                  {loading ? "Đang tạo..." : "Xem trước"}
                </button>
                <button type="button" disabled={loading || selectedModules.length === 0} onClick={handleDownloadPdf} className="rounded bg-amber-500 px-3 py-1 font-bold text-slate-950 hover:bg-amber-400 disabled:opacity-50">
                  Xuất PDF
                </button>
              </div>
            </div>
            {previewHtml ? (
              <iframe title="PDF Report Preview" srcDoc={previewHtml} className="h-[520px] w-full flex-1 bg-white" />
            ) : (
              <div className="flex h-[520px] flex-1 items-center justify-center p-6 text-center text-xs text-slate-400">
                Chọn các phụ lục bên trái rồi bấm <b>“Xem trước”</b> để kiểm tra trực tiếp bố cục A4 Đứng / A4 Ngang hoặc bấm <b>“Xuất PDF”</b> để tải file báo cáo chuẩn BCNCKT.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
export default PdfReportBuilderModal;
