"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Cable,
  CheckCircle2,
  CloudUpload,
  Database,
  Download,
  FileSpreadsheet,
  FileText,
  FolderOpen,
  GitCompare,
  Home,
  Network,
  PanelLeftClose,
  PanelLeftOpen,
  PanelRightClose,
  PanelRightOpen,
  Play,
  Printer,
  RefreshCw,
  Save,
  SlidersHorizontal,
  Sparkles,
  Wrench,
  XCircle,
  Zap,
} from "lucide-react";
import {
  type ExcelCellModel,
  type ModuleCalcResponse,
  type RouteType,
  type SweepResponse,
  type WorkbookId,
} from "@/types/suite";
import { WORKBOOK_META } from "@/lib/wbConfigs";
import { VOLTAGE_PRESETS, WORKBOOK_VOLTAGE_GROUPS, type VoltageLevelKey } from "@/lib/voltagePresets";
import { downloadReport, downloadZnOData, getApiBaseUrl, sweepWb } from "@/lib/api";
import { buildPdfWorkbookState } from "@/lib/pdfWorkbookMapper";
import { useHomeCenter } from "@/context/HomeCenterContext";
import KatexFormula from "@/components/KatexFormula";
import ExcelGridSheet from "@/components/ExcelGridSheet";
import AppendixA4Sheet from "@/components/AppendixA4Sheet";
import CorrelationDock from "@/components/CorrelationDock";
import MasterCableModal from "@/components/MasterCableModal";
import PdfReportBuilderModal from "@/components/report/PdfReportBuilderModal";
import CustomTopologyPanel from "@/components/CustomTopologyPanel";
import SingleLineDiagramSvg from "@/components/SingleLineDiagramSvg";
import { Wb06FeederSLD, type SldFeeder } from "@/components/wb06/Wb06FeederSLD";
import ExecutiveKpiStrip from "@/components/ExecutiveKpiStrip";
import ScenarioComparePanel, { type SavedScenarioItem } from "@/components/ScenarioComparePanel";

