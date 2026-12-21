"use client";

import React, { useMemo, useState } from "react";
import {
  Anchor,
  Cable,
  Check,
  Database,
  Filter,
  Plus,
  Search,
  Trash2,
  Zap,
} from "lucide-react";
import type { CatalogData, WorkbookId } from "@/types/suite";

interface CableCatalogPickerProps {
  wbId?: WorkbookId;
  catalog: CatalogData | null | undefined;
  onApplyCable?: (cable: Record<string, unknown>) => void;
  onAddCustomCable?: (cable: Record<string, unknown>, applyNow: boolean) => Promise<void>;
  onDeleteCustomCable?: (cableId: string) => Promise<void>;
}

const DEFAULT_NEW_CABLE = {
  name: "",
  manufacturer: "Custom / Tự nhập",
  Un_kV: 35,
  cores: 3,
  is_submarine: false,
  conductor_material: "Cu",
  section_mm2: 300,
  r_c_mm: 10.2,
  r_i_mm: 20.7,
  d_outer_mm: 98.0,
  R20_ohm_km: 0.0601,
  X_ohm_km: 0.115,
  C_uF_km: 0.245,
  eps_r: 2.5,
  tan_d: 0.001,
  sheath_material: "Cu",
  sheath_section_mm2: 50,
  sheath_r_mean_mm: 22.0,
  sheath_thickness_mm: 1.2,
  I_amp_A: 520,
  notes: "",
};

const SCREEN_LABELS: Record<string, string> = {
  lead_sheath: "Vỏ chì (Lead)",
  copper_wire_screen: "Sợi đồng (CWS)",
  corrugated_al_sheath: "Nhôm gợn sóng (CAS)",
  copper_tape_screen: "Băng đồng (CTS)",
  none: "Hạ thế XLPE",
};

const VCLASS_BADGE: Record<string, string> = {
  LV: "bg-slate-100 text-slate-700 border-slate-300",
  MV: "bg-emerald-50 text-emerald-800 border-emerald-300",
  HV: "bg-amber-50 text-amber-800 border-amber-300",
  EHV: "bg-rose-50 text-rose-800 border-rose-300",
};

