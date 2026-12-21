"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Database,
  Plus,
  Search,
  Sparkles,
  Trash2,
  XCircle,
} from "lucide-react";
import type { CatalogData, CustomSheetRow, ExcelCellModel, ExcelSheetModel } from "@/types/suite";

const COL_LETTERS = ["A", "B", "C", "D", "E", "F", "G", "H"];

/** Safely evaluates simple arithmetic formulas starting with "=" like "=1.15*420 + 10" */
function evalSimpleFormula(raw: string): string {
  const trimmed = raw.trim();
  if (!trimmed.startsWith("=")) return trimmed;
  const expr = trimmed.slice(1).trim();
  if (!/^[0-9+\-*/().\s]+$/.test(expr)) return trimmed;
  try {
    // eslint-disable-next-line no-new-func
    const val = Function(`"use strict"; return (${expr});`)();
    if (typeof val === "number" && Number.isFinite(val)) {
      return Number(val.toFixed(4)).toString();
    }
  } catch {
    // fallback to raw text
  }
  return trimmed;
}

interface ExcelGridSheetProps {
  sheet: ExcelSheetModel;
  selectedCellRef: string | null;
  onSelectCell: (cell: ExcelCellModel) => void;
  onEditInput: (fieldKey: string, value: unknown) => void;
  catalog?: CatalogData | null;
  onApplyCatalogCable?: (cable: Record<string, unknown>) => void;
  onAddCustomCable?: (cable: Record<string, unknown>, applyNow: boolean) => Promise<void>;
  onDeleteCustomCable?: (cableId: string) => Promise<void>;
  customRows?: CustomSheetRow[];
  onChangeCustomRows?: (rows: CustomSheetRow[]) => void;
}