export default function ExcelWorkbenchShell({ wbId }: { wbId: WorkbookId }) {
  const meta = WORKBOOK_META[wbId];
  const {
    currentUser,
    activeProjectMeta,
    state,
    catalog,
    isRescanningLibrary,
    rescanLibrary,
    addCustomCable,
    deleteCustomCable,
    setCustomRows,
    isRecalculatingDag,
    activeVoltageLevel,
    applyVoltageLevel,
    activeRouteType,
    applyRouteType,
    getWbInput,
    setWbInput,
    runWbCalc,
    recalculateEntireDag,
    saveActiveProjectToServer,
    exportProjectJson,
    importProjectJson,
  } = useHomeCenter();

  const [inputs, setInputs] = useState<Record<string, unknown>>({});
  const [activeSheetIdx, setActiveSheetIdx] = useState(0);
  const [sldTabActive, setSldTabActive] = useState(false);
  const [selectedCell, setSelectedCell] = useState<ExcelCellModel | null>(null);
  const [leftOpen, setLeftOpen] = useState(true);
  const [chartDockOpen, setChartDockOpen] = useState(true);
  const [dockWidthPct, setDockWidthPct] = useState(38);
  const [sweepData, setSweepData] = useState<SweepResponse | null>(null);
  const [sweepParam, setSweepParam] = useState(meta.defaultSweepParam);
  const [sweepLoading, setSweepLoading] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [cableModalOpen, setCableModalOpen] = useState(false);
  const [pdfModalOpen, setPdfModalOpen] = useState(false);
  const [customPanelOpen, setCustomPanelOpen] = useState(
    wbId === "WB06" || wbId === "WB07" || wbId === "WB08"
  );
  const [comparePanelOpen, setComparePanelOpen] = useState(false);
  const [savedScenarios, setSavedScenarios] = useState<Record<string, SavedScenarioItem[]>>({});

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const result: ModuleCalcResponse | undefined = state.module_results[wbId];
  const pdfWorkbookState = useMemo(() => buildPdfWorkbookState(state), [state]);

  const notify = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast((curr) => (curr === msg ? null : curr)), 3500);
  };

  const triggerSweep = useCallback(
    async (nextInputs: Record<string, unknown>, paramName: string) => {
      const sl = meta.sliders.find((s) => s.param === paramName) || meta.sliders[0];
      if (!sl || Object.keys(nextInputs).length === 0) return;
      setSweepLoading(true);
      try {
        const res = await sweepWb(wbId, {
          base_inputs: nextInputs,
          param_x: sl.param,
          x_min: sl.sweepMin,
          x_max: sl.sweepMax,
          steps: 21,
        });
        setSweepData(res);
      } catch {
        // silent
      } finally {
        setSweepLoading(false);
      }
    },
    [meta.sliders, wbId]
  );

  // Initialize workbook inputs + auto-calculate + load charts
  useEffect(() => {
    let active = true;
    setActiveSheetIdx(0);
    setSldTabActive(false);
    setSelectedCell(null);
    setErrorMsg(null);
    setSweepParam(meta.defaultSweepParam);
    setCustomPanelOpen(wbId === "WB06" || wbId === "WB07" || wbId === "WB08");

    getWbInput(wbId)
      .then(async (def) => {
        if (!active) return;
        setInputs(def);
        try {
          await runWbCalc(wbId, def);
        } catch (err) {
          if (active) setErrorMsg(err instanceof Error ? err.message : "Lỗi tính toán");
        }
        if (active) {
          triggerSweep(def, meta.defaultSweepParam);
        }
      })
      .catch((err) => {
        if (active) setErrorMsg(err instanceof Error ? err.message : "Lỗi kết nối Backend");
      });

    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [wbId]);

  // Sync local inputs & charts whenever Master Cable spec, Voltage Level, or Route Type updates
  useEffect(() => {
    const synced = state.module_inputs[wbId];
    if (synced && Object.keys(synced).length > 0) {
      setInputs(synced);
      triggerSweep(synced, sweepParam);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state.master_cable, state.context.Un_kV, state.context.route_type]);

  // Ensure fresh calculation if active project loads with no cached result (e.g. upgraded WB08 v3.1)
  useEffect(() => {
    if (!result && Object.keys(inputs).length > 0) {
      runWbCalc(wbId, inputs).catch(() => {});
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeProjectMeta?.id, result]);

  const handleBulkInputChange = (next: Record<string, unknown>) => {
    setInputs(next);
    setWbInput(wbId, next);
    setErrorMsg(null);

    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(async () => {
      try {
        await runWbCalc(wbId, next);
        triggerSweep(next, sweepParam);
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : "Dữ liệu không hợp lệ");
      }
    }, 80);
  };

  const handleSwitchVoltage = async (levelKey: VoltageLevelKey) => {
    try {
      await applyVoltageLevel(levelKey, wbId);
      const preset = VOLTAGE_PRESETS.find((p) => p.key === levelKey);
      notify(`Đã chuyển cấp điện áp ${preset?.shortLabel || levelKey} & tự động tính lại!`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Lỗi chuyển cấp điện áp");
    }
  };

  const wbScenarios = savedScenarios[wbId] || [];

  const handleSaveScenario = (label: string) => {
    if (!result) return;
    const item: SavedScenarioItem = {
      id: `sc_${Date.now()}`,
      label,
      inputs: JSON.parse(JSON.stringify(inputs)),
      result: JSON.parse(JSON.stringify(result)),
      createdAt: new Date().toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit" }),
    };
    setSavedScenarios((prev) => ({ ...prev, [wbId]: [...(prev[wbId] || []), item] }));
    notify(`Đã lưu "${label}" vào bảng so sánh!`);
  };

  const handleLoadScenario = async (item: SavedScenarioItem) => {
    const cloned = JSON.parse(JSON.stringify(item.inputs)) as Record<string, unknown>;
    setInputs(cloned);
    setWbInput(wbId, cloned);
    await runWbCalc(wbId, cloned);
    triggerSweep(cloned, sweepParam);
    notify(`Đã nạp lại "${item.label}"!`);
  };

  const handleDeleteScenario = (id: string) => {
    setSavedScenarios((prev) => ({ ...prev, [wbId]: (prev[wbId] || []).filter((x) => x.id !== id) }));
  };

  const handleLiveEdit = (fieldKey: string, value: unknown) => {
    const next = { ...inputs, [fieldKey]: value };
    setInputs(next);
    setWbInput(wbId, next);
    setErrorMsg(null);

    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(async () => {
      try {
        await runWbCalc(wbId, next);
        triggerSweep(next, sweepParam);
      } catch (err) {
        setErrorMsg(err instanceof Error ? err.message : "Dữ liệu không hợp lệ");
      }
    }, 80);
  };

  const handleApplyCatalogCable = async (cable: Record<string, unknown>) => {
    const patch: Record<string, unknown> = {};
    if ("cable_id" in inputs) patch.cable_id = cable.id;
    const isSub = Boolean(cable.is_submarine) || String(cable.environment) === "submarine" || String(cable.application) === "submarine_cable";
    const geo = (cable.geometry && typeof cable.geometry === "object" ? cable.geometry : {}) as Record<string, unknown>;
    const scode = String(cable.sheath_code || "").toUpperCase();
    const unKv = Number(cable.Un_kV ?? cable.u_n_kV ?? 35);
    const umKv = Number(cable.Um_kV || (unKv >= 400 ? 550 : unKv >= 200 ? 245 : unKv >= 150 ? 170 : unKv >= 125 ? 145 : unKv >= 100 ? 123 : unKv >= 60 ? 72.5 : unKv >= 33 ? 40.5 : unKv >= 28 ? 36 : unKv >= 15 ? 24 : 1.2));
    const derivedSheathMat =
      String(cable.sheath_material || "") ||
      (scode === "CAS" || scode === "SAS" ? "Al" : scode.startsWith("LEAD") ? "Pb" : "Cu");
    const derivedSheathType =
      String(cable.sheath_type || "") ||
      (scode === "CWS" || scode === "CWS_SWA" || String(cable.screen_type) === "copper_wire_screen" ? "wire_5_3" : "tube_6_1");

    if (wbId === "WB01" || wbId === "WB02") {
      patch.route_type = isSub ? "submarine_cable" : "onshore_cable";
      patch.Un_kV = unKv;
      patch.conductor_material = cable.conductor_material;
      patch.section_mm2 = Number(cable.section_mm2 || 300);
      patch.r_c_mm = Number(cable.r_c_mm || 10.2);
      patch.r_i_mm = Number(cable.r_i_mm || 20.7);
      patch.R20_ohm_km = Number(cable.R20_ohm_km || 0.0601);
      if (wbId === "WB01") {
        patch.mode = "cable";
        patch.r_screen_mm = Number(cable.sheath_r_mean_mm || Number(cable.r_i_mm || 20.7) + 1.5);
        patch.eps_r = Number(cable.eps_r || 2.5);
        if (cable.C_uF_km) patch.C_override_uF_km = Number(cable.C_uF_km);
        if (cable.d_outer_mm) patch.S_phase_mm = Math.max(Number(cable.d_outer_mm), Number(inputs.S_phase_mm || 100));
      } else {
        patch.C_uF_km = Number(cable.C_uF_km || 0.2);
        patch.tan_d = Number(cable.tan_d || 0.001);
        patch.d_outer_mm = Number(cable.d_outer_mm || 80);
        patch.I_load_A = Math.round(Number(cable.I_amp_A || 600) * 0.85);
        if (isSub) {
          patch.rho_T_K_m_W = 0.75;
          if (Number(inputs.j_tube_air_gap_mm ?? 0) === 0) patch.j_tube_air_gap_mm = 30;
        } else {
          patch.j_tube_air_gap_mm = 0;
        }
      }
    } else if (wbId === "WB03") {
      patch.route_type = isSub ? "submarine_cable" : "onshore_cable";
      patch.wb_link_source = `CatalogDB v4.0 (${String(cable.manufacturer || "Master")} — ${String(cable.id)})`;
      patch.conductor_material = cable.conductor_material;
      patch.S_cond_mm2 = Number(cable.section_mm2 || 300);
      if (geo.d_conductor_mm) patch.d_cond_mm = Number(geo.d_conductor_mm);
      patch.sheath_type = derivedSheathType;
      patch.sheath_material = derivedSheathMat;
      patch.S_sheath_mm2 = Number(cable.sheath_section_mm2 || 120);
      patch.delta_sheath_mm = Number(cable.sheath_thickness_mm || 1.8);
      if (cable.S_1wire_mm2) patch.S_1wire_mm2 = Number(cable.S_1wire_mm2);
      const armSec = Number(cable.armour_section_mm2 || 0);
      patch.S_armour_mm2 = armSec;
      patch.share_mode = armSec > 0 ? "resistive_G" : "none";
      if (cable.armour_material) patch.armour_material = String(cable.armour_material);
      if (cable.d_outer_mm) patch.S_phase_m = Number(Math.max(0.03, Number(cable.d_outer_mm) / 1000.0).toFixed(3));
    } else if (wbId === "WB04") {
      patch.Un_kV = unKv;
      patch.I_load_A = Math.round(Number(cable.I_amp_A || 800) * 0.85);
      if (cable.sheath_r_mean_mm) patch.r_sheath_mean_mm = Number(cable.sheath_r_mean_mm);
      if (cable.d_outer_mm) patch.S_phase_mm = Math.max(Number(cable.d_outer_mm) * 1.15, Number(cable.sheath_r_mean_mm || 25) * 2.15);
    } else if (wbId === "WB05") {
      patch.Un_kV = unKv;
      patch.Um_kV = umKv;
    } else if (wbId === "WB06") {
      const branches = (Array.isArray(inputs.branches) ? inputs.branches : []) as Record<string, unknown>[];
      const n = branches.length + 1;
      const lastNode = branches.length > 0 ? String(branches[branches.length - 1].to_node || "TBA") : "TBA";
      const isMeterUnit = String(inputs.length_unit ?? "km") === "m";
      const newBr = {
        branch_id: `L${n}_${isSub ? "BIEN" : "CAP"}`,
        from_node: lastNode,
        to_node: `T${n}`,
        line_type: isSub ? "submarine" : "cable",
        catalog_id: String(cable.id || ""),
        cable_name: String(cable.cable_type || cable.name || cable.id || ""),
        material: String(cable.conductor_material || "Cu"),
        length_km: isMeterUnit ? 1500 : 1.5,
        R20_ohm_km: Number(cable.R20_ohm_km || 0.06),
        X_ohm_km: Number(cable.X_ohm_km || 0.115),
        C0_uF_km: Number(cable.C_uF_km || 0.24),
        I_amp_A: Number(cable.I_amp_A || 500),
        P_gen_MW: 6.0,
        Q_gen_MVAr: 0.0,
      };
      patch.branches = [...branches, newBr];
    } else if (wbId === "WB07") {
      const segs = (Array.isArray(inputs.segments) ? inputs.segments : []) as Record<string, unknown>[];
      const n = segs.length + 1;
      const cUf = Number(cable.C_uF_km || 0.245);
      const bMs = Number((2 * Math.PI * 50 * cUf * 1e-3).toFixed(4));
      patch.segments = [
        ...segs,
        {
          segment_id: `F${n}_${isSub ? "BIEN" : "CAP"}`,
          segment_type: isSub ? "submarine" : "cable",
          catalog_id: String(cable.id || ""),
          length_km: 2.0,
          B_mS_km: bMs,
          X_ohm_km: Number(cable.X_ohm_km || 0.115),
          P_downstream_MW: 20.0,
        },
      ];
    }
    const next = { ...inputs, ...patch };
    setInputs(next);
    setWbInput(wbId, next);
    await runWbCalc(wbId, next);
    triggerSweep(next, sweepParam);
    setActiveSheetIdx(0);
    setSldTabActive(false);
    notify(`Đã nạp mã cáp: ${String(cable.name)} vào ${wbId}!`);
  };

  const handleAddCustomCable = async (cable: Record<string, unknown>, applyNow: boolean) => {
    const saved = await addCustomCable(cable);
    notify(`Đã lưu mã cáp "${String(saved.name)}" vào Catalog!`);
    if (applyNow) {
      await handleApplyCatalogCable(saved);
    }
  };

  const handleDeleteCustomCable = async (cableId: string) => {
    await deleteCustomCable(cableId);
    notify("Đã xóa mã cáp tự tạo khỏi Catalog!");
  };

  const applyRemediation = async (params: Record<string, unknown>) => {
    const valid: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(params)) {
      if (k in inputs) valid[k] = v;
    }
    if (Object.keys(valid).length === 0) return;
    const next = { ...inputs, ...valid };
    setInputs(next);
    setWbInput(wbId, next);
    await runWbCalc(wbId, next);
    triggerSweep(next, sweepParam);
    notify("Đã áp dụng gợi ý khắc phục và tính lại tức thời!");
  };

  const handleSaveServer = async () => {
    try {
      await saveActiveProjectToServer();
      notify("Đã đồng bộ bảng tính lên Home Center Server!");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Lỗi lưu Server");
    }
  };

  const handleExport = async (fmt: "docx" | "xlsx") => {
    const bag = Object.keys(state.module_results).length > 0 ? state.module_results : result ? { [wbId]: result } : {};
    await downloadReport(fmt, state.context.project_name, state.context as unknown as Record<string, unknown>, bag);
    notify(`Đã tải xuống tệp .${fmt}`);
  };

  const rawSheets = result?.sheets || [];
  const isCableWb = ["WB01", "WB02", "WB03", "WB04", "WB05", "WB06", "WB07"].includes(wbId);
  const sheets =
    isCableWb && !rawSheets.some((s) => s.sheet_kind === "catalog")
      ? [
          ...rawSheets.slice(0, Math.max(0, rawSheets.length - 1)),
          {
            sheet_id: `${wbId.toLowerCase()}_cat`,
            name: "Catalog Cáp",
            sheet_kind: "catalog" as const,
            color: "#64748b",
            subtitle: "Master Cable Catalog v4.0 (380+ mã cáp Biển & Bờ: CAS/SAS/LEAD/CWS/SWA) — Chọn 1 mã cáp để tự điền vào bảng tính hoặc '+ Thêm Cáp mới'",
            columns: [],
            rows: [],
            diagram_params: {},
          },
          ...rawSheets.slice(Math.max(0, rawSheets.length - 1)),
        ]
      : rawSheets;
  const activeSheet = sheets[Math.min(activeSheetIdx, Math.max(0, sheets.length - 1))];

  return (
    <div className="h-screen flex flex-col bg-slate-100 overflow-hidden select-none">
      {/* 1. TOP EXCEL RIBBON TOOLBAR */}
      <header className="bg-emerald-900 text-white px-3 py-1.5 flex flex-wrap items-center justify-between gap-2 shadow print:hidden">
        <div className="flex items-center gap-2 min-w-0">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-emerald-800 hover:bg-emerald-700 text-xs font-bold border border-emerald-600/60"
            title="Quay về Home Center"
          >
            <Home className="w-3.5 h-3.5" />
            <span>Home Center</span>
          </Link>
          <button
            type="button"
            onClick={() => setLeftOpen((v) => !v)}
            className="p-1 rounded hover:bg-emerald-800 text-emerald-100"
            title="Ẩn/Hiện danh sách 10 Workbooks"
          >
            {leftOpen ? <PanelLeftClose className="w-4 h-4" /> : <PanelLeftOpen className="w-4 h-4" />}
          </button>
          <div className="truncate">
            <span className="text-xs font-bold">{state.context.project_name}</span>
            <span className="mx-1.5 text-emerald-400">·</span>
            <span className="text-[11px] text-emerald-200 font-mono">{wbId}</span>
            {activeProjectMeta && (
              <span className="ml-2 px-1.5 py-0.5 rounded bg-emerald-950/60 text-[10px] text-emerald-200">
                {activeProjectMeta.visibility === "team" ? "Dự án Nhóm" : "Cá nhân"}
              </span>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {currentUser && (
            <span className="hidden xl:inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-emerald-950/50 text-[11px] text-emerald-100 mr-1">
              <span className="w-2 h-2 rounded-full bg-emerald-400" />
              {currentUser.full_name}
            </span>
          )}
          {isCableWb && (
            <button
              type="button"
              onClick={() => {
                const idx = sheets.findIndex((s) => s.sheet_kind === "catalog");
                if (idx >= 0) {
                  setCustomPanelOpen(false);
                  setSldTabActive(false);
                  setActiveSheetIdx(idx);
                }
              }}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded text-[11px] font-bold bg-teal-600 hover:bg-teal-500 text-white border border-teal-400/50 shadow-sm"
              title="Mở bộ lọc Master Cable Catalog (Biển/Bờ, LV/MV/HV/EHV, LS VINA/ZTT/CADI-SUN...)"
            >
              <Database className="w-3.5 h-3.5" />
              <span>Catalog Cáp ({catalog?.cables?.length ?? 100}+)</span>
            </button>
          )}
          {isCableWb && (
            <button
              type="button"
              onClick={() => {
                const catIdx = sheets.findIndex((s) => s.sheet_kind === "catalog");
                if (catIdx >= 0) {
                  setSldTabActive(false);
                  setActiveSheetIdx(catIdx);
                }
              }}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded text-[11px] font-bold bg-teal-600 hover:bg-teal-500 text-white border border-teal-400/50 shadow-sm"
              title="Mở bộ chọn Master Cable Catalog v4.0 (380+ mã cáp LS VINA, ZTT, LS Cable, ABB/NKT, Cadivi)"
            >
              <Cable className="w-3.5 h-3.5" />
              <span>Catalog Cáp ({catalog?.cables?.length || 381})</span>
            </button>
          )}

          <button
            type="button"
            onClick={() => setCableModalOpen(true)}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded text-[11px] font-bold bg-sky-600 hover:bg-sky-500 text-white border border-sky-400/50 shadow-sm"
            title="Nhập đầy đủ 28 thông số cáp & tự động cập nhật WB01–WB06"
          >
            <Cable className="w-3.5 h-3.5" />
            <span>Thông số Cáp (28 biến)</span>
          </button>

          <button
            type="button"
            onClick={() => setCustomPanelOpen((v) => !v)}
            className={`inline-flex items-center gap-1 px-2.5 py-1 rounded text-[11px] font-bold border shadow-sm transition ${
              customPanelOpen
                ? "bg-amber-500 text-slate-950 border-amber-300"
                : "bg-indigo-600 hover:bg-indigo-500 text-white border-indigo-400/50"
            }`}
            title="Tùy chỉnh sơ đồ phân nhánh, thêm/xóa đoạn tuyến, thêm tuabin/TBA & toàn bộ thông số"
          >
            <SlidersHorizontal className="w-3.5 h-3.5" />
            <span>Tùy chỉnh Sơ đồ / Thông số</span>
          </button>

          <button
            type="button"
            onClick={() => setComparePanelOpen((v) => !v)}
            className={`inline-flex items-center gap-1 px-2.5 py-1 rounded text-[11px] font-bold border shadow-sm transition ${
              comparePanelOpen
                ? "bg-purple-400 text-slate-950 border-purple-200"
                : "bg-purple-700 hover:bg-purple-600 text-white border-purple-400/50"
            }`}
            title="Lưu & So sánh nhiều phương án thiết kế (PA1 / PA2 / PA3...)"
          >
            <GitCompare className="w-3.5 h-3.5" />
            <span>So sánh PA{wbScenarios.length > 0 ? ` (${wbScenarios.length})` : ""}</span>
          </button>

          <button
            type="button"
            onClick={handleSaveServer}
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] font-semibold bg-emerald-700 hover:bg-emerald-600 border border-emerald-500/50"
          >
            <CloudUpload className="w-3.5 h-3.5" />
            <span>Lưu Server</span>
          </button>
          <button
            type="button"
            onClick={exportProjectJson}
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] bg-emerald-800/80 hover:bg-emerald-700"
            title="Lưu project.json"
          >
            <Save className="w-3.5 h-3.5" />
            <span>JSON</span>
          </button>
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] bg-emerald-800/80 hover:bg-emerald-700"
            title="Mở project.json"
          >
            <FolderOpen className="w-3.5 h-3.5" />
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept=".json"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (!f) return;
              const rd = new FileReader();
              rd.onload = () => {
                try {
                  importProjectJson(String(rd.result || ""));
                  notify("Đã nạp project.json!");
                } catch {
                  notify("Lỗi đọc project.json");
                }
              };
              rd.readAsText(f);
              e.target.value = "";
            }}
            className="hidden"
          />

          <button
            type="button"
            onClick={async () => {
              await rescanLibrary();
              notify("Đã quét lại toàn bộ reference_library/!");
            }}
            disabled={isRescanningLibrary}
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] bg-amber-600 hover:bg-amber-500 font-semibold"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRescanningLibrary ? "animate-spin" : ""}`} />
            <span>Quét lại reference_library/</span>
          </button>

          <button
            type="button"
            onClick={async () => {
              await recalculateEntireDag();
              notify("Đã tính đồng bộ toàn bộ 10 Workbooks (DAG)!");
            }}
            disabled={isRecalculatingDag}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded text-[11px] font-bold bg-blue-600 hover:bg-blue-500"
          >
            <Play className="w-3.5 h-3.5" />
            <span>{isRecalculatingDag ? "Đang chạy..." : "Tính toàn bộ"}</span>
          </button>

          <button
            type="button"
            onClick={() => handleExport("xlsx")}
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] bg-emerald-800 hover:bg-emerald-700"
          >
            <FileSpreadsheet className="w-3.5 h-3.5" />
            <span>.xlsx</span>
          </button>
          <button
            type="button"
            onClick={() => handleExport("docx")}
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] bg-emerald-800 hover:bg-emerald-700"
          >
            <FileText className="w-3.5 h-3.5" />
            <span>.docx</span>
          </button>
          <button
            type="button"
            onClick={() => setPdfModalOpen(true)}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded text-[11px] font-bold bg-amber-500 hover:bg-amber-400 text-slate-950 border border-amber-300 shadow-sm"
            title="Mở trình tạo Báo cáo Phụ lục Tính toán Điện PDF chuẩn BCNCKT / TKCS (PL-01..PL-09)"
          >
            <FileText className="w-3.5 h-3.5" />
            <span>Xuất PDF Báo cáo</span>
          </button>
          {wbId === "WB05" && (
            <button
              type="button"
              onClick={() => downloadZnOData(Number(inputs.csv_Ur_kV || 420), Number(inputs.csv_Upl_kV || 990), Number(inputs.csv_Ups_kV || 830))}
              className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] bg-amber-700 hover:bg-amber-600"
            >
              <Download className="w-3.5 h-3.5" />
              <span>ZnO</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] bg-emerald-800 hover:bg-emerald-700"
            title="In A4"
          >
            <Printer className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={() => setChartDockOpen((v) => !v)}
            className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] bg-emerald-950/60 hover:bg-emerald-800 border border-emerald-600/40"
            title="Bật/Tắt khung Biểu đồ tương quan"
          >
            {chartDockOpen ? <PanelRightClose className="w-3.5 h-3.5" /> : <PanelRightOpen className="w-3.5 h-3.5" />}
            <span className="hidden sm:inline">Biểu đồ</span>
          </button>
        </div>
      </header>

      {/* 1B. VOLTAGE-LEVEL & ROUTE-TYPE SELECTOR BAR */}
      <div className="bg-slate-800 text-slate-100 px-3 py-1 flex flex-wrap items-center justify-between gap-2 border-b border-slate-700 text-[11px] print:hidden">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="inline-flex items-center gap-1 font-bold text-amber-300 mr-1">
            <Zap className="w-3.5 h-3.5" />
            Cấp điện áp:
          </span>
          {VOLTAGE_PRESETS.map((vp) => {
            const isAct = activeVoltageLevel === vp.key;
            return (
              <button
                key={vp.key}
                type="button"
                onClick={() => handleSwitchVoltage(vp.key)}
                title={vp.description}
                className={`px-2 py-0.5 rounded font-semibold transition ${
                  isAct
                    ? "bg-white text-slate-900 shadow-sm ring-1 ring-amber-400"
                    : "bg-slate-700/80 text-slate-200 hover:bg-slate-600"
                }`}
              >
                {vp.shortLabel}
              </button>
            );
          })}

          {(wbId === "WB01" || wbId === "WB02" || wbId === "WB03" || wbId === "WB06" || wbId === "WB07" || wbId === "WB09") && (
            <>
              <span className="mx-1 text-slate-500">|</span>
              <span className="font-bold text-cyan-300 mr-0.5">Loại tuyến:</span>
              {(
                [
                  { id: "onshore_cable", label: "Cáp ngầm bờ" },
                  { id: "submarine_cable", label: "Cáp ngầm biển" },
                  { id: "overhead_line", label: "Đường dây trên không" },
                ] as Array<{ id: RouteType; label: string }>
              ).map((rt) => {
                const isAct = activeRouteType === rt.id;
                return (
                  <button
                    key={rt.id}
                    type="button"
                    onClick={async () => {
                      await applyRouteType(rt.id, wbId);
                      notify(`Đã chuyển Loại tuyến sang "${rt.label}" & đồng bộ DAG!`);
                    }}
                    className={`px-2 py-0.5 rounded font-semibold transition ${
                      isAct
                        ? rt.id === "submarine_cable"
                          ? "bg-cyan-400 text-slate-950 shadow-sm"
                          : rt.id === "overhead_line"
                          ? "bg-amber-400 text-slate-950 shadow-sm"
                          : "bg-emerald-400 text-slate-950 shadow-sm"
                        : "bg-slate-700/80 text-slate-200 hover:bg-slate-600"
                    }`}
                  >
                    {rt.label}
                  </button>
                );
              })}
            </>
          )}
        </div>
        <span className="hidden xl:inline text-[10px] text-slate-300">
          {VOLTAGE_PRESETS.find((v) => v.key === activeVoltageLevel)?.description}
        </span>
      </div>

      {/* 2. EXCEL fx FORMULA BAR */}
      <div className="bg-white border-b border-slate-300 px-3 py-1.5 flex items-center gap-2.5 text-xs print:hidden">
        <div className="w-16 px-2 py-1 rounded border border-slate-300 bg-slate-50 font-mono font-bold text-center text-slate-700 shrink-0">
          {selectedCell?.ref || "A1"}
        </div>
        <div className="px-2 py-0.5 rounded bg-emerald-50 border border-emerald-200 font-serif italic font-bold text-emerald-800 shrink-0">
          fx
        </div>
        <div className="flex-1 min-w-0 overflow-x-auto flex items-center gap-3 py-0.5">
          {selectedCell?.formula_latex ? (
            <>
              <KatexFormula latex={selectedCell.formula_latex} />
              {selectedCell.substituted_latex && (
                <span className="text-slate-500 border-l border-slate-300 pl-3">
                  <KatexFormula latex={selectedCell.substituted_latex} />
                </span>
              )}
            </>
          ) : selectedCell ? (
            <span className="font-mono text-slate-700">
              {selectedCell.field_key ? `Input [${selectedCell.field_key}] = ` : ""}
              <strong>{String(selectedCell.value ?? "")}</strong> {selectedCell.unit}
              {selectedCell.substituted_latex ? ` — ${selectedCell.substituted_latex}` : ""}
            </span>
          ) : (
            <span className="text-slate-400">
              Click vào bất kỳ ô kết quả nào trên Sheet để xem công thức KaTeX & giá trị thế số (hoặc gõ trực tiếp vào ô nền vàng để tính lại &lt;50ms).
            </span>
          )}
        </div>
        {toast && (
          <span className="px-2.5 py-0.5 rounded-full bg-blue-100 text-blue-800 text-[11px] font-semibold shrink-0">
            {toast}
          </span>
        )}
      </div>

      {/* 3. MAIN WORKBENCH BODY (Left 10-Workbook Rail + Center Excel Sheet + Right ECharts Split-Pane) */}
      <div className="flex-1 flex min-h-0 overflow-hidden">
        {/* Left Collapsible 10-Workbook Sidebar */}
        {leftOpen && (
          <aside className="w-56 shrink-0 bg-slate-900 text-slate-100 border-r border-slate-800 flex flex-col overflow-y-auto print:hidden">
            <div className="px-3 py-2 text-[10px] font-bold uppercase tracking-wider text-slate-400 border-b border-slate-800">
              10 Workbooks theo Cấp điện áp
            </div>
            <div className="p-1.5 space-y-2.5 flex-1">
              {WORKBOOK_VOLTAGE_GROUPS.map((grp) => (
                <div key={grp.groupId} className="space-y-0.5">
                  <div className="px-2 pt-1 pb-0.5 flex items-center justify-between">
                    <span className="text-[10px] font-bold uppercase tracking-wide text-slate-400 truncate">
                      {grp.title}
                    </span>
                  </div>
                  <div className="px-2 pb-1">
                    <span
                      className="inline-block rounded px-1.5 py-0.5 text-[9px] font-bold text-white"
                      style={{ backgroundColor: grp.accentColor }}
                    >
                      {grp.voltageBadge}
                    </span>
                  </div>
                  {grp.workbooks.map((id) => {
                    const m = WORKBOOK_META[id];
                    const r = state.module_results[id];
                    const stale = Boolean(state.stale_modules[id]);
                    const active = id === wbId;
                    return (
                      <Link
                        key={id}
                        href={`/workbench/${id}`}
                        className={`flex items-center justify-between gap-1.5 px-2.5 py-1.5 rounded-md text-xs transition ${
                          active ? "bg-emerald-700 text-white font-semibold" : "text-slate-300 hover:bg-slate-800"
                        }`}
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <span className="font-mono text-[10px] font-bold px-1.5 py-0.5 rounded bg-slate-800 text-emerald-300 shrink-0">
                            {id}
                          </span>
                          <span className="truncate text-[11px]">{m.shortName}</span>
                        </div>
                        <span
                          className={`w-2.5 h-2.5 rounded-full shrink-0 ${
                            stale
                              ? "bg-amber-400 animate-pulse"
                              : r?.overall_status === "PASS"
                              ? "bg-emerald-400"
                              : r?.overall_status === "WARN"
                              ? "bg-amber-400"
                              : r?.overall_status === "FAIL"
                              ? "bg-rose-500"
                              : "bg-slate-600"
                          }`}
                          title={stale ? "Cần tính lại" : r?.overall_status || "Chưa chạy"}
                        />
                      </Link>
                    );
                  })}
                </div>
              ))}
            </div>
            <div className="p-2.5 border-t border-slate-800 text-[10px] text-slate-400">
              <div className="font-semibold text-slate-300 truncate">{meta.excelRef}</div>
              <div className="truncate mt-0.5">{meta.standards}</div>
            </div>
          </aside>
        )}

        {/* Center Sheet Viewport */}
        <div
          className="flex-1 flex flex-col min-w-0 overflow-hidden"
          style={{ width: chartDockOpen ? `${100 - dockWidthPct}%` : "100%" }}
        >
          {/* Error & Warning Strip */}
          {errorMsg && (
            <div className="bg-rose-50 border-b border-rose-300 px-3 py-1.5 text-xs text-rose-800 font-medium print:hidden">
              ⚠ {errorMsg}
            </div>
          )}
          {result?.warnings && result.warnings.length > 0 && (
            <div className="bg-amber-50 border-b border-amber-300 px-3 py-1.5 text-xs text-amber-900 flex items-center gap-1.5 print:hidden">
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
              <span className="font-medium">{result.warnings[0]}</span>
            </div>
          )}

          {/* Executive Summary KPI Strip (At-a-glance for non-specialists + Senior QA/QC) */}
          {result && <ExecutiveKpiStrip result={result} />}

          {/* Multi-Scenario Option Comparison Panel */}
          {comparePanelOpen && (
            <div className="print:hidden">
              <ScenarioComparePanel
                wbId={wbId}
                scenarios={wbScenarios}
                onSaveCurrent={handleSaveScenario}
                onLoadScenario={handleLoadScenario}
                onDeleteScenario={handleDeleteScenario}
                onClose={() => setComparePanelOpen(false)}
              />
            </div>
          )}

          {/* Custom Topology / Full Parameter Editor Panel */}
          {customPanelOpen && Object.keys(inputs).length > 0 && (
            <div className="print:hidden">
              <CustomTopologyPanel
                wbId={wbId}
                inputs={inputs}
                catalog={catalog}
                onChangeInputs={handleBulkInputChange}
                onClose={() => setCustomPanelOpen(false)}
              />
            </div>
          )}

          {/* Active Sheet Scroll Container */}
          <div className="flex-1 overflow-auto bg-white">
            {sldTabActive && result ? (
              wbId === "WB06" && result.outputs?.sld_data ? (
                <div className="p-3">
                  <Wb06FeederSLD
                    u_n_kv={Number((result.outputs.sld_data as { u_n_kv?: number }).u_n_kv ?? inputs.Un_kV ?? 35)}
                    feeders={((result.outputs.sld_data as { feeders?: SldFeeder[] }).feeders || [])}
                    summary={(result.outputs.sld_data as {
                      summary: {
                        total_ic_A: number;
                        max_du_pct: number;
                        total_dp_kw: number;
                        total_dq_kvar: number;
                        total_dp_pct: number;
                        segment_count: number;
                      };
                    }).summary}
                  />
                </div>
              ) : (
                <SingleLineDiagramSvg wbId={wbId} inputs={inputs} result={result} />
              )
            ) : activeSheet && result ? (
              activeSheet.sheet_kind === "appendix_a4" ? (
                <AppendixA4Sheet
                  wbId={wbId}
                  inputs={inputs}
                  sheet={activeSheet}
                  result={result}
                  context={state.context}
                  onEditInput={handleLiveEdit}
                  customRows={state.custom_rows?.[wbId] || []}
                />
              ) : (
                <div className="flex flex-col min-h-full">
                  <ExcelGridSheet
                    wbId={wbId}
                    sheet={activeSheet}
                    selectedCellRef={selectedCell?.ref || null}
                    onSelectCell={setSelectedCell}
                    onEditInput={handleLiveEdit}
                    catalog={catalog}
                    onApplyCatalogCable={handleApplyCatalogCable}
                    onAddCustomCable={handleAddCustomCable}
                    onDeleteCustomCable={handleDeleteCustomCable}
                    customRows={state.custom_rows?.[wbId] || []}
                    onChangeCustomRows={(rows) => setCustomRows(wbId, rows)}
                  />

                  {/* Compact 3-Tier Remediation Drawer below Grid when FAIL */}
                  {result.remediations && result.remediations.length > 0 && (
                    <div className="m-3 rounded-lg border border-rose-200 bg-rose-50/70 p-3 space-y-2 print:hidden">
                      <div className="text-xs font-bold text-rose-900 flex items-center gap-1.5">
                        <Wrench className="w-3.5 h-3.5 text-rose-600" />
                        <span>Gợi ý Khắc phục Kỹ thuật (3 Cấp — Nhấn để áp dụng ngay vào Sheet)</span>
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                        {result.remediations.map((rem) => (
                          <div key={rem.level} className="bg-white rounded border border-rose-200 p-2.5 flex flex-col justify-between gap-1.5">
                            <div>
                              <span className="px-1.5 py-0.5 rounded bg-rose-100 text-rose-800 text-[10px] font-bold">
                                Cấp {rem.level}
                              </span>
                              <div className="text-[11px] font-bold text-slate-900 mt-1">{rem.title}</div>
                              <div className="text-[10px] text-slate-600 mt-0.5">{rem.description}</div>
                            </div>
                            {rem.action_params && Object.keys(rem.action_params).some((k) => k in inputs) && (
                              <button
                                type="button"
                                onClick={() => applyRemediation(rem.action_params)}
                                className="inline-flex items-center justify-center gap-1 px-2 py-1 rounded bg-rose-600 text-white text-[10px] font-semibold hover:bg-rose-700"
                              >
                                <Sparkles className="w-3 h-3" />
                                Áp dụng ngay
                              </button>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Auto Vietnamese Conclusion Footer */}
                  {result.conclusion_vi && (
                    <div className="mt-auto border-t border-slate-200 bg-slate-50 px-3.5 py-2 text-xs text-slate-700 flex items-center justify-between gap-3">
                      <span className="font-medium">{result.conclusion_vi}</span>
                      <span
                        className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-bold shrink-0 ${
                          result.overall_status === "PASS"
                            ? "bg-emerald-100 text-emerald-800"
                            : result.overall_status === "WARN"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-rose-100 text-rose-800"
                        }`}
                      >
                        {result.overall_status === "PASS" && <CheckCircle2 className="w-3.5 h-3.5" />}
                        {result.overall_status === "WARN" && <AlertTriangle className="w-3.5 h-3.5" />}
                        {result.overall_status === "FAIL" && <XCircle className="w-3.5 h-3.5" />}
                        {result.overall_status}
                      </span>
                    </div>
                  )}
                </div>
              )
            ) : (
              <div className="p-10 text-center text-xs text-slate-500">
                Đang nạp bảng tính {wbId}...
              </div>
            )}
          </div>

          {/* 4. BOTTOM EXCEL SHEET TABS BAR */}
          <footer className="bg-slate-200 border-t border-slate-300 px-2 pt-1 flex items-center justify-between gap-2 print:hidden">
            <div className="flex items-center gap-1 overflow-x-auto">
              {sheets.map((sh, idx) => {
                const isActive = !sldTabActive && idx === activeSheetIdx;
                return (
                  <button
                    key={sh.sheet_id}
                    type="button"
                    onClick={() => {
                      setSldTabActive(false);
                      setActiveSheetIdx(idx);
                      setSelectedCell(null);
                      if (sh.sheet_kind === "catalog") {
                        setCustomPanelOpen(false);
                      }
                    }}
                    className={`px-3 py-1.5 text-xs rounded-t-md border-t border-x transition whitespace-nowrap flex items-center gap-1.5 ${
                      isActive
                        ? "bg-white text-emerald-800 font-bold border-slate-300 -mb-px shadow-sm"
                        : "bg-slate-100 text-slate-600 border-transparent hover:bg-slate-50"
                    }`}
                    style={isActive ? { borderBottom: `3px solid ${sh.color}` } : undefined}
                  >
                    {sh.sheet_kind === "catalog" && <Database className="w-3 h-3" />}
                    {sh.sheet_kind === "appendix_a4" && <FileText className="w-3 h-3" />}
                    <span>{sh.name}</span>
                  </button>
                );
              })}
              <button
                type="button"
                onClick={() => {
                  setSldTabActive(true);
                  setSelectedCell(null);
                }}
                className={`px-3 py-1.5 text-xs rounded-t-md border-t border-x transition whitespace-nowrap flex items-center gap-1.5 ${
                  sldTabActive
                    ? "bg-white text-blue-800 font-bold border-slate-300 -mb-px shadow-sm"
                    : "bg-blue-50 text-blue-700 border-transparent hover:bg-blue-100"
                }`}
                style={sldTabActive ? { borderBottom: "3px solid #2563eb" } : undefined}
              >
                <Network className="w-3 h-3" />
                <span>
                  {wbId === "WB06" || wbId === "WB07" || wbId === "WB08" || wbId === "WB09"
                    ? "Sơ đồ 1 sợi (SLD)"
                    : "Sơ đồ Chuẩn (IEC/IEEE)"}
                </span>
              </button>
            </div>

            <div className="hidden md:flex items-center gap-2 text-[10px] text-slate-500 pb-1 shrink-0">
              <span>Độ rộng Biểu đồ:</span>
              <input
                type="range"
                min={26}
                max={55}
                value={dockWidthPct}
                onChange={(e) => setDockWidthPct(Number(e.target.value))}
                className="w-16 accent-emerald-700"
              />
            </div>
          </footer>
        </div>

        {/* Right Split-Pane Correlation Dock (ECharts + Sliders) */}
        {chartDockOpen && (
          <div className="shrink-0 h-full overflow-hidden print:hidden" style={{ width: `${dockWidthPct}%` }}>
            <CorrelationDock
              wbId={wbId}
              inputs={inputs}
              result={result}
              sweepData={sweepData}
              sweepParam={sweepParam}
              onChangeSweepParam={(p) => {
                setSweepParam(p);
                triggerSweep(inputs, p);
              }}
              onSliderChange={(p, v) => handleLiveEdit(p, v)}
              loading={sweepLoading}
            />
          </div>
        )}
      </div>

      <MasterCableModal
        open={cableModalOpen}
        onClose={() => setCableModalOpen(false)}
        onApplied={() => {
          const synced = state.module_inputs[wbId];
          if (synced) {
            setInputs(synced);
            triggerSweep(synced, sweepParam);
          }
          notify("Đã cập nhật toàn bộ thông số cáp sang WB01–WB06!");
        }}
      />

      <PdfReportBuilderModal
        isOpen={pdfModalOpen}
        onClose={() => setPdfModalOpen(false)}
        apiBaseUrl={getApiBaseUrl()}
        workbookState={pdfWorkbookState}
      />
    </div>
  );
}