export default function CableCatalogPicker({
  wbId,
  catalog,
  onApplyCable,
  onAddCustomCable,
  onDeleteCustomCable,
}: CableCatalogPickerProps) {
  const [appFilter, setAppFilter] = useState<"all" | "submarine_cable" | "onshore_cable" | "overhead_line">("all");
  const [vClassFilter, setVClassFilter] = useState<"ALL" | "LV" | "MV" | "HV" | "EHV">("ALL");
  const [mfrFilter, setMfrFilter] = useState<string>("all");
  const [screenFilter, setScreenFilter] = useState<string>("all");
  const [searchTerm, setSearchTerm] = useState("");

  const [showAddCable, setShowAddCable] = useState(false);
  const [newCable, setNewCable] = useState(DEFAULT_NEW_CABLE);
  const [savingCable, setSavingCable] = useState(false);
  const [cableErr, setCableErr] = useState<string | null>(null);

  const allCables = useMemo(() => catalog?.cables || [], [catalog?.cables]);
  const allAcsr = useMemo(() => catalog?.acsr || [], [catalog?.acsr]);

  const manufacturers = useMemo(() => {
    const set = new Set<string>();
    for (const c of allCables) {
      if (c.manufacturer) set.add(String(c.manufacturer));
    }
    return Array.from(set).sort();
  }, [allCables]);

  const filteredCables = useMemo(() => {
    if (appFilter === "overhead_line") return [];
    const q = searchTerm.trim().toLowerCase();
    return allCables.filter((c) => {
      const app = String(c.application || (c.is_submarine ? "submarine_cable" : "onshore_cable"));
      if (appFilter !== "all" && app !== appFilter) return false;
      const vc = String(c.voltage_class || "MV").toUpperCase();
      if (vClassFilter !== "ALL" && vc !== vClassFilter) return false;
      if (mfrFilter === "custom") {
        if (!c.is_custom) return false;
      } else if (mfrFilter !== "all") {
        if (!String(c.manufacturer || "").toLowerCase().includes(mfrFilter.toLowerCase())) return false;
      }
      if (screenFilter !== "all") {
        if (screenFilter === "armoured_gsw") {
          if (Number(c.armour_section_mm2 || 0) <= 0) return false;
        } else if (String(c.screen_type || "") !== screenFilter) {
          return false;
        }
      }
      if (q) {
        const hay = `${c.id ?? ""} ${c.name ?? ""} ${c.manufacturer ?? ""} ${c.series ?? ""} ${c.voltage_rating ?? ""} ${c.Un_kV ?? ""} ${c.section_mm2 ?? ""} ${c.screen_type ?? ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [allCables, appFilter, vClassFilter, mfrFilter, screenFilter, searchTerm]);

  const filteredAcsr = useMemo(() => {
    if (appFilter !== "overhead_line") return [];
    const q = searchTerm.trim().toLowerCase();
    return allAcsr.filter((a) => {
      if (!q) return true;
      return `${a.id ?? ""} ${a.name ?? ""} ${a.S_mm2 ?? ""}`.toLowerCase().includes(q);
    });
  }, [allAcsr, appFilter, searchTerm]);

  const handleSubmitNewCable = async (applyNow: boolean) => {
    if (!onAddCustomCable) return;
    if (!newCable.name.trim()) {
      setCableErr("Vui lòng nhập Tên mã cáp (ví dụ: LS VINA 110kV 1x630mm² Cu XLPE Lead).");
      return;
    }
    setCableErr(null);
    setSavingCable(true);
    try {
      await onAddCustomCable(newCable, applyNow);
      setNewCable(DEFAULT_NEW_CABLE);
      setShowAddCable(false);
    } catch (err) {
      setCableErr(err instanceof Error ? err.message : "Lỗi lưu mã cáp mới.");
    } finally {
      setSavingCable(false);
    }
  };

  const resetFilters = () => {
    setAppFilter("all");
    setVClassFilter("ALL");
    setMfrFilter("all");
    setScreenFilter("all");
    setSearchTerm("");
  };

  return (
    <div className="p-3 space-y-3 bg-white">
      {/* Top Header Banner */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-2 text-xs text-emerald-950">
        <div className="flex flex-wrap items-center gap-2">
          <Database className="w-4 h-4 text-emerald-700 shrink-0" />
          <span className="font-bold">
            Master Cable Catalog v3.3 ({appFilter === "overhead_line" ? `${filteredAcsr.length} dây ACSR` : `${filteredCables.length} / ${allCables.length} mã cáp`})
          </span>
          <span className="text-[11px] text-emerald-800">
            LS VINA · ZTT · CADI-SUN · Cadivi · Hengtong · Prysmian · Nexans · ABB/NKT · IEC Standard
          </span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={resetFilters}
            className="rounded border border-emerald-300 bg-white px-2 py-1 text-[11px] font-semibold text-emerald-800 hover:bg-emerald-100"
          >
            Xóa bộ lọc
          </button>
          {onAddCustomCable && (
            <button
              type="button"
              onClick={() => setShowAddCable((v) => !v)}
              className="inline-flex items-center gap-1 rounded bg-emerald-700 px-2.5 py-1 text-xs font-bold text-white shadow-sm hover:bg-emerald-800"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>{showAddCable ? "Đóng form Thêm cáp" : "+ Thêm Cáp mới (Custom Cable)"}</span>
            </button>
          )}
        </div>
      </div>

      {/* Inline Custom Cable Creation Drawer */}
      {showAddCable && onAddCustomCable && (
        <div className="rounded-lg border-2 border-emerald-500 bg-emerald-50/40 p-3 space-y-2.5 text-xs">
          <div className="flex items-center justify-between">
            <div className="font-bold text-emerald-950">
              Nhập Thông số Mã Cáp Mới (Lưu vĩnh viễn vào Catalog chung cho WB01–WB07)
            </div>
            <span className="text-[10px] text-slate-500">Hỗ trợ đầy đủ Cáp ngầm bờ &amp; Cáp ngầm biển (Submarine)</span>
          </div>
          {cableErr && (
            <div className="rounded bg-rose-50 border border-rose-300 px-2.5 py-1 text-rose-800 font-medium">
              ⚠ {cableErr}
            </div>
          )}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2">
            <label className="col-span-2 flex flex-col">
              <span className="text-[10px] font-semibold text-slate-600">Tên mã cáp *</span>
              <input
                type="text"
                placeholder="vd: LS VINA 110kV 1x800mm² Cu XLPE Vỏ chì"
                value={newCable.name}
                onChange={(e) => setNewCable({ ...newCable, name: e.target.value })}
                className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 text-xs font-semibold"
              />
            </label>
            <label className="flex flex-col">
              <span className="text-[10px] font-semibold text-slate-600">Hãng NSX</span>
              <input
                type="text"
                value={newCable.manufacturer}
                onChange={(e) => setNewCable({ ...newCable, manufacturer: e.target.value })}
                className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 text-xs"
              />
            </label>
            <label className="flex flex-col">
              <span className="text-[10px] font-semibold text-slate-600">Loại cáp</span>
              <select
                value={newCable.is_submarine ? "sea" : "land"}
                onChange={(e) => setNewCable({ ...newCable, is_submarine: e.target.value === "sea" })}
                className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 text-xs font-semibold"
              >
                <option value="land">Cáp ngầm bờ</option>
                <option value="sea">Cáp ngầm biển</option>
              </select>
            </label>
            <label className="flex flex-col">
              <span className="text-[10px] font-semibold text-slate-600">Cấp ĐA Un (kV)</span>
              <input type="number" step="any" value={newCable.Un_kV} onChange={(e) => setNewCable({ ...newCable, Un_kV: Number(e.target.value) })} className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 text-right font-mono text-xs" />
            </label>
            <label className="flex flex-col">
              <span className="text-[10px] font-semibold text-slate-600">Số lõi / Vật liệu</span>
              <div className="mt-0.5 flex gap-1">
                <input type="number" min={1} max={4} value={newCable.cores} onChange={(e) => setNewCable({ ...newCable, cores: Number(e.target.value) })} className="w-14 rounded border border-slate-300 bg-yellow-50 px-1.5 py-1 text-right font-mono text-xs" />
                <select value={newCable.conductor_material} onChange={(e) => setNewCable({ ...newCable, conductor_material: e.target.value })} className="flex-1 rounded border border-slate-300 bg-yellow-50 px-1.5 py-1 text-xs font-semibold">
                  <option value="Cu">Cu</option>
                  <option value="Al">Al</option>
                </select>
              </div>
            </label>
            <label className="flex flex-col">
              <span className="text-[10px] font-semibold text-slate-600">Tiết diện S (mm²)</span>
              <input type="number" step="any" value={newCable.section_mm2} onChange={(e) => setNewCable({ ...newCable, section_mm2: Number(e.target.value) })} className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 text-right font-mono text-xs" />
            </label>
            <label className="flex flex-col">
              <span className="text-[10px] font-semibold text-slate-600">R20 (Ω/km)</span>
              <input type="number" step="0.0001" value={newCable.R20_ohm_km} onChange={(e) => setNewCable({ ...newCable, R20_ohm_km: Number(e.target.value) })} className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 text-right font-mono text-xs" />
            </label>
            <label className="flex flex-col">
              <span className="text-[10px] font-semibold text-slate-600">X (Ω/km) / C (μF/km)</span>
              <div className="mt-0.5 flex gap-1">
                <input type="number" step="0.001" value={newCable.X_ohm_km} onChange={(e) => setNewCable({ ...newCable, X_ohm_km: Number(e.target.value) })} className="w-1/2 rounded border border-slate-300 bg-yellow-50 px-1.5 py-1 text-right font-mono text-xs" />
                <input type="number" step="0.001" value={newCable.C_uF_km} onChange={(e) => setNewCable({ ...newCable, C_uF_km: Number(e.target.value) })} className="w-1/2 rounded border border-slate-300 bg-yellow-50 px-1.5 py-1 text-right font-mono text-xs" />
              </div>
            </label>
            <label className="flex flex-col">
              <span className="text-[10px] font-semibold text-slate-600">I_cp (A)</span>
              <input type="number" step="10" value={newCable.I_amp_A} onChange={(e) => setNewCable({ ...newCable, I_amp_A: Number(e.target.value) })} className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 text-right font-mono text-xs" />
            </label>
            <label className="flex flex-col">
              <span className="text-[10px] font-semibold text-slate-600">r_c / r_i / OD (mm)</span>
              <div className="mt-0.5 flex gap-1">
                <input type="number" step="0.1" value={newCable.r_c_mm} onChange={(e) => setNewCable({ ...newCable, r_c_mm: Number(e.target.value) })} className="w-1/3 rounded border border-slate-300 bg-yellow-50 px-1 py-1 text-right font-mono text-[11px]" />
                <input type="number" step="0.1" value={newCable.r_i_mm} onChange={(e) => setNewCable({ ...newCable, r_i_mm: Number(e.target.value) })} className="w-1/3 rounded border border-slate-300 bg-yellow-50 px-1 py-1 text-right font-mono text-[11px]" />
                <input type="number" step="0.5" value={newCable.d_outer_mm} onChange={(e) => setNewCable({ ...newCable, d_outer_mm: Number(e.target.value) })} className="w-1/3 rounded border border-slate-300 bg-yellow-50 px-1 py-1 text-right font-mono text-[11px]" />
              </div>
            </label>
            <label className="flex flex-col">
              <span className="text-[10px] font-semibold text-slate-600">Vỏ / S_vỏ (mm²)</span>
              <div className="mt-0.5 flex gap-1">
                <select value={newCable.sheath_material} onChange={(e) => setNewCable({ ...newCable, sheath_material: e.target.value })} className="w-1/2 rounded border border-slate-300 bg-yellow-50 px-1 py-1 text-xs font-semibold">
                  <option value="Cu">Cu</option>
                  <option value="Pb">Pb</option>
                  <option value="Al">Al</option>
                </select>
                <input type="number" step="5" value={newCable.sheath_section_mm2} onChange={(e) => setNewCable({ ...newCable, sheath_section_mm2: Number(e.target.value) })} className="w-1/2 rounded border border-slate-300 bg-yellow-50 px-1 py-1 text-right font-mono text-xs" />
              </div>
            </label>
          </div>
          <div className="flex flex-wrap items-center justify-end gap-2 pt-1">
            <button type="button" onClick={() => setShowAddCable(false)} className="rounded border border-slate-300 bg-white px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50">
              Hủy
            </button>
            <button type="button" disabled={savingCable} onClick={() => handleSubmitNewCable(false)} className="rounded bg-blue-600 px-3 py-1 text-xs font-bold text-white hover:bg-blue-700 disabled:opacity-50">
              {savingCable ? "Đang lưu..." : "Lưu vào Catalog"}
            </button>
            {onApplyCable && (
              <button type="button" disabled={savingCable} onClick={() => handleSubmitNewCable(true)} className="rounded bg-emerald-700 px-3 py-1 text-xs font-bold text-white hover:bg-emerald-800 disabled:opacity-50">
                {savingCable ? "Đang lưu..." : `Lưu & Áp dụng ngay vào ${wbId || "Sheet"}`}
              </button>
            )}
          </div>
        </div>
      )}

      {/* 4-Dimension Smart Filter Matrix */}
      <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 space-y-2 text-[11px]">
        {/* Row 1: Application + Voltage Class */}
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5">
          <div className="flex flex-wrap items-center gap-1">
            <span className="inline-flex items-center gap-1 font-bold text-slate-700 mr-1">
              <Filter className="w-3.5 h-3.5 text-blue-600" />
              Ứng dụng:
            </span>
            {(
              [
                { id: "all", label: "Tất cả" },
                { id: "submarine_cable", label: "Cáp ngầm biển" },
                { id: "onshore_cable", label: "Cáp ngầm bờ" },
                { id: "overhead_line", label: "ĐZ trên không (ACSR)" },
              ] as const
            ).map((btn) => (
              <button
                key={btn.id}
                type="button"
                onClick={() => setAppFilter(btn.id)}
                className={`rounded px-2 py-0.5 font-semibold transition ${
                  appFilter === btn.id
                    ? btn.id === "submarine_cable"
                      ? "bg-cyan-700 text-white"
                      : btn.id === "overhead_line"
                      ? "bg-amber-700 text-white"
                      : "bg-blue-700 text-white"
                    : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-100"
                }`}
              >
                {btn.label}
              </button>
            ))}
          </div>

          {appFilter !== "overhead_line" && (
            <div className="flex flex-wrap items-center gap-1">
              <span className="inline-flex items-center gap-1 font-bold text-slate-700 mr-1">
                <Zap className="w-3.5 h-3.5 text-amber-600" />
                Cấp ĐA:
              </span>
              {(
                [
                  { id: "ALL", label: "Tất cả" },
                  { id: "LV", label: "Hạ thế 0.6/1kV" },
                  { id: "MV", label: "Trung thế 22–35kV" },
                  { id: "HV", label: "Cao thế 66–220kV" },
                  { id: "EHV", label: "Siêu cao áp 500kV" },
                ] as const
              ).map((vc) => (
                <button
                  key={vc.id}
                  type="button"
                  onClick={() => setVClassFilter(vc.id)}
                  className={`rounded px-2 py-0.5 font-semibold transition ${
                    vClassFilter === vc.id
                      ? "bg-slate-900 text-white"
                      : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-100"
                  }`}
                >
                  {vc.label}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Row 2: Manufacturer + Screen Type + Search */}
        <div className="flex flex-wrap items-center gap-2">
          {appFilter !== "overhead_line" && (
            <>
              <label className="flex items-center gap-1 font-semibold text-slate-700">
                Hãng SX:
                <select
                  value={mfrFilter}
                  onChange={(e) => setMfrFilter(e.target.value)}
                  className="rounded border border-slate-300 bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-800"
                >
                  <option value="all">Tất cả hãng ({manufacturers.length})</option>
                  <option value="custom">★ Cáp tự thêm (Custom)</option>
                  {manufacturers.map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                </select>
              </label>

              <label className="flex items-center gap-1 font-semibold text-slate-700">
                Loại vỏ / màn chắn:
                <select
                  value={screenFilter}
                  onChange={(e) => setScreenFilter(e.target.value)}
                  className="rounded border border-slate-300 bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-800"
                >
                  <option value="all">Tất cả loại vỏ</option>
                  <option value="lead_sheath">Vỏ chì (Lead Sheath)</option>
                  <option value="copper_wire_screen">Màn chắn sợi đồng (CWS)</option>
                  <option value="corrugated_al_sheath">Vỏ nhôm gợn sóng (CAS)</option>
                  <option value="copper_tape_screen">Băng đồng (CTS)</option>
                  <option value="armoured_gsw">Có Giáp thép (GSW / Submarine)</option>
                  <option value="none">Hạ thế XLPE (0.6/1kV)</option>
                </select>
              </label>
            </>
          )}

          <div className="relative flex-1 min-w-[200px]">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Tìm mã cáp, tiết diện (300, 630, 1200...), LS VINA, ZTT, Lead, CWS..."
              className="w-full rounded border border-slate-300 bg-white pl-8 pr-2.5 py-0.5 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
        </div>
      </div>

      {/* EXCEL-STYLE CABLE TABLE */}
      {appFilter === "overhead_line" ? (
        <div className="overflow-x-auto rounded border border-slate-300">
          <table className="w-full text-[11px] border-collapse">
            <thead>
              <tr className="bg-amber-900 text-amber-50">
                <th className="border border-amber-800 px-2 py-1.5 text-left">Mã dây ACSR</th>
                <th className="border border-amber-800 px-2 py-1.5 text-right">Tiết diện S (mm²)</th>
                <th className="border border-amber-800 px-2 py-1.5 text-right">Đường kính d (mm)</th>
                <th className="border border-amber-800 px-2 py-1.5 text-right">R20 (Ω/km)</th>
                <th className="border border-amber-800 px-2 py-1.5 text-right">X (Ω/km)</th>
                <th className="border border-amber-800 px-2 py-1.5 text-right">C0 (μF/km)</th>
                <th className="border border-amber-800 px-2 py-1.5 text-right">UTS (daN)</th>
              </tr>
            </thead>
            <tbody>
              {filteredAcsr.map((a, idx) => (
                <tr key={String(a.id)} className={idx % 2 === 0 ? "bg-white" : "bg-amber-50/30"}>
                  <td className="border border-slate-200 px-2 py-1.5 font-semibold text-slate-900">{String(a.name)}</td>
                  <td className="border border-slate-200 px-2 py-1.5 text-right font-mono">{String(a.S_mm2)}</td>
                  <td className="border border-slate-200 px-2 py-1.5 text-right font-mono">{String(a.d_mm)}</td>
                  <td className="border border-slate-200 px-2 py-1.5 text-right font-mono">{String(a.R20_ohm_km)}</td>
                  <td className="border border-slate-200 px-2 py-1.5 text-right font-mono">{String(a.X_ohm_km)}</td>
                  <td className="border border-slate-200 px-2 py-1.5 text-right font-mono">{String(a.C_uF_km)}</td>
                  <td className="border border-slate-200 px-2 py-1.5 text-right font-mono">{String(a.UTS_daN)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="overflow-x-auto rounded border border-slate-300 max-h-[540px] overflow-y-auto">
          <table className="w-full text-[11px] border-collapse">
            <thead className="sticky top-0 z-10">
              <tr className="bg-slate-800 text-slate-100">
                <th className="border border-slate-700 px-2 py-1.5 text-left">Mã / Tên Cáp &amp; Cấu trúc</th>
                <th className="border border-slate-700 px-2 py-1.5 text-center">Hãng / Loại</th>
                <th className="border border-slate-700 px-2 py-1.5 text-center">Cấp ĐA</th>
                <th className="border border-slate-700 px-2 py-1.5 text-right">Tiết diện</th>
                <th className="border border-slate-700 px-2 py-1.5 text-left">Hình học (d_c / t_ins / Vỏ / OD)</th>
                <th className="border border-slate-700 px-2 py-1.5 text-right">R20 / R90 / X / C</th>
                <th className="border border-slate-700 px-2 py-1.5 text-right">Dòng tải I_cp (A)</th>
                <th className="border border-slate-700 px-2 py-1.5 text-right">I_sc 1s (kA)</th>
                <th className="border border-slate-700 px-2 py-1.5 text-center">Chọn dùng</th>
              </tr>
            </thead>
            <tbody>
              {filteredCables.map((c, idx) => {
                const isSub = Boolean(c.is_submarine);
                const isCust = Boolean(c.is_custom);
                const vc = String(c.voltage_class || "MV");
                const geo = (c.geometry && typeof c.geometry === "object" ? c.geometry : {}) as Record<string, unknown>;
                const amp = (c.ampacity_A && typeof c.ampacity_A === "object" ? c.ampacity_A : {}) as Record<string, unknown>;
                const scrLabel = SCREEN_LABELS[String(c.screen_type || "")] || String(c.sheath_material || "-");

                return (
                  <tr key={String(c.id)} className={idx % 2 === 0 ? "bg-white hover:bg-blue-50/50" : "bg-slate-50/60 hover:bg-blue-50/50"}>
                    <td className="border border-slate-200 px-2 py-1.5">
                      <div className="font-semibold text-slate-900 leading-tight">{String(c.name)}</div>
                      <div className="mt-0.5 flex flex-wrap items-center gap-1 text-[10px] text-slate-500 font-mono">
                        <span>{String(c.id)}</span>
                        <span>·</span>
                        <span>{scrLabel}</span>
                        {Number(c.armour_section_mm2 || 0) > 0 && (
                          <span className="rounded bg-cyan-100 px-1 text-cyan-800 font-sans font-bold">GSW</span>
                        )}
                        {isCust && (
                          <span className="rounded bg-emerald-100 px-1 text-emerald-800 font-sans font-bold">Custom</span>
                        )}
                      </div>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 text-center">
                      <div className="font-semibold text-slate-800">{String(c.manufacturer || "IEC")}</div>
                      <span
                        className={`mt-0.5 inline-flex items-center gap-0.5 rounded px-1.5 py-0.2 text-[10px] font-bold ${
                          isSub ? "bg-cyan-100 text-cyan-800" : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {isSub ? <Anchor className="w-2.5 h-2.5" /> : <Cable className="w-2.5 h-2.5" />}
                        {isSub ? "Biển" : "Bờ"}
                      </span>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 text-center">
                      <span className={`inline-block rounded border px-1.5 py-0.5 font-mono text-[10px] font-bold ${VCLASS_BADGE[vc] || VCLASS_BADGE.MV}`}>
                        {vc} · {String(c.Un_kV)} kV
                      </span>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 text-right font-mono font-bold text-slate-900">
                      {String(c.cores)}×{String(c.section_mm2)}
                      <div className="text-[10px] font-normal text-slate-500">{String(c.conductor_material)}</div>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 font-mono text-[10px] text-slate-700">
                      <div>d_c={String(geo.d_conductor_mm ?? (Number(c.r_c_mm || 0) * 2).toFixed(1))} · t_ins={String(geo.t_insulation_mm ?? "-")}</div>
                      <div>δ_vỏ={String(c.sheath_thickness_mm)} · OD={String(c.d_outer_mm)} mm</div>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 text-right font-mono text-[10px] text-slate-800">
                      <div>R20={String(c.R20_ohm_km)} · R90={String(c.R90_ohm_km)}</div>
                      <div className="text-slate-500">X={String(c.X_ohm_km)} · C={String(c.C_uF_km)}</div>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 text-right font-mono text-[10px]">
                      <div className="font-bold text-blue-900">{String(c.I_amp_A)} A</div>
                      <div className="text-slate-500">
                        {isSub
                          ? `Biển:${String(amp.seabed_3m_25C_07 ?? c.I_amp_A)} / Khí:${String(amp.air_40C ?? "-")}`
                          : `Ống:${String(amp.duct ?? "-")} / Khí:${String(amp.air_trefoil ?? "-")}`}
                      </div>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 text-right font-mono text-[10px] text-slate-700">
                      <div>Lõi: {String(c.I_sc_core_1s_kA ?? "-")}</div>
                      <div className="text-slate-500">Vỏ: {String(c.I_sc_screen_1s_kA ?? "-")}</div>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 text-center">
                      <div className="flex items-center justify-center gap-1">
                        {onApplyCable && (
                          <button
                            type="button"
                            onClick={() => onApplyCable(c)}
                            className="inline-flex items-center gap-0.5 rounded bg-blue-600 px-2 py-1 text-[10px] font-bold text-white hover:bg-blue-700 whitespace-nowrap"
                          >
                            <Check className="w-3 h-3" />
                            <span>Áp dụng</span>
                          </button>
                        )}
                        {isCust && onDeleteCustomCable && (
                          <button
                            type="button"
                            onClick={() => onDeleteCustomCable(String(c.id))}
                            title="Xóa mã cáp tự tạo"
                            className="rounded border border-rose-200 bg-rose-50 p-1 text-rose-600 hover:bg-rose-100"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
              {filteredCables.length === 0 && (
                <tr>
                  <td colSpan={9} className="py-8 text-center text-slate-400">
                    Không tìm thấy mã cáp phù hợp với bộ lọc hiện tại. Nhấn &quot;Xóa bộ lọc&quot; hoặc &quot;+ Thêm Cáp mới&quot;.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
