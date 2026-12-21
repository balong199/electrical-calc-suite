"use client";

import React, { useState } from "react";
import { Cable, CheckCircle2, Database, RefreshCw, Sparkles, X } from "lucide-react";
import {
  DEFAULT_MASTER_CABLE,
  type MasterCableSpec,
} from "@/types/suite";
import { useHomeCenter } from "@/context/HomeCenterContext";

interface MasterCableModalProps {
  open: boolean;
  onClose: () => void;
  onApplied?: () => void;
}

export default function MasterCableModal({ open, onClose, onApplied }: MasterCableModalProps) {
  const { state, catalog, applyMasterCable } = useHomeCenter();
  const [draft, setDraft] = useState<MasterCableSpec>(
    state.master_cable || DEFAULT_MASTER_CABLE
  );
  const [syncing, setSyncing] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  if (!open) return null;

  const setNum = (k: keyof MasterCableSpec, raw: string) => {
    const n = parseFloat(raw);
    if (!Number.isNaN(n)) {
      setDraft((prev) => ({ ...prev, [k]: n }));
    }
  };

  const handlePickCatalog = (cableId: string) => {
    const item = catalog?.cables.find((c) => String(c.id) === cableId);
    if (!item) return;
    const isSub = Boolean(item.is_submarine);
    const next: MasterCableSpec = {
      ...draft,
      cable_name: String(item.name || draft.cable_name),
      manufacturer: String(item.manufacturer || draft.manufacturer),
      Un_kV: Number(item.Un_kV ?? draft.Un_kV),
      cores: Number(item.cores ?? draft.cores),
      is_submarine: isSub,
      conductor_material: (item.conductor_material === "Al" ? "Al" : "Cu"),
      section_mm2: Number(item.section_mm2 ?? draft.section_mm2),
      r_c_mm: Number(item.r_c_mm ?? draft.r_c_mm),
      r_i_mm: Number(item.r_i_mm ?? draft.r_i_mm),
      r_screen_mm: Number(item.sheath_r_mean_mm ?? draft.r_screen_mm),
      d_outer_mm: Number(item.d_outer_mm ?? draft.d_outer_mm),
      R20_ohm_km: Number(item.R20_ohm_km ?? draft.R20_ohm_km),
      X_ohm_km: Number(item.X_ohm_km ?? draft.X_ohm_km),
      C_uF_km: Number(item.C_uF_km ?? draft.C_uF_km),
      eps_r: Number(item.eps_r ?? draft.eps_r),
      tan_d: Number(item.tan_d ?? draft.tan_d),
      sheath_material: (["Pb", "Cu", "Al", "Steel"].includes(String(item.sheath_material))
        ? String(item.sheath_material)
        : "Al") as MasterCableSpec["sheath_material"],
      S_sheath_mm2: Number(item.sheath_section_mm2 ?? draft.S_sheath_mm2),
      delta_sheath_mm: Number(item.sheath_thickness_mm ?? draft.delta_sheath_mm),
      S_armour_mm2: Number(item.armour_section_mm2 ?? (isSub ? 1050 : 0)),
      I_load_A: Math.round(Number(item.I_amp_A ?? 1000) * 0.85),
    };
    setDraft(next);
    setStatusMsg(`Đã nạp mẫu "${next.cable_name}" — bạn có thể chỉnh sửa thêm bất kỳ ô nào bên dưới.`);
  };

  const handleApplyAll = async () => {
    setSyncing(true);
    setStatusMsg(null);
    try {
      await applyMasterCable(draft);
      setStatusMsg("Đã đồng bộ & tự động tính lại toàn bộ WB01, WB02, WB03, WB04, WB05, WB06!");
      if (onApplied) onApplied();
    } catch (err) {
      setStatusMsg(err instanceof Error ? `Lỗi: ${err.message}` : "Lỗi đồng bộ thông số cáp");
    } finally {
      setSyncing(false);
    }
  };

  const wb1 = state.module_results.WB01?.outputs;
  const wb2 = state.module_results.WB02?.outputs;
  const wb3 = state.module_results.WB03?.outputs;
  const wb4 = state.module_results.WB04?.outputs;

  const numRow = (label: string, key: keyof MasterCableSpec, unit: string) => (
    <tr key={String(key)} className="border-b border-slate-200">
      <td className="px-2.5 py-1 text-slate-700 font-medium">{label}</td>
      <td className="p-0 bg-yellow-100/90 w-28 border-x border-slate-300">
        <input
          type="number"
          step="any"
          value={String(draft[key] ?? "")}
          onChange={(e) => setNum(key, e.target.value)}
          className="w-full px-2 py-1 bg-transparent text-right font-mono font-bold text-blue-900 text-xs focus:outline-none focus:bg-yellow-50"
        />
      </td>
      <td className="px-2 py-1 text-slate-500 text-[11px] font-mono w-16">{unit}</td>
    </tr>
  );

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/65 flex items-center justify-center p-3">
      <div className="bg-white rounded-2xl w-full max-w-5xl max-h-[92vh] flex flex-col shadow-2xl overflow-hidden border border-slate-300">
        {/* Header */}
        <div className="bg-emerald-900 text-white px-5 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Cable className="w-5 h-5 text-emerald-300" />
            <div>
              <h2 className="text-sm font-extrabold">
                Bảng Nhập Thông số Cáp Tổng hợp (Đầy đủ 28 Thông số → Tự động Cập nhật WB01–WB06)
              </h2>
              <p className="text-[11px] text-emerald-200">
                Sửa bất kỳ thông số hình học, cách điện, vỏ/màn chắn, giáp thép hay lắp đặt — toàn bộ các bài toán cáp sẽ tự động cập nhật đồng bộ.
              </p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="p-1 rounded hover:bg-emerald-800">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Catalog Quick-Prefill Bar */}
        <div className="bg-slate-50 border-b border-slate-200 px-5 py-2.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 flex-1 min-w-[260px]">
            <Database className="w-4 h-4 text-blue-600 shrink-0" />
            <span className="text-xs font-bold text-slate-700 shrink-0">Nạp nhanh từ CatalogDB:</span>
            <select
              defaultValue=""
              onChange={(e) => handlePickCatalog(e.target.value)}
              className="flex-1 rounded-lg border border-blue-300 bg-white px-2.5 py-1.5 text-xs text-slate-800"
            >
              <option value="">-- Chọn mẫu cáp NSX (ZTT, LS VINA, Hengtong, CADI-SUN, REF PDF) --</option>
              {(catalog?.cables || []).map((c) => (
                <option key={String(c.id)} value={String(c.id)}>
                  {String(c.name)}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            onClick={handleApplyAll}
            disabled={syncing}
            className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold shadow disabled:opacity-60"
          >
            {syncing ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
            <span>{syncing ? "Đang tính lại WB01–WB06..." : "Áp dụng & Tự động Cập nhật WB01–WB06"}</span>
          </button>
        </div>

        {statusMsg && (
          <div className="bg-emerald-50 border-b border-emerald-200 px-5 py-1.5 text-xs text-emerald-900 font-semibold flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            <span>{statusMsg}</span>
          </div>
        )}

        {/* Live Synced Output Preview Strip */}
        <div className="bg-slate-900 text-white px-5 py-2 grid grid-cols-3 sm:grid-cols-6 gap-2 text-[11px]">
          <div><span className="text-slate-400">WB01 Zc:</span> <strong className="font-mono text-emerald-300">{String(wb1?.Zc_ohm ?? "-")} Ω</strong></div>
          <div><span className="text-slate-400">WB01 Qc:</span> <strong className="font-mono text-emerald-300">{String(wb1?.Qc_total_MVAr ?? "-")} MVAr</strong></div>
          <div><span className="text-slate-400">WB02 I_amp:</span> <strong className="font-mono text-blue-300">{String(wb2?.I_amp_derated_A ?? "-")} A</strong></div>
          <div><span className="text-slate-400">WB03 I_AD:</span> <strong className="font-mono text-amber-300">{String(wb3?.I_AD_cond_kA ?? "-")} kA</strong></div>
          <div><span className="text-slate-400">WB03 F_kẹp:</span> <strong className="font-mono text-amber-300">{String(wb3?.F_trefoil_kN_m ?? "-")} kN/m</strong></div>
          <div><span className="text-slate-400">WB04 Es:</span> <strong className="font-mono text-sky-300">{String(wb4?.E_s_norm_V ?? "-")} V</strong></div>
        </div>

        {/* 3-Column Excel Input Grid for ALL 28 Cable Parameters */}
        <div className="flex-1 overflow-y-auto p-4 grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          {/* Column 1: General + Conductor + Dielectric */}
          <div className="space-y-3">
            <div className="border border-slate-300 rounded-lg overflow-hidden">
              <div className="bg-slate-800 text-white px-3 py-1.5 font-bold text-[11px]">
                1. ĐỊNH DANH, CẤP ĐIỆN ÁP & RUỘT DẪN
              </div>
              <table className="w-full border-collapse">
                <tbody>
                  <tr className="border-b border-slate-200">
                    <td className="px-2.5 py-1 text-slate-700 font-medium">Tên / Ký hiệu cáp</td>
                    <td colSpan={2} className="p-0 bg-yellow-100/90 border-l border-slate-300">
                      <input type="text" value={draft.cable_name} onChange={(e) => setDraft({ ...draft, cable_name: e.target.value })} className="w-full px-2 py-1 bg-transparent font-semibold text-blue-900 text-xs focus:outline-none" />
                    </td>
                  </tr>
                  {numRow("Điện áp danh định Un", "Un_kV", "kV")}
                  {numRow("Tần số hệ thống f", "f_Hz", "Hz")}
                  {numRow("Chiều dài tuyến L", "L_km", "km")}
                  {numRow("Số mạch song song n", "n_circuits", "mạch")}
                  <tr className="border-b border-slate-200">
                    <td className="px-2.5 py-1 text-slate-700 font-medium">Vật liệu ruột dẫn</td>
                    <td colSpan={2} className="p-0 bg-yellow-100/90 border-l border-slate-300">
                      <select value={draft.conductor_material} onChange={(e) => setDraft({ ...draft, conductor_material: e.target.value as "Cu" | "Al" })} className="w-full px-2 py-1 bg-transparent font-bold text-blue-900 text-xs">
                        <option value="Cu">Đồng (Cu)</option>
                        <option value="Al">Nhôm (Al)</option>
                      </select>
                    </td>
                  </tr>
                  {numRow("Tiết diện ruột dẫn S", "section_mm2", "mm²")}
                  {numRow("Bán kính ruột dẫn r_c", "r_c_mm", "mm")}
                  {numRow("Điện trở DC 20°C R20", "R20_ohm_km", "Ω/km")}
                  {numRow("Nhiệt độ tối đa T_max", "T_op_C", "°C")}
                </tbody>
              </table>
            </div>

            <div className="border border-slate-300 rounded-lg overflow-hidden">
              <div className="bg-slate-800 text-white px-3 py-1.5 font-bold text-[11px]">
                2. CÁCH ĐIỆN & ĐIỆN MÔI (XLPE)
              </div>
              <table className="w-full border-collapse">
                <tbody>
                  {numRow("Bán kính ngoài cách điện r_i", "r_i_mm", "mm")}
                  {numRow("Hằng số điện môi ε_r", "eps_r", "-")}
                  {numRow("Góc tổn thất tan(δ)", "tan_d", "-")}
                  {numRow("Điện dung cáp C", "C_uF_km", "μF/km")}
                  {numRow("Cảm kháng cáp X", "X_ohm_km", "Ω/km")}
                  {numRow("Nhiệt trở suất cách điện", "rho_ins_K_m_W", "K·m/W")}
                </tbody>
              </table>
            </div>
          </div>

          {/* Column 2: Screen / Sheath / Armour */}
          <div className="border border-slate-300 rounded-lg overflow-hidden h-fit">
            <div className="bg-slate-800 text-white px-3 py-1.5 font-bold text-[11px]">
              3. MÀN CHẮN / VỎ KIM LOẠI & GIÁP BẢO VỆ
            </div>
            <table className="w-full border-collapse">
              <tbody>
                <tr className="border-b border-slate-200">
                  <td className="px-2.5 py-1 text-slate-700 font-medium">Cấu tạo màn chắn (IEC 60949)</td>
                  <td colSpan={2} className="p-0 bg-yellow-100/90 border-l border-slate-300">
                    <select value={draft.sheath_type} onChange={(e) => setDraft({ ...draft, sheath_type: e.target.value as "tube_6_1" | "wire_5_3" })} className="w-full px-2 py-1 bg-transparent font-bold text-blue-900 text-xs">
                      <option value="tube_6_1">Mục 6.1 — Vỏ ống kim loại</option>
                      <option value="wire_5_3">Mục 5.3 — Màn chắn sợi Cu</option>
                    </select>
                  </td>
                </tr>
                <tr className="border-b border-slate-200">
                  <td className="px-2.5 py-1 text-slate-700 font-medium">Vật liệu vỏ / màn chắn</td>
                  <td colSpan={2} className="p-0 bg-yellow-100/90 border-l border-slate-300">
                    <select value={draft.sheath_material} onChange={(e) => setDraft({ ...draft, sheath_material: e.target.value as MasterCableSpec["sheath_material"] })} className="w-full px-2 py-1 bg-transparent font-bold text-blue-900 text-xs">
                      <option value="Pb">Chì hợp kim (Pb)</option>
                      <option value="Al">Nhôm (Al)</option>
                      <option value="Cu">Đồng (Cu)</option>
                      <option value="Steel">Thép (Steel)</option>
                    </select>
                  </td>
                </tr>
                {numRow("Tiết diện vỏ/màn chắn S_s", "S_sheath_mm2", "mm²")}
                {numRow("Bán kính TB màn chắn r_s", "r_screen_mm", "mm")}
                {numRow("Chiều dày vỏ ống δ", "delta_sheath_mm", "mm")}
                {numRow("Tiết diện 1 sợi đồng S_1wire", "S_1wire_mm2", "mm²")}
                {numRow("Đường kính ngoài vỏ D_e", "d_outer_mm", "mm")}
                <tr className="border-b border-slate-200">
                  <td className="px-2.5 py-1 text-slate-700 font-medium">Vật liệu giáp bảo vệ</td>
                  <td colSpan={2} className="p-0 bg-yellow-100/90 border-l border-slate-300">
                    <select value={draft.armour_material} onChange={(e) => setDraft({ ...draft, armour_material: e.target.value as MasterCableSpec["armour_material"] })} className="w-full px-2 py-1 bg-transparent font-bold text-blue-900 text-xs">
                      <option value="Steel">Thép mạ kẽm (Steel)</option>
                      <option value="StainlessSteel">Thép không gỉ</option>
                      <option value="Al">Nhôm (Al)</option>
                      <option value="Cu">Đồng (Cu)</option>
                    </select>
                  </td>
                </tr>
                {numRow("Tiết diện giáp thép S_armour", "S_armour_mm2", "mm²")}
                {numRow("BIL vỏ ngoài HDPE", "jacket_BIL_kV", "kV")}
                {numRow("Hệ số tổn thất vỏ λ1", "lambda_1", "-")}
                {numRow("Hệ số tổn thất giáp λ2", "lambda_2", "-")}
              </tbody>
            </table>
          </div>

          {/* Column 3: Installation, Soil, Load & Short-Circuit */}
          <div className="border border-slate-300 rounded-lg overflow-hidden h-fit">
            <div className="bg-slate-800 text-white px-3 py-1.5 font-bold text-[11px]">
              4. LẮP ĐẶT, MÔI TRƯỜNG & NGẮN MẠCH
            </div>
            <table className="w-full border-collapse">
              <tbody>
                <tr className="border-b border-slate-200">
                  <td className="px-2.5 py-1 text-slate-700 font-medium">Bố trí lắp đặt pha</td>
                  <td colSpan={2} className="p-0 bg-yellow-100/90 border-l border-slate-300">
                    <select value={draft.formation} onChange={(e) => setDraft({ ...draft, formation: e.target.value as "trefoil" | "flat" })} className="w-full px-2 py-1 bg-transparent font-bold text-blue-900 text-xs">
                      <option value="trefoil">Tam giác (Trefoil)</option>
                      <option value="flat">Phẳng (Flat)</option>
                    </select>
                  </td>
                </tr>
                <tr className="border-b border-slate-200">
                  <td className="px-2.5 py-1 text-slate-700 font-medium">Sơ đồ nối đất vỏ</td>
                  <td colSpan={2} className="p-0 bg-yellow-100/90 border-l border-slate-300">
                    <select value={draft.bonding_scheme} onChange={(e) => setDraft({ ...draft, bonding_scheme: e.target.value as MasterCableSpec["bonding_scheme"] })} className="w-full px-2 py-1 bg-transparent font-bold text-blue-900 text-xs">
                      <option value="cross_bonded">Nối chéo vỏ (Cross-Bonded)</option>
                      <option value="single_point">Nối đất 1 đầu (Single-Point)</option>
                      <option value="both_ends">Nối đất 2 đầu (Both-Ends)</option>
                    </select>
                  </td>
                </tr>
                {numRow("Khoảng cách tim pha S", "S_phase_mm", "mm")}
                {numRow("Chiều dài phân đoạn L_sec", "L_sec_km", "km")}
                {numRow("Độ sâu chôn cáp L_b", "burial_depth_m", "m")}
                {numRow("Khe khí J-Tube (0 = đất)", "j_tube_air_gap_mm", "mm")}
                {numRow("Nhiệt độ đất T_amb", "T_amb_C", "°C")}
                {numRow("Nhiệt trở suất đất ρ_T", "rho_T_K_m_W", "K·m/W")}
                {numRow("Điện trở suất đất ρ_soil", "rho_soil_ohm_m", "Ω·m")}
                {numRow("Số mạch chôn song song", "n_groups", "mạch")}
                {numRow("Dòng tải thiết kế I_load", "I_load_A", "A")}
                {numRow("Dòng ngắn mạch 3 pha Isc_3p", "Isc_3p_kA", "kA")}
                {numRow("Dòng ngắn mạch 1 pha Isc_1p", "Isc_1p_kA", "kA")}
                {numRow("Dòng xung kích đỉnh i_p", "i_peak_kA", "kA")}
                {numRow("Thời gian cắt ngắn mạch t", "t_fault_s", "s")}
                {numRow("Khoảng cách kẹp cáp L_cleat", "cleat_spacing_m", "m")}
                {numRow("Lực chịu tải kẹp cáp", "cleat_rating_kN", "kN")}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