const DEFAULT_NEW_CABLE = {
  name: "",
  manufacturer: "CADI-SUN / Custom",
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

export default function ExcelGridSheet({
  sheet,
  selectedCellRef,
  onSelectCell,
  onEditInput,
  catalog,
  onApplyCatalogCable,
  onAddCustomCable,
  onDeleteCustomCable,
  customRows = [],
  onChangeCustomRows,
}: ExcelGridSheetProps) {
  const [showAddCable, setShowAddCable] = useState(false);
  const [newCable, setNewCable] = useState(DEFAULT_NEW_CABLE);
  const [savingCable, setSavingCable] = useState(false);
  const [cableErr, setCableErr] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [catFilter, setCatFilter] = useState<"all" | "land" | "sea" | "custom">("all");

  if (sheet.sheet_kind === "catalog") {
    const allCables = catalog?.cables || [];
    const filtered = allCables.filter((c) => {
      if (catFilter === "land" && Boolean(c.is_submarine)) return false;
      if (catFilter === "sea" && !Boolean(c.is_submarine)) return false;
      if (catFilter === "custom" && !Boolean(c.is_custom)) return false;
      if (searchTerm.trim()) {
        const q = searchTerm.toLowerCase();
        const hay = `${c.name ?? ""} ${c.manufacturer ?? ""} ${c.Un_kV ?? ""} ${c.section_mm2 ?? ""} ${c.sheath_material ?? ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const handleSubmitNewCable = async (applyNow: boolean) => {
      if (!onAddCustomCable) return;
      if (!newCable.name.trim()) {
        setCableErr("Vui lòng nhập Tên mã cáp (ví dụ: LS VINA 66kV 3x500mm² Cu Submarine).");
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

    return (
      <div className="p-3 space-y-3">
        {/* Top Catalog Toolbar */}
        <div className="flex flex-wrap items-center justify-between gap-2 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2 text-xs text-emerald-900">
          <div className="flex items-center gap-1.5 font-semibold">
            <Database className="w-4 h-4 text-emerald-700" />
            <span>
              Catalog Cáp Hợp nhất ({filtered.length}/{allCables.length} mã — Đã gồm Catalog PDF &amp; Cáp tự thêm)
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {onAddCustomCable && (
              <button
                type="button"
                onClick={() => setShowAddCable((v) => !v)}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-bold shadow-sm"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>{showAddCable ? "Đóng form Thêm cáp" : "+ Thêm Cáp mới (Add Cable)"}</span>
              </button>
            )}
          </div>
        </div>

        {/* Inline Add New Cable Form */}
        {showAddCable && onAddCustomCable && (
          <div className="rounded-lg border-2 border-emerald-500 bg-emerald-50/40 p-3 space-y-2.5 text-xs">
            <div className="flex items-center justify-between">
              <div className="font-bold text-emerald-950">
                Nhập Thông số Mã Cáp Mới (Lưu vĩnh viễn vào Catalog chung cho WB01–WB07)
              </div>
              <span className="text-[10px] text-slate-500">Hỗ trợ đầy đủ Cáp ngầm đất &amp; Cáp ngầm biển (Submarine)</span>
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
                  placeholder="vd: Prysmian 66kV 3x500mm² Cu XLPE Submarine"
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
                  <option value="land">Cáp ngầm đất</option>
                  <option value="sea">Cáp ngầm biển (Submarine)</option>
                </select>
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">Điện áp Un (kV)</span>
                <input
                  type="number"
                  step="any"
                  value={newCable.Un_kV}
                  onChange={(e) => setNewCable({ ...newCable, Un_kV: Number(e.target.value) })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 font-mono text-right"
                />
              </label>

              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">Số lõi (1 / 3)</span>
                <input
                  type="number"
                  min={1}
                  max={4}
                  value={newCable.cores}
                  onChange={(e) => setNewCable({ ...newCable, cores: Number(e.target.value) })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 font-mono text-right"
                />
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">Vật liệu ruột</span>
                <select
                  value={newCable.conductor_material}
                  onChange={(e) => setNewCable({ ...newCable, conductor_material: e.target.value })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 text-xs font-semibold"
                >
                  <option value="Cu">Đồng (Cu)</option>
                  <option value="Al">Nhôm (Al)</option>
                </select>
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">Tiết diện S (mm²)</span>
                <input
                  type="number"
                  step="any"
                  value={newCable.section_mm2}
                  onChange={(e) => setNewCable({ ...newCable, section_mm2: Number(e.target.value) })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 font-mono text-right"
                />
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">R20 (Ω/km)</span>
                <input
                  type="number"
                  step="0.0001"
                  value={newCable.R20_ohm_km}
                  onChange={(e) => setNewCable({ ...newCable, R20_ohm_km: Number(e.target.value) })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 font-mono text-right"
                />
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">Cảm kháng X (Ω/km)</span>
                <input
                  type="number"
                  step="0.001"
                  value={newCable.X_ohm_km}
                  onChange={(e) => setNewCable({ ...newCable, X_ohm_km: Number(e.target.value) })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 font-mono text-right"
                />
              </label>

              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">Điện dung C (μF/km)</span>
                <input
                  type="number"
                  step="0.001"
                  value={newCable.C_uF_km}
                  onChange={(e) => setNewCable({ ...newCable, C_uF_km: Number(e.target.value) })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 font-mono text-right"
                />
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">Dòng tải I_amp (A)</span>
                <input
                  type="number"
                  step="1"
                  value={newCable.I_amp_A}
                  onChange={(e) => setNewCable({ ...newCable, I_amp_A: Number(e.target.value) })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 font-mono text-right"
                />
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">r_c / r_i (mm)</span>
                <div className="mt-0.5 flex gap-1">
                  <input
                    type="number"
                    step="0.1"
                    title="Bán kính ruột r_c (mm)"
                    value={newCable.r_c_mm}
                    onChange={(e) => setNewCable({ ...newCable, r_c_mm: Number(e.target.value) })}
                    className="w-1/2 rounded border border-slate-300 bg-yellow-50 px-1 py-1 font-mono text-right"
                  />
                  <input
                    type="number"
                    step="0.1"
                    title="Bán kính ngoài XLPE r_i (mm)"
                    value={newCable.r_i_mm}
                    onChange={(e) => setNewCable({ ...newCable, r_i_mm: Number(e.target.value) })}
                    className="w-1/2 rounded border border-slate-300 bg-yellow-50 px-1 py-1 font-mono text-right"
                  />
                </div>
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">Đường kính ngoài D_e (mm)</span>
                <input
                  type="number"
                  step="0.5"
                  value={newCable.d_outer_mm}
                  onChange={(e) => setNewCable({ ...newCable, d_outer_mm: Number(e.target.value) })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 font-mono text-right"
                />
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">ε_r / tanδ</span>
                <div className="mt-0.5 flex gap-1">
                  <input
                    type="number"
                    step="0.1"
                    title="Hằng số điện môi ε_r"
                    value={newCable.eps_r}
                    onChange={(e) => setNewCable({ ...newCable, eps_r: Number(e.target.value) })}
                    className="w-1/2 rounded border border-slate-300 bg-yellow-50 px-1 py-1 font-mono text-right"
                  />
                  <input
                    type="number"
                    step="0.0001"
                    title="Góc tổn thất điện môi tanδ"
                    value={newCable.tan_d}
                    onChange={(e) => setNewCable({ ...newCable, tan_d: Number(e.target.value) })}
                    className="w-1/2 rounded border border-slate-300 bg-yellow-50 px-1 py-1 font-mono text-right"
                  />
                </div>
              </label>

              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">Vật liệu Màn chắn/Vỏ</span>
                <select
                  value={newCable.sheath_material}
                  onChange={(e) => setNewCable({ ...newCable, sheath_material: e.target.value })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 text-xs font-semibold"
                >
                  <option value="Cu">Đồng (Cu)</option>
                  <option value="Al">Nhôm (Al)</option>
                  <option value="Pb">Chì (Pb)</option>
                  <option value="Steel">Thép (Steel)</option>
                </select>
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">S_màn chắn (mm²)</span>
                <input
                  type="number"
                  step="1"
                  value={newCable.sheath_section_mm2}
                  onChange={(e) => setNewCable({ ...newCable, sheath_section_mm2: Number(e.target.value) })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 font-mono text-right"
                />
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">r_màn chắn (mm)</span>
                <input
                  type="number"
                  step="0.1"
                  value={newCable.sheath_r_mean_mm}
                  onChange={(e) => setNewCable({ ...newCable, sheath_r_mean_mm: Number(e.target.value) })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 font-mono text-right"
                />
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">Chiều dày vỏ δ (mm)</span>
                <input
                  type="number"
                  step="0.1"
                  value={newCable.sheath_thickness_mm}
                  onChange={(e) => setNewCable({ ...newCable, sheath_thickness_mm: Number(e.target.value) })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 font-mono text-right"
                />
              </label>
              <label className="flex flex-col">
                <span className="text-[10px] font-semibold text-slate-600">Ghi chú thêm</span>
                <input
                  type="text"
                  placeholder="vd: Giáp thép SWA..."
                  value={newCable.notes}
                  onChange={(e) => setNewCable({ ...newCable, notes: e.target.value })}
                  className="mt-0.5 rounded border border-slate-300 bg-yellow-50 px-2 py-1 text-xs"
                />
              </label>
            </div>

            <div className="flex flex-wrap items-center justify-end gap-2 pt-1">
              <button
                type="button"
                disabled={savingCable}
                onClick={() => handleSubmitNewCable(false)}
                className="px-3 py-1.5 rounded border border-emerald-600 bg-white text-emerald-800 font-bold hover:bg-emerald-50 disabled:opacity-50"
              >
                Lưu vào Catalog
              </button>
              <button
                type="button"
                disabled={savingCable}
                onClick={() => handleSubmitNewCable(true)}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded bg-blue-600 hover:bg-blue-700 text-white font-bold shadow-sm disabled:opacity-50"
              >
                <Sparkles className="w-3.5 h-3.5" />
                {savingCable ? "Đang lưu..." : "Lưu & Áp dụng ngay vào WB"}
              </button>
            </div>
          </div>
        )}

        {/* Search & Filter Row */}
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="relative flex-1 min-w-[200px] max-w-sm">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
            <input
              type="text"
              placeholder="Tìm tên cáp, hãng, cấp áp (vd: 66kV, Pb, ZTT)..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-8 pr-2.5 py-1.5 rounded border border-slate-300 bg-white text-xs focus:outline-none focus:border-blue-500"
            />
          </div>
          <div className="flex items-center gap-1">
            {(
              [
                ["all", "Tất cả"],
                ["land", "Cáp ngầm đất"],
                ["sea", "Cáp ngầm biển"],
                ["custom", "Cáp tôi thêm"],
              ] as const
            ).map(([k, lbl]) => (
              <button
                key={k}
                type="button"
                onClick={() => setCatFilter(k)}
                className={`px-2.5 py-1 rounded text-[11px] font-semibold border transition ${
                  catFilter === k
                    ? "bg-slate-900 text-white border-slate-900"
                    : "bg-white text-slate-600 border-slate-300 hover:bg-slate-50"
                }`}
              >
                {lbl}
              </button>
            ))}
          </div>
        </div>

        {/* Catalog Table */}
        <div className="overflow-x-auto border border-slate-300 bg-white">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="bg-slate-200 text-slate-700 border-b border-slate-300">
                <th className="border-r border-slate-300 px-2 py-1.5 text-center w-8">#</th>
                <th className="border-r border-slate-300 px-2.5 py-1.5 text-left">Tên cáp / Hãng NSX</th>
                <th className="border-r border-slate-300 px-2 py-1.5 text-center">Loại</th>
                <th className="border-r border-slate-300 px-2 py-1.5 text-right">Un (kV)</th>
                <th className="border-r border-slate-300 px-2 py-1.5 text-right">S (mm²)</th>
                <th className="border-r border-slate-300 px-2 py-1.5 text-left">Màn chắn/Vỏ</th>
                <th className="border-r border-slate-300 px-2 py-1.5 text-right">R20 (Ω/km)</th>
                <th className="border-r border-slate-300 px-2 py-1.5 text-right">C (μF/km)</th>
                <th className="border-r border-slate-300 px-2 py-1.5 text-right">I_amp (A)</th>
                <th className="px-2 py-1.5 text-center">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((c, idx) => (
                <tr key={String(c.id)} className="border-b border-slate-200 hover:bg-blue-50/60">
                  <td className="border-r border-slate-200 bg-slate-100 text-center text-[11px] text-slate-500 font-mono">
                    {idx + 1}
                  </td>
                  <td className="border-r border-slate-200 px-2.5 py-1.5 font-medium text-slate-800">
                    <div>{String(c.name)}</div>
                    {Boolean(c.is_custom) && (
                      <span className="inline-block mt-0.5 px-1.5 py-0.2 rounded bg-emerald-100 text-emerald-800 text-[9.5px] font-bold">
                        Cáp tự thêm
                      </span>
                    )}
                  </td>
                  <td className="border-r border-slate-200 px-2 py-1 text-center">
                    <span
                      className={`inline-block px-1.5 py-0.5 rounded text-[10px] font-bold ${
                        Boolean(c.is_submarine)
                          ? "bg-cyan-100 text-cyan-800"
                          : "bg-slate-100 text-slate-700"
                      }`}
                    >
                      {Boolean(c.is_submarine) ? "BIỂN" : "ĐẤT"}
                    </span>
                  </td>
                  <td className="border-r border-slate-200 px-2 py-1.5 text-right font-mono">{String(c.Un_kV)}</td>
                  <td className="border-r border-slate-200 px-2 py-1.5 text-right font-mono">
                    {String(c.section_mm2)} {String(c.conductor_material ?? "")}
                  </td>
                  <td className="border-r border-slate-200 px-2 py-1.5 font-mono text-[11px] text-slate-600">
                    {String(c.sheath_material ?? "-")} {String(c.sheath_section_mm2 ?? "")}mm²
                  </td>
                  <td className="border-r border-slate-200 px-2 py-1.5 text-right font-mono">{String(c.R20_ohm_km)}</td>
                  <td className="border-r border-slate-200 px-2 py-1.5 text-right font-mono">{String(c.C_uF_km)}</td>
                  <td className="border-r border-slate-200 px-2 py-1.5 text-right font-mono font-semibold text-blue-700">
                    {String(c.I_amp_A)}
                  </td>
                  <td className="px-2 py-1 text-center whitespace-nowrap">
                    {onApplyCatalogCable && (
                      <button
                        type="button"
                        onClick={() => onApplyCatalogCable(c)}
                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-blue-600 text-white text-[11px] font-semibold hover:bg-blue-700"
                      >
                        <Sparkles className="w-3 h-3" />
                        Chọn
                      </button>
                    )}
                    {Boolean(c.is_custom) && onDeleteCustomCable && (
                      <button
                        type="button"
                        onClick={() => onDeleteCustomCable(String(c.id))}
                        className="ml-1 inline-flex items-center p-1 rounded text-rose-600 hover:bg-rose-50"
                        title="Xóa mã cáp tự thêm"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  const colCount = Math.max(sheet.columns.length, 6);

  const handleAddCustomRow = () => {
    if (!onChangeCustomRows) return;
    const next: CustomSheetRow = {
      id: `crow_${Date.now()}`,
      symbol: `K_${customRows.length + 1}`,
      label: "Thông số / Hạng mục kiểm tra bổ sung",
      value: "=1.0 * 100",
      unit: "-",
      note: "Kỹ sư tự bổ sung",
      status: "PASS",
    };
    onChangeCustomRows([...customRows, next]);
  };

  const handleEditCustomRow = (id: string, key: keyof CustomSheetRow, val: string) => {
    if (!onChangeCustomRows) return;
    onChangeCustomRows(customRows.map((r) => (r.id === id ? { ...r, [key]: val } : r)));
  };

  const handleDeleteCustomRow = (id: string) => {
    if (!onChangeCustomRows) return;
    onChangeCustomRows(customRows.filter((r) => r.id !== id));
  };

  return (
    <div className="overflow-x-auto bg-white select-none">
      {sheet.subtitle && (
        <div className="px-3 py-1.5 bg-slate-100 border-b border-slate-300 text-[11px] text-slate-600 flex flex-wrap items-center justify-between gap-2">
          <span>{sheet.subtitle}</span>
          <span className="flex items-center gap-3 text-[10px]">
            <span className="inline-flex items-center gap-1">
              <span className="w-3 h-3 rounded-sm bg-yellow-100 border border-yellow-400 inline-block" /> Ô nhập trực tiếp
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-3 h-3 rounded-sm bg-white border border-slate-300 inline-block" /> Ô công thức tự tính (Click xem fx)
            </span>
            {onChangeCustomRows && (
              <button
                type="button"
                onClick={handleAddCustomRow}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-700 hover:bg-emerald-800 text-white font-bold text-[10px]"
                title="Thêm dòng thông số hoặc công thức tùy chỉnh (=a*b+c) vào bảng tính"
              >
                <Plus className="w-3 h-3" />
                Thêm thông số tùy chỉnh
              </button>
            )}
          </span>
        </div>
      )}

      <table className="w-full text-xs border-collapse font-sans">
        <thead>
          <tr className="bg-slate-200/90 text-slate-600 border-b border-slate-300">
            <th className="w-9 border-r border-slate-300 bg-slate-300/70 text-center text-[10px] font-mono py-1">
              ◢
            </th>
            {Array.from({ length: colCount }).map((_, idx) => (
              <th
                key={idx}
                className="border-r border-slate-300 text-center text-[10px] font-mono font-bold py-1 tracking-wider"
              >
                {COL_LETTERS[idx] || idx + 1}
              </th>
            ))}
          </tr>
          <tr className="bg-slate-800 text-white border-b border-slate-400">
            <th className="border-r border-slate-600 bg-slate-700 text-center text-[10px] font-mono py-1.5">
              1
            </th>
            {sheet.columns.map((col, idx) => (
              <th
                key={idx}
                className="border-r border-slate-600 px-2.5 py-1.5 text-left font-semibold text-[11px] whitespace-nowrap"
              >
                {col}
              </th>
            ))}
          </tr>
        </thead>

        <tbody>
          {sheet.rows.map((row, rIdx) => (
            <tr
              key={row.row_id}
              className={`border-b border-slate-200 ${
                row.is_group
                  ? "bg-blue-950/90 text-white font-bold"
                  : row.is_total
                  ? "bg-emerald-50/70 font-semibold"
                  : rIdx % 2 === 0
                  ? "bg-white"
                  : "bg-slate-50/40"
              }`}
            >
              <td className="border-r border-slate-300 bg-slate-100 text-slate-500 text-center font-mono text-[10px] py-1">
                {row.row_num + 1}
              </td>

              {row.cells.map((cell) => {
                const isSelected = selectedCellRef === cell.ref;

                if (cell.cell_type === "group_header") {
                  return (
                    <td
                      key={cell.ref}
                      colSpan={cell.col_span || colCount}
                      className="px-3 py-1.5 text-[11px] font-bold tracking-wide uppercase text-blue-100"
                    >
                      {String(cell.value ?? "")}
                    </td>
                  );
                }

                if (cell.cell_type === "input" && cell.field_key) {
                  return (
                    <td
                      key={cell.ref}
                      onClick={() => onSelectCell(cell)}
                      className={`border-r border-slate-300 p-0 bg-yellow-100/90 ${
                        isSelected ? "ring-2 ring-inset ring-emerald-600 z-10" : ""
                      }`}
                    >
                      {cell.input_kind === "select" && cell.options ? (
                        <select
                          aria-label={cell.field_key}
                          value={String(cell.value ?? "")}
                          onChange={(e) => onEditInput(cell.field_key!, e.target.value)}
                          className="w-full h-full px-2 py-1.5 bg-transparent text-blue-900 font-semibold text-xs focus:outline-none cursor-pointer"
                        >
                          {cell.options.map((opt) => (
                            <option key={String(opt.value)} value={String(opt.value)}>
                              {opt.label}
                            </option>
                          ))}
                        </select>
                      ) : (
                        <input
                          aria-label={cell.field_key}
                          type={cell.input_kind === "text" ? "text" : "number"}
                          step="any"
                          value={cell.value !== undefined && cell.value !== null ? String(cell.value) : ""}
                          onFocus={() => onSelectCell(cell)}
                          onChange={(e) => {
                            if (cell.input_kind === "text") {
                              onEditInput(cell.field_key!, e.target.value);
                            } else {
                              const parsed = parseFloat(e.target.value);
                              if (!Number.isNaN(parsed)) {
                                onEditInput(cell.field_key!, parsed);
                              }
                            }
                          }}
                          className="w-full px-2.5 py-1.5 bg-transparent text-blue-900 font-mono font-bold text-right text-xs focus:outline-none focus:bg-yellow-50"
                        />
                      )}
                    </td>
                  );
                }

                if (cell.cell_type === "status") {
                  const st = cell.status || "PASS";
                  return (
                    <td
                      key={cell.ref}
                      onClick={() => onSelectCell(cell)}
                      className={`border-r border-slate-200 px-2 py-1 text-center cursor-pointer ${
                        isSelected ? "ring-2 ring-inset ring-emerald-600" : ""
                      }`}
                    >
                      <span
                        className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold ${
                          st === "PASS"
                            ? "bg-emerald-100 text-emerald-800 border border-emerald-300"
                            : st === "WARN"
                            ? "bg-amber-100 text-amber-800 border border-amber-300"
                            : "bg-rose-100 text-rose-800 border border-rose-300"
                        }`}
                      >
                        {st === "PASS" && <CheckCircle2 className="w-3 h-3" />}
                        {st === "WARN" && <AlertTriangle className="w-3 h-3" />}
                        {st === "FAIL" && <XCircle className="w-3 h-3" />}
                        {st}
                      </span>
                    </td>
                  );
                }

                if (cell.cell_type === "formula") {
                  return (
                    <td
                      key={cell.ref}
                      onClick={() => onSelectCell(cell)}
                      className={`border-r border-slate-200 px-2.5 py-1.5 text-right font-mono cursor-pointer ${
                        cell.formula_latex ? "text-blue-900 font-semibold" : "text-slate-800"
                      } ${isSelected ? "ring-2 ring-inset ring-emerald-600 bg-emerald-50/40" : ""}`}
                      title={cell.formula_latex ? "Nhấn để xem công thức trên thanh fx" : undefined}
                    >
                      {String(cell.value ?? "-")}
                    </td>
                  );
                }

                return (
                  <td
                    key={cell.ref}
                    onClick={() => onSelectCell(cell)}
                    className={`border-r border-slate-200 px-2.5 py-1.5 text-slate-800 cursor-pointer ${
                      isSelected ? "ring-2 ring-inset ring-emerald-600 bg-emerald-50/40" : ""
                    }`}
                  >
                    {String(cell.value ?? "")}
                  </td>
                );
              })}
            </tr>
          ))}

          {/* User-Added Custom Engineering Rows (Persisted per Workbook) */}
          {customRows.length > 0 && (
            <>
              <tr className="bg-emerald-900 text-emerald-50 font-bold border-b border-emerald-800">
                <td className="border-r border-emerald-700 bg-emerald-950 text-center font-mono text-[10px] py-1">★</td>
                <td colSpan={colCount} className="px-3 py-1 text-[11px] uppercase tracking-wide">
                  THÔNG SỐ &amp; HẠNG MỤC KIỂM TRA BỔ SUNG (KỸ SƯ TỰ NHẬP — HỖ TRỢ CÔNG THỨC =a*b+c)
                </td>
              </tr>
              {customRows.map((cr, idx) => {
                const rowNo = sheet.rows.length + idx + 2;
                const evaluated = evalSimpleFormula(cr.value);
                return (
                  <tr key={cr.id} className="border-b border-emerald-200 bg-emerald-50/30">
                    <td className="border-r border-slate-300 bg-emerald-100/70 text-emerald-800 text-center font-mono text-[10px] py-1">
                      {rowNo}
                    </td>
                    <td className="border-r border-slate-300 p-0 bg-yellow-50">
                      <input
                        type="text"
                        value={cr.symbol}
                        onChange={(e) => handleEditCustomRow(cr.id, "symbol", e.target.value)}
                        className="w-full px-2 py-1 bg-transparent font-mono font-bold text-slate-800 text-xs focus:outline-none"
                      />
                    </td>
                    <td className="border-r border-slate-300 p-0 bg-yellow-50">
                      <input
                        type="text"
                        value={cr.label}
                        onChange={(e) => handleEditCustomRow(cr.id, "label", e.target.value)}
                        className="w-full px-2 py-1 bg-transparent text-slate-800 text-xs focus:outline-none"
                      />
                    </td>
                    <td className="border-r border-slate-300 p-0 bg-yellow-100/80">
                      <div className="flex items-center">
                        <input
                          type="text"
                          value={cr.value}
                          onFocus={() =>
                            onSelectCell({
                              ref: `C${rowNo}`,
                              value: evaluated,
                              unit: cr.unit,
                              cell_type: "formula",
                              col_span: 1,
                              substituted_latex: cr.value.startsWith("=") ? `Công thức: ${cr.value} ⇒ ${evaluated}` : cr.note,
                            })
                          }
                          onChange={(e) => handleEditCustomRow(cr.id, "value", e.target.value)}
                          className="w-full px-2 py-1 bg-transparent font-mono font-bold text-right text-blue-900 text-xs focus:outline-none"
                          title="Nhập số hoặc công thức bắt đầu bằng = (vd: =1.15*420)"
                        />
                        {cr.value.trim().startsWith("=") && (
                          <span className="pr-1.5 font-mono text-[10px] font-bold text-emerald-700 shrink-0">
                            ={evaluated}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="border-r border-slate-300 p-0 bg-yellow-50">
                      <input
                        type="text"
                        value={cr.unit}
                        onChange={(e) => handleEditCustomRow(cr.id, "unit", e.target.value)}
                        className="w-full px-2 py-1 bg-transparent text-center font-mono text-xs text-slate-700 focus:outline-none"
                      />
                    </td>
                    <td className="border-r border-slate-300 p-0 bg-yellow-50">
                      <input
                        type="text"
                        value={cr.note}
                        onChange={(e) => handleEditCustomRow(cr.id, "note", e.target.value)}
                        className="w-full px-2 py-1 bg-transparent text-xs text-slate-700 focus:outline-none"
                      />
                    </td>
                    <td className="border-r border-slate-200 px-1 py-0.5 text-center whitespace-nowrap">
                      <select
                        value={cr.status}
                        onChange={(e) => handleEditCustomRow(cr.id, "status", e.target.value)}
                        className={`rounded px-1 py-0.5 text-[10px] font-bold border ${
                          cr.status === "PASS"
                            ? "bg-emerald-100 text-emerald-800 border-emerald-300"
                            : cr.status === "WARN"
                            ? "bg-amber-100 text-amber-800 border-amber-300"
                            : "bg-rose-100 text-rose-800 border-rose-300"
                        }`}
                      >
                        <option value="PASS">PASS</option>
                        <option value="WARN">WARN</option>
                        <option value="FAIL">FAIL</option>
                      </select>
                      <button
                        type="button"
                        onClick={() => handleDeleteCustomRow(cr.id)}
                        className="ml-1 text-rose-600 hover:bg-rose-50 rounded p-0.5"
                        title="Xóa dòng bổ sung"
                      >
                        <Trash2 className="w-3 h-3 inline" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </>
          )}
        </tbody>
      </table>
    </div>
  );
}
