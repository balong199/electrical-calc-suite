"use client";

import React, { useEffect, useMemo, useState } from "react";
import {
  Anchor,
  BookOpen,
  Cable,
  Check,
  ChevronDown,
  ChevronUp,
  Database,
  Filter,
  Plus,
  Search,
  Trash2,
  Zap,
} from "lucide-react";
import { fetchDeratingFactors } from "@/lib/api";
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
  Un_kV: 110,
  cores: 1,
  is_submarine: false,
  conductor_material: "Cu",
  section_mm2: 630,
  r_c_mm: 15.1,
  r_i_mm: 30.3,
  d_outer_mm: 90.0,
  R20_ohm_km: 0.0283,
  X_ohm_km: 0.128,
  C_uF_km: 0.23,
  eps_r: 2.5,
  tan_d: 0.001,
  sheath_material: "Al",
  sheath_section_mm2: 240,
  sheath_r_mean_mm: 32.3,
  sheath_thickness_mm: 2.0,
  I_amp_A: 860,
  notes: "",
};

const SHEATH_CODE_META: Record<string, { label: string; short: string; badge: string }> = {
  CAS: {
    label: "CAS — Vỏ nhôm gợn sóng",
    short: "CAS",
    badge: "bg-sky-100 text-sky-900 border-sky-300",
  },
  SAS: {
    label: "SAS — Vỏ nhôm trơn",
    short: "SAS",
    badge: "bg-indigo-100 text-indigo-900 border-indigo-300",
  },
  LEAD: {
    label: "LEAD — Vỏ chì (Pb)",
    short: "LEAD",
    badge: "bg-slate-200 text-slate-900 border-slate-400",
  },
  CWS: {
    label: "CWS — Màn chắn sợi đồng",
    short: "CWS",
    badge: "bg-amber-100 text-amber-900 border-amber-300",
  },
  LEAD_SWA: {
    label: "LEAD_SWA — Biển Vỏ chì + Giáp thép",
    short: "LEAD+SWA",
    badge: "bg-cyan-100 text-cyan-900 border-cyan-400",
  },
  CWS_SWA: {
    label: "CWS_SWA — Biển Sợi đồng + Giáp thép",
    short: "CWS+SWA",
    badge: "bg-teal-100 text-teal-900 border-teal-400",
  },
  CTS_STA: {
    label: "CTS_STA — Băng đồng + Giáp băng thép",
    short: "CTS+STA",
    badge: "bg-emerald-100 text-emerald-900 border-emerald-300",
  },
  PVC: {
    label: "PVC — Hạ thế 0.6/1kV XLPE/PVC",
    short: "PVC",
    badge: "bg-stone-100 text-stone-800 border-stone-300",
  },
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
  const [envFilter, setEnvFilter] = useState<"all" | "onshore" | "submarine" | "overhead_line">("all");
  const [vClassFilter, setVClassFilter] = useState<"ALL" | "LV" | "MV" | "HV" | "EHV">("ALL");
  const [unFilter, setUnFilter] = useState<string>("all");
  const [sheathFilter, setSheathFilter] = useState<string>("all");
  const [mfrFilter, setMfrFilter] = useState<string>("all");
  const [areaFilter, setAreaFilter] = useState<string>("all");
  const [searchTerm, setSearchTerm] = useState("");

  const [showAddCable, setShowAddCable] = useState(false);
  const [showDerating, setShowDerating] = useState(false);
  const [deratingData, setDeratingData] = useState<Record<string, unknown> | null>(
    (catalog?.derating_factors as Record<string, unknown> | undefined) || null
  );
  const [newCable, setNewCable] = useState(DEFAULT_NEW_CABLE);
  const [savingCable, setSavingCable] = useState(false);
  const [cableErr, setCableErr] = useState<string | null>(null);

  useEffect(() => {
    if (catalog?.derating_factors && Object.keys(catalog.derating_factors).length > 0) {
      setDeratingData(catalog.derating_factors);
      return;
    }
    if (showDerating && !deratingData) {
      fetchDeratingFactors()
        .then((d) => setDeratingData(d))
        .catch(() => {});
    }
  }, [catalog?.derating_factors, showDerating, deratingData]);

  const allCables = useMemo(() => catalog?.cables || [], [catalog?.cables]);
  const allAcsr = useMemo(() => catalog?.acsr || [], [catalog?.acsr]);

  const manufacturers = useMemo(() => {
    const set = new Set<string>();
    for (const c of allCables) {
      if (c.manufacturer) set.add(String(c.manufacturer));
    }
    return Array.from(set).sort();
  }, [allCables]);

  const availableVoltages = useMemo(() => {
    const set = new Set<number>();
    for (const c of allCables) {
      const v = Number(c.Un_kV ?? c.u_n_kV ?? 0);
      if (v > 0) set.add(v);
    }
    return Array.from(set).sort((a, b) => a - b);
  }, [allCables]);

  const availableSheathCodes = useMemo(() => {
    const order = ["CAS", "SAS", "LEAD", "CWS", "LEAD_SWA", "CWS_SWA", "CTS_STA", "PVC"];
    const present = new Set<string>();
    for (const c of allCables) {
      const sc = String(c.sheath_code || "").toUpperCase();
      if (sc) present.add(sc);
    }
    const ordered = order.filter((k) => present.has(k));
    const extra = Array.from(present).filter((k) => !order.includes(k)).sort();
    return [...ordered, ...extra];
  }, [allCables]);

  const availableAreas = useMemo(() => {
    const set = new Set<number>();
    for (const c of allCables) {
      const a = Number(c.section_mm2 ?? c.area_mm2 ?? 0);
      if (a > 0) set.add(a);
    }
    return Array.from(set).sort((a, b) => a - b);
  }, [allCables]);

  const filteredCables = useMemo(() => {
    if (envFilter === "overhead_line") return [];
    const q = searchTerm.trim().toLowerCase();
    return allCables.filter((c) => {
      const env = String(c.environment || (c.is_submarine ? "submarine" : "onshore")).toLowerCase();
      if (envFilter !== "all" && env !== envFilter) return false;

      const vc = String(c.voltage_class || "MV").toUpperCase();
      if (vClassFilter !== "ALL" && vc !== vClassFilter) return false;

      if (unFilter !== "all") {
        const un = Number(c.Un_kV ?? c.u_n_kV ?? 0);
        if (Math.abs(un - Number(unFilter)) > 0.5) return false;
      }

      if (sheathFilter !== "all") {
        const sc = String(c.sheath_code || "").toUpperCase();
        if (sc !== sheathFilter) return false;
      }

      if (mfrFilter === "custom") {
        if (!c.is_custom) return false;
      } else if (mfrFilter !== "all") {
        if (!String(c.manufacturer || "").toLowerCase().includes(mfrFilter.toLowerCase())) return false;
      }

      if (areaFilter !== "all") {
        const a = Number(c.section_mm2 ?? c.area_mm2 ?? 0);
        if (Math.abs(a - Number(areaFilter)) > 0.5) return false;
      }

      if (q) {
        const hay = `${c.id ?? ""} ${c.name ?? ""} ${c.cable_type ?? ""} ${c.manufacturer ?? ""} ${c.series ?? ""} ${c.voltage_designation ?? ""} ${c.voltage_rating ?? ""} ${c.Un_kV ?? ""} ${c.section_mm2 ?? ""} ${c.sheath_code ?? ""} ${c.sheath_type_label ?? ""} ${c.environment ?? ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [allCables, envFilter, vClassFilter, unFilter, sheathFilter, mfrFilter, areaFilter, searchTerm]);

  const filteredAcsr = useMemo(() => {
    if (envFilter !== "overhead_line") return [];
    const q = searchTerm.trim().toLowerCase();
    return allAcsr.filter((a) => {
      if (!q) return true;
      return `${a.id ?? ""} ${a.name ?? ""} ${a.S_mm2 ?? ""}`.toLowerCase().includes(q);
    });
  }, [allAcsr, envFilter, searchTerm]);

  const handleSubmitNewCable = async (applyNow: boolean) => {
    if (!onAddCustomCable) return;
    if (!newCable.name.trim()) {
      setCableErr("Vui lòng nhập Tên mã cáp (ví dụ: LS VINA 110kV 1x630mm² Cu XLPE CAS).");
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
    setEnvFilter("all");
    setVClassFilter("ALL");
    setUnFilter("all");
    setSheathFilter("all");
    setMfrFilter("all");
    setAreaFilter("all");
    setSearchTerm("");
  };

  const applyQuickPreset = (preset: "lsvina_110_cas" | "ztt_sub" | "lscns_sub" | "ehv_500") => {
    resetFilters();
    if (preset === "lsvina_110_cas") {
      setEnvFilter("onshore");
      setUnFilter("110");
      setSheathFilter("CAS");
      setMfrFilter("LS VINA Cable & System");
    } else if (preset === "ztt_sub") {
      setEnvFilter("submarine");
      setMfrFilter("ZTT Submarine Cable");
    } else if (preset === "lscns_sub") {
      setEnvFilter("submarine");
      setMfrFilter("LS Cable & System");
    } else if (preset === "ehv_500") {
      setEnvFilter("onshore");
      setUnFilter("500");
    }
  };

  const airFactor = (deratingData?.ambient_air_temp_factor || {}) as Record<string, number>;
  const groundFactor = (deratingData?.ground_temp_factor || {}) as Record<string, number>;
  const soilFactor = (deratingData?.soil_thermal_resistivity_factor || {}) as Record<string, number>;
  const depthFactor = (deratingData?.depth_of_laying_factor || {}) as Record<string, number>;
  const pullTension = (deratingData?.max_pulling_tension_N_per_mm2 || {}) as Record<string, number>;

  return (
    <div className="p-3 space-y-2.5 bg-white">
      {/* Top Header Banner v4.0 */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-2 text-xs text-emerald-950">
        <div className="flex flex-wrap items-center gap-2">
          <Database className="w-4 h-4 text-emerald-700 shrink-0" />
          <span className="font-bold">
            Master Cable Catalog v4.0 (
            {envFilter === "overhead_line"
              ? `${filteredAcsr.length} dây ACSR`
              : `${filteredCables.length} / ${allCables.length} mã cáp`}
            )
          </span>
          <span className="text-[11px] text-emerald-800">
            LS VINA (66–220kV CAS/SAS/LEAD/CWS) · ZTT Submarine · LS Cable · ABB/NKT · Cadivi · IEC 60287/60949
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setShowDerating((v) => !v)}
            className="inline-flex items-center gap-1 rounded border border-blue-300 bg-blue-50 px-2 py-1 text-[11px] font-bold text-blue-900 hover:bg-blue-100"
          >
            <BookOpen className="w-3.5 h-3.5" />
            <span>Hệ số Hiệu chỉnh IEC 60287</span>
            {showDerating ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
          </button>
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
              <span>{showAddCable ? "Đóng form" : "+ Thêm Cáp mới"}</span>
            </button>
          )}
        </div>
      </div>

      {/* Collapsible IEC 60287 / LS VINA Derating & Mechanical Factors Reference Drawer */}
      {showDerating && (
        <div className="rounded-lg border border-blue-300 bg-blue-50/40 p-2.5 text-[11px] space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-bold text-blue-950">
              Bảng Hệ số Hiệu chỉnh Dòng tải IEC 60287 &amp; Cơ khí Lắp đặt ({String(deratingData?.source || "LS VINA / IEC 60287")})
            </span>
            <span className="text-[10px] text-slate-600 font-mono">
              ĐK chuẩn: Đất 25°C · Sâu 1.5m · ρ_T=1.0 K·m/W · Khí 40°C · LF=100%
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-2">
            <div className="rounded border border-blue-200 bg-white p-2">
              <div className="font-bold text-slate-800 mb-1">Nhiệt độ Đất (°C → k_g)</div>
              <div className="flex flex-wrap gap-1 font-mono text-[10px]">
                {Object.entries(groundFactor).map(([k, v]) => (
                  <span key={k} className="rounded bg-slate-100 px-1.5 py-0.5">
                    {k}°C: <b>{v}</b>
                  </span>
                ))}
              </div>
            </div>
            <div className="rounded border border-blue-200 bg-white p-2">
              <div className="font-bold text-slate-800 mb-1">Nhiệt trở suất Đất ρ_T (K·m/W → k_ρ)</div>
              <div className="flex flex-wrap gap-1 font-mono text-[10px]">
                {Object.entries(soilFactor).map(([k, v]) => (
                  <span key={k} className="rounded bg-amber-50 px-1.5 py-0.5">
                    {k}: <b>{v}</b>
                  </span>
                ))}
              </div>
            </div>
            <div className="rounded border border-blue-200 bg-white p-2">
              <div className="font-bold text-slate-800 mb-1">Nhiệt độ Không khí (°C → k_a)</div>
              <div className="flex flex-wrap gap-1 font-mono text-[10px]">
                {Object.entries(airFactor).map(([k, v]) => (
                  <span key={k} className="rounded bg-sky-50 px-1.5 py-0.5">
                    {k}°C: <b>{v}</b>
                  </span>
                ))}
              </div>
            </div>
            <div className="rounded border border-blue-200 bg-white p-2">
              <div className="font-bold text-slate-800 mb-1">Độ sâu chôn &amp; Lực kéo cho phép</div>
              <div className="flex flex-wrap gap-1 font-mono text-[10px] mb-1">
                {Object.entries(depthFactor).map(([k, v]) => (
                  <span key={k} className="rounded bg-emerald-50 px-1.5 py-0.5">
                    {k}: <b>{v}</b>
                  </span>
                ))}
              </div>
              <div className="text-[10px] text-slate-600 font-mono">
                Kéo đầu lõi: Cu={pullTension.pulling_eye_Cu ?? 70} / Al={pullTension.pulling_eye_Al ?? 50} N/mm² · Bán kính uốn min: 25D (lắp) / 20D (cố định)
              </div>
            </div>
          </div>
        </div>
      )}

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
                placeholder="vd: LS VINA 110kV 1x630mm² Cu XLPE CAS"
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
              <span className="text-[10px] font-semibold text-slate-600">Môi trường</span>
              <select
                value={newCable.is_submarine ? "sea" : "land"}
                onChange={(e) => setNewCable({ ...newCable, is_submarine: e.target.value === "sea" })}
                className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 text-xs font-semibold"
              >
                <option value="land">Cáp ngầm bờ (Onshore)</option>
                <option value="sea">Cáp ngầm biển (Submarine)</option>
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

      {/* 4-Level Smart Filter Matrix v4.0 */}
      <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 space-y-2 text-[11px]">
        {/* Row 1: Environment + Voltage Class + Quick Engineering Presets */}
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5">
          <div className="flex flex-wrap items-center gap-1">
            <span className="inline-flex items-center gap-1 font-bold text-slate-700 mr-1">
              <Filter className="w-3.5 h-3.5 text-blue-600" />
              Môi trường:
            </span>
            {(
              [
                { id: "all", label: "Tất cả" },
                { id: "onshore", label: "Cáp ngầm bờ" },
                { id: "submarine", label: "Cáp ngầm biển" },
                { id: "overhead_line", label: "ĐZ trên không (ACSR)" },
              ] as const
            ).map((btn) => (
              <button
                key={btn.id}
                type="button"
                onClick={() => setEnvFilter(btn.id)}
                className={`rounded px-2 py-0.5 font-semibold transition ${
                  envFilter === btn.id
                    ? btn.id === "submarine"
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

          {envFilter !== "overhead_line" && (
            <div className="flex flex-wrap items-center gap-1">
              <span className="inline-flex items-center gap-1 font-bold text-slate-700 mr-1">
                <Zap className="w-3.5 h-3.5 text-amber-600" />
                Cấp ĐA:
              </span>
              {(
                [
                  { id: "ALL", label: "Tất cả" },
                  { id: "LV", label: "LV (0.4kV)" },
                  { id: "MV", label: "MV (20–35kV)" },
                  { id: "HV", label: "HV (66–161kV)" },
                  { id: "EHV", label: "EHV (220–500kV)" },
                ] as const
              ).map((vc) => (
                <button
                  key={vc.id}
                  type="button"
                  onClick={() => {
                    setVClassFilter(vc.id);
                    setUnFilter("all");
                  }}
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

        {/* Row 2: Un kV + Sheath Code (CAS/SAS/LEAD/CWS/SWA) + Manufacturer + Area mm2 + Search */}
        <div className="flex flex-wrap items-center gap-2">
          {envFilter !== "overhead_line" && (
            <>
              <label className="flex items-center gap-1 font-semibold text-slate-700">
                Un:
                <select
                  aria-label="Lọc cấp điện áp Un (kV)"
                  value={unFilter}
                  onChange={(e) => setUnFilter(e.target.value)}
                  className="rounded border border-slate-300 bg-white px-2 py-0.5 text-[11px] font-mono font-bold text-slate-800"
                >
                  <option value="all">Mọi kV</option>
                  {availableVoltages.map((v) => (
                    <option key={v} value={String(v)}>
                      {v} kV
                    </option>
                  ))}
                </select>
              </label>

              <label className="flex items-center gap-1 font-semibold text-slate-700">
                Loại vỏ:
                <select
                  aria-label="Lọc loại vỏ kim loại"
                  value={sheathFilter}
                  onChange={(e) => setSheathFilter(e.target.value)}
                  className="rounded border border-slate-300 bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-800"
                >
                  <option value="all">Tất cả vỏ ({availableSheathCodes.length})</option>
                  {availableSheathCodes.map((sc) => (
                    <option key={sc} value={sc}>
                      {SHEATH_CODE_META[sc]?.label || sc}
                    </option>
                  ))}
                </select>
              </label>

              <label className="flex items-center gap-1 font-semibold text-slate-700">
                Hãng SX:
                <select
                  aria-label="Lọc hãng sản xuất"
                  value={mfrFilter}
                  onChange={(e) => setMfrFilter(e.target.value)}
                  className="rounded border border-slate-300 bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-800 max-w-[200px]"
                >
                  <option value="all">Tất cả hãng ({manufacturers.length})</option>
                  <option value="custom">★ Cáp tự thêm (Custom)</option>
                  {manufacturers.map((m) => (
                    <option key={m} value={m}>
                      {m}
                    </option>
                  ))}
                </select>
              </label>

              <label className="flex items-center gap-1 font-semibold text-slate-700">
                Tiết diện:
                <select
                  aria-label="Lọc tiết diện mm2"
                  value={areaFilter}
                  onChange={(e) => setAreaFilter(e.target.value)}
                  className="rounded border border-slate-300 bg-white px-2 py-0.5 text-[11px] font-mono font-semibold text-slate-800"
                >
                  <option value="all">Mọi mm²</option>
                  {availableAreas.map((a) => (
                    <option key={a} value={String(a)}>
                      {a} mm²
                    </option>
                  ))}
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
              placeholder="Tìm mã cáp (110kV, CAS, SAS, LEAD, CWS, ZTT, 630, 1200, 2500...)"
              className="w-full rounded border border-slate-300 bg-white pl-8 pr-2.5 py-0.5 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
        </div>

        {/* Row 3: Quick One-Click Engineering Filter Presets */}
        {envFilter !== "overhead_line" && (
          <div className="flex flex-wrap items-center gap-1.5 pt-0.5 border-t border-slate-200/80">
            <span className="text-[10px] font-bold text-slate-500">Lọc nhanh chuẩn thiết kế:</span>
            <button
              type="button"
              onClick={() => applyQuickPreset("lsvina_110_cas")}
              className="rounded border border-sky-300 bg-sky-50 px-2 py-0.5 text-[10px] font-bold text-sky-900 hover:bg-sky-100"
            >
              LS VINA 64/110(123)kV Vỏ nhôm CAS (11 size 240–2500mm²)
            </button>
            <button
              type="button"
              onClick={() => applyQuickPreset("ztt_sub")}
              className="rounded border border-cyan-300 bg-cyan-50 px-2 py-0.5 text-[10px] font-bold text-cyan-900 hover:bg-cyan-100"
            >
              ZTT Cáp ngầm biển (20–220kV)
            </button>
            <button
              type="button"
              onClick={() => applyQuickPreset("lscns_sub")}
              className="rounded border border-teal-300 bg-teal-50 px-2 py-0.5 text-[10px] font-bold text-teal-900 hover:bg-teal-100"
            >
              LS Cable Cáp biển 20/30kV
            </button>
            <button
              type="button"
              onClick={() => applyQuickPreset("ehv_500")}
              className="rounded border border-rose-300 bg-rose-50 px-2 py-0.5 text-[10px] font-bold text-rose-900 hover:bg-rose-100"
            >
              Siêu cao áp 500kV CAS (1000–2500mm²)
            </button>
          </div>
        )}
      </div>

      {/* EXCEL-STYLE CABLE TABLE */}
      {envFilter === "overhead_line" ? (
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
                <th className="border border-slate-700 px-2 py-1.5 text-left">Mã / Tên Cáp &amp; Loại vỏ</th>
                <th className="border border-slate-700 px-2 py-1.5 text-center">Hãng / Môi trường</th>
                <th className="border border-slate-700 px-2 py-1.5 text-center">Cấp ĐA (U0/U)</th>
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
                const isSub = Boolean(c.is_submarine) || String(c.environment) === "submarine";
                const isCust = Boolean(c.is_custom);
                const vc = String(c.voltage_class || "MV");
                const scode = String(c.sheath_code || "").toUpperCase();
                const scMeta = SHEATH_CODE_META[scode];
                const geo = (c.geometry && typeof c.geometry === "object" ? c.geometry : {}) as Record<string, unknown>;
                const amp = (c.ampacity_A && typeof c.ampacity_A === "object" ? c.ampacity_A : {}) as Record<string, unknown>;

                return (
                  <tr key={String(c.id)} className={idx % 2 === 0 ? "bg-white hover:bg-blue-50/50" : "bg-slate-50/60 hover:bg-blue-50/50"}>
                    <td className="border border-slate-200 px-2 py-1.5">
                      <div className="font-semibold text-slate-900 leading-tight">{String(c.name)}</div>
                      <div className="mt-0.5 flex flex-wrap items-center gap-1 text-[10px] text-slate-500 font-mono">
                        <span>{String(c.id)}</span>
                        {scode && (
                          <span className={`rounded border px-1 font-sans font-bold ${scMeta?.badge || "bg-slate-100 text-slate-700 border-slate-300"}`}>
                            {scMeta?.short || scode}
                          </span>
                        )}
                        {Number(c.armour_section_mm2 || 0) > 0 && (
                          <span className="rounded bg-cyan-100 px-1 text-cyan-800 font-sans font-bold">GSW/STA</span>
                        )}
                        {isCust && (
                          <span className="rounded bg-emerald-100 px-1 text-emerald-800 font-sans font-bold">Custom</span>
                        )}
                      </div>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 text-center">
                      <div className="font-semibold text-slate-800 leading-tight">{String(c.manufacturer || "IEC")}</div>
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
                      {Boolean(c.voltage_designation) && (
                        <div className="text-[9px] text-slate-500 font-mono mt-0.5">{String(c.voltage_designation)}</div>
                      )}
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 text-right font-mono font-bold text-slate-900">
                      {String(c.cores)}×{String(c.section_mm2)}
                      <div className="text-[10px] font-normal text-slate-500">
                        {String(c.conductor_material)} {c.conductor_shape ? `(${String(c.conductor_shape)})` : ""}
                      </div>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 font-mono text-[10px] text-slate-700">
                      <div>d_c={String(geo.d_conductor_mm ?? (Number(c.r_c_mm || 0) * 2).toFixed(1))} · t_ins={String(geo.t_insulation_mm ?? "-")}</div>
                      <div>
                        δ_vỏ={String(c.sheath_thickness_mm)} · OD={String(c.d_outer_mm)} mm
                        {Number(c.weight_kg_m || 0) > 0 ? ` · ${String(c.weight_kg_m)} kg/m` : ""}
                      </div>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 text-right font-mono text-[10px] text-slate-800">
                      <div>R20={String(c.R20_ohm_km)} · R90={String(c.R90_ohm_km)}</div>
                      <div className="text-slate-500">X={String(c.X_ohm_km)} · C={String(c.C_uF_km)}</div>
                    </td>
                    <td className="border border-slate-200 px-2 py-1.5 text-right font-mono text-[10px]">
                      <div className="font-bold text-blue-900">{String(c.I_amp_A)} A</div>
                      <div className="text-slate-500">
                        {isSub
                          ? `Biển:${String(amp.seabed_25C_07 ?? amp.seabed_3m_25C_07 ?? c.I_amp_A)} / Khí:${String(amp.air_40C ?? "-")}`
                          : `Ống:${String(amp.buried_in_duct ?? amp.duct ?? "-")} / Khí:${String(amp.air_trefoil ?? "-")}`}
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
