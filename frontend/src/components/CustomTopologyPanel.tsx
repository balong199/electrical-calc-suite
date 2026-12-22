"use client";

import React from "react";
import type { CatalogData, WorkbookId } from "@/types/suite";

interface Props {
  wbId: WorkbookId;
  inputs: Record<string, unknown>;
  catalog?: CatalogData | null;
  onChangeInputs: (next: Record<string, unknown>) => void;
  onClose: () => void;
}

const FIELD_LABELS_VI: Record<string, string> = {
  Un_kV: "Điện áp danh định Un (kV)",
  Um_kV: "Điện áp lớn nhất Um (kV)",
  f_Hz: "Tần số lưới f (Hz)",
  L_km: "Chiều dài tuyến L (km)",
  I_load_A: "Dòng tải thiết kế (A)",
  section_mm2: "Tiết diện ruột dẫn (mm²)",
  conductor_material: "Vật liệu ruột (Cu/Al)",
  rho_T_K_m_W: "Nhiệt trở suất đất ρ_T (K·m/W)",
  T_amb_C: "Nhiệt độ môi trường (°C)",
  T_ambient_C: "Nhiệt độ môi trường (°C)",
  T_max_C: "Nhiệt độ cực đại ruột (°C)",
  Isc_3p_kA: "Dòng ngắn mạch 3 pha (kA)",
  Isc_1p_kA: "Dòng ngắn mạch 1 pha (kA)",
  t_fault_s: "Thời gian cắt ngắn mạch (s)",
  L_sec_km: "Chiều dài phân đoạn vỏ (km)",
  S_phase_mm: "Khoảng cách tim pha S (mm)",
  rho_soil_ohm_m: "Điện trở suất đất (Ω·m)",
  CB_Isc_rated_kA: "Dòng cắt máy cắt (kA)",
  X_R_ratio: "Tỷ số X/R ngắn mạch",
  U_cor_kV: "Điện áp tính vầng quang (kV)",
  n_bundle: "Số dây phân pha",
  d_cond_mm: "Đường kính dây dẫn (mm)",
  P_rated_MW: "Công suất đặt nhà máy (MW)",
  n_wtg: "Số lượng tổ máy (WTG)",
  U_collector_kV: "Điện áp thu gom (kV)",
  U_poc_kV: "Điện áp điểm đấu nối POC (kV)",
  wtg_q_cap_full_pu: "Khả năng Q tổ máy @100%P (pu)",
  wtg_q_cap_low_pu: "Khả năng Q tổ máy @P thấp (pu)",
  mba_wtg_Sn_MVA: "Công suất MBA tuabin (MVA)",
  mba_wtg_uk_pct: "Uk% MBA tuabin (%)",
  mba_main_Sn_MVA: "Công suất MBA chính TBA (MVA)",
  mba_main_uk_pct: "Uk% MBA chính TBA (%)",
  export_line_L_km: "Chiều dài ĐZ đấu nối POC (km)",
  export_line_X_ohm_km: "Cảm kháng ĐZ đấu nối (Ω/km)",
  export_line_C_uF_km: "Điện dung ĐZ đấu nối (μF/km)",
  svg_installed_MVAr: "Dung lượng SVG lắp đặt (±MVAr)",
  svg_unit_cost_MUSD_MVAr: "Đơn giá SVG (MUSD/MVAr)",
  rho_1_ohm_m: "Điện trở suất đất lớp trên ρ1 (Ω·m)",
  rho_2_ohm_m: "Điện trở suất đất lớp sâu ρ2 (Ω·m)",
  h_layer1_m: "Chiều dày lớp trên H1 (m)",
  rho_s_surface_ohm_m: "Điện trở suất đá dăm ρ_s (Ω·m)",
  h_s_surface_m: "Bề dày đá dăm h_s (m)",
  L_x_m: "Chiều dài lưới Lx (m)",
  L_y_m: "Chiều rộng lưới Ly (m)",
  D_spacing_m: "Bước ô lưới D (m)",
  h_burial_m: "Độ sâu chôn lưới h (m)",
  n_rods: "Số cọc tiếp địa thường",
  L_rod_m: "Chiều dài cọc thường (m)",
  n_deep_wells: "Số giếng khoan sâu",
  L_well_m: "Chiều sâu giếng khoan (m)",
  I_fault_kA: "Dòng chạm đất I_fault (kA)",
  S_f: "Hệ số phân dòng S_f",
  t_s_s: "Thời gian cắt sự cố t_s (s)",
  wind_speed_m_s: "Tốc độ gió v (m/s)",
  elevation_m: "Độ cao địa hình (m)",
  t_opgw_s: "Thời gian cắt OPGW (s)",
  k_p_split: "Hệ số phân dòng OPGW kp",
  span_L_m: "Khoảng cột thiết kế L (m)",
  H_attach_m: "Chiều cao điểm treo dây (m)",
  Q_tc_wind_daN_m2: "Áp lực gió tiêu chuẩn (daN/m²)",
  n_rays: "Số tia tiếp địa cột",
  L_ray_m: "Chiều dài mỗi tia (m)",
  use_san_earth: "Dùng hóa chất giảm trở San-Earth",
  custom_R20_ohm_km: "Tùy chỉnh R20 dây dẫn (Ω/km)",
  custom_d_mm: "Tùy chỉnh đường kính d (mm)",
  custom_S_mm2: "Tùy chỉnh tiết diện S (mm²)",
  custom_sigma_max: "Tùy chỉnh σ_max (daN/mm²)",
  P_wind_MW: "Công suất điện gió (MW)",
  P_solar_MW: "Công suất điện mặt trời (MW)",
  dppa_price_USD_MWh: "Giá bán điện DPPA (USD/MWh)",
  curtailment_pct: "Tỷ lệ cắt giảm công suất (%)",
  interest_rate_pct: "Lãi suất vay thương mại (%/năm)",
  k_loss_pct: "Tổn thất mạng thu gom (%)",
};

export default function CustomTopologyPanel({ wbId, inputs, catalog, onChangeInputs, onClose }: Props) {
  const cableList = Array.isArray(catalog?.cables) ? catalog.cables : [];
  const acsrList = Array.isArray(catalog?.acsr) ? catalog.acsr : [];
  // === WB06: Branched Collector Network + Submarine Cable Editor ===
  if (wbId === "WB06") {
    const branches = (Array.isArray(inputs.branches) ? inputs.branches : []) as Record<string, unknown>[];
    const lengthUnit = String(inputs.length_unit ?? "km") === "m" ? "m" : "km";
    const cosphiDef = Number(inputs.cosphi_default ?? 0.95);

    const updateBranch = (idx: number, key: string, val: unknown) => {
      const next = branches.map((b, i) => (i === idx ? { ...b, [key]: val } : b));
      onChangeInputs({ ...inputs, branches: next });
    };

    const switchLengthUnit = (nextUnit: "km" | "m") => {
      if (nextUnit === lengthUnit) return;
      // Convert existing displayed numbers cleanly when user toggles m <-> km
      const factor = nextUnit === "m" ? 1000 : 0.001;
      const converted = branches.map((b) => {
        const raw = Number(b.length_km ?? 1);
        const val = nextUnit === "m"
          ? Math.round(raw * factor)
          : Number((raw * factor).toFixed(4));
        return { ...b, length_km: Math.max(0.001, val) };
      });
      onChangeInputs({ ...inputs, length_unit: nextUnit, auto_detect_meters: true, branches: converted });
    };

    const addBranch = (lineType: "cable" | "submarine" | "ohl", isSubBranch: boolean) => {
      const n = branches.length + 1;
      const lastNode = branches.length > 0 ? String(branches[branches.length - 1].to_node || "TBA") : "TBA";
      const fromNode = isSubBranch && branches.length > 0 ? String(branches[0].to_node || "TBA") : lastNode;
      const toNode = isSubBranch ? `NH${n}` : `T${n}`;
      const lenMult = lengthUnit === "m" ? 1000 : 1;
      const preset =
        lineType === "submarine"
          ? { cable_name: "ZTT 26/35kV 3x300", R20_ohm_km: 0.0601, X_ohm_km: 0.118, C0_uF_km: 0.22, I_amp_A: 585, material: "Cu", length_km: 2.5 * lenMult }
          : lineType === "ohl"
          ? { cable_name: "ACSR-120/19", R20_ohm_km: 0.244, X_ohm_km: 0.376, C0_uF_km: 0.0095, I_amp_A: 380, material: "Al", length_km: 3.0 * lenMult }
          : { cable_name: "3x300 Al XLPE", R20_ohm_km: 0.10, X_ohm_km: 0.114, C0_uF_km: 0.245, I_amp_A: 415, material: "Al", length_km: 1.2 * lenMult };
      const newBr = {
        branch_id: `L${n}_${lineType === "submarine" ? "BIEN" : lineType === "ohl" ? "OHL" : "CAP"}`,
        from_node: fromNode,
        to_node: toNode,
        line_type: lineType,
        ...preset,
        P_gen_MW: 6.0,
        Q_gen_MVAr: 0.0,
      };
      onChangeInputs({ ...inputs, branches: [...branches, newBr] });
    };

    const loadSampleTopology = (presetId: "case_a_sea" | "case_b_ohl") => {
      if (presetId === "case_a_sea") {
        onChangeInputs({
          ...inputs,
          Un_kV: 35,
          cosphi_default: 1.0,
          length_unit: "m",
          auto_detect_meters: true,
          T_op_cable_C: 90,
          branches: [
            { branch_id: "2-bờ", from_node: "WTG2", to_node: "cáp bờ", line_type: "submarine", cable_name: "ZTT 26/35kV 3x300", material: "Cu", length_km: 7974, R20_ohm_km: 0.0601, X_ohm_km: 0.118, C0_uF_km: 0.22, I_amp_A: 585, P_gen_MW: 8.5, Q_gen_MVAr: 0 },
            { branch_id: "7-2", from_node: "WTG7", to_node: "WTG2", line_type: "submarine", cable_name: "ZTT 26/35kV 3x95", material: "Cu", length_km: 874, R20_ohm_km: 0.193, X_ohm_km: 0.138, C0_uF_km: 0.15, I_amp_A: 315, P_gen_MW: 8.5, Q_gen_MVAr: 0 },
            { branch_id: "1-2", from_node: "WTG1", to_node: "WTG2", line_type: "submarine", cable_name: "ZTT 26/35kV 3x95", material: "Cu", length_km: 1843, R20_ohm_km: 0.193, X_ohm_km: 0.138, C0_uF_km: 0.15, I_amp_A: 315, P_gen_MW: 8.5, Q_gen_MVAr: 0 },
            { branch_id: "5-bờ", from_node: "WTG5", to_node: "cáp bờ", line_type: "submarine", cable_name: "ZTT 26/35kV 3x630", material: "Cu", length_km: 355, R20_ohm_km: 0.0283, X_ohm_km: 0.105, C0_uF_km: 0.295, I_amp_A: 840, P_gen_MW: 8.5, Q_gen_MVAr: 0 },
            { branch_id: "4-5", from_node: "WTG4", to_node: "WTG5", line_type: "submarine", cable_name: "ZTT 26/35kV 3x300", material: "Cu", length_km: 5716, R20_ohm_km: 0.0601, X_ohm_km: 0.118, C0_uF_km: 0.22, I_amp_A: 585, P_gen_MW: 8.5, Q_gen_MVAr: 0 },
          ],
        });
      } else {
        onChangeInputs({
          ...inputs,
          Un_kV: 35,
          cosphi_default: 0.95,
          length_unit: "km",
          auto_detect_meters: true,
          T_op_ohl_C: 70,
          branches: [
            { branch_id: "1", from_node: "TS1", to_node: "TS2", line_type: "ohl", cable_name: "ACSR-120/19", material: "Al", length_km: 0.43, R20_ohm_km: 0.244, X_ohm_km: 0.365, C0_uF_km: 0.0, I_amp_A: 380, P_gen_MW: 6.25, Q_gen_MVAr: 0 },
            { branch_id: "2", from_node: "TS2", to_node: "TS3", line_type: "ohl", cable_name: "ACSR-120/19", material: "Al", length_km: 0.925, R20_ohm_km: 0.244, X_ohm_km: 0.365, C0_uF_km: 0.0, I_amp_A: 380, P_gen_MW: 6.25, Q_gen_MVAr: 0 },
            { branch_id: "3", from_node: "TS3", to_node: "TS4", line_type: "ohl", cable_name: "ACSR-185/29", material: "Al", length_km: 0.433, R20_ohm_km: 0.162, X_ohm_km: 0.351, C0_uF_km: 0.0, I_amp_A: 510, P_gen_MW: 6.25, Q_gen_MVAr: 0 },
            { branch_id: "4", from_node: "TS4", to_node: "TS5", line_type: "ohl", cable_name: "ACSR-240/39", material: "Al", length_km: 1.135, R20_ohm_km: 0.12, X_ohm_km: 0.34, C0_uF_km: 0.0, I_amp_A: 610, P_gen_MW: 6.25, Q_gen_MVAr: 0 },
            { branch_id: "5", from_node: "TS5", to_node: "TBA", line_type: "ohl", cable_name: "ACSR-300/39", material: "Al", length_km: 1.313, R20_ohm_km: 0.098, X_ohm_km: 0.333, C0_uF_km: 0.0, I_amp_A: 710, P_gen_MW: 6.25, Q_gen_MVAr: 0 },
          ],
        });
      }
    };

    const removeBranch = (idx: number) => {
      if (branches.length <= 1) return;
      onChangeInputs({ ...inputs, branches: branches.filter((_, i) => i !== idx) });
    };

    return (
      <div className="border-b-2 border-emerald-500 bg-emerald-50/40 px-4 py-3 text-xs">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-bold text-emerald-900">
              Biên tập Sơ đồ Tuyến phân nhánh &amp; Cáp ngầm biển (WB06 — {String(inputs.Un_kV ?? 35)} kV)
            </span>
            {/* Explicit m / km Unit Selector with auto_detect_meters guard */}
            <div className="inline-flex items-center gap-1 rounded border border-emerald-400 bg-white px-1.5 py-0.5 text-[11px]">
              <span className="font-semibold text-slate-600">Đơn vị L:</span>
              <button
                type="button"
                onClick={() => switchLengthUnit("km")}
                className={`rounded px-1.5 py-0.5 font-bold transition ${lengthUnit === "km" ? "bg-emerald-700 text-white" : "text-slate-600 hover:bg-slate-100"}`}
              >
                km
              </button>
              <button
                type="button"
                onClick={() => switchLengthUnit("m")}
                className={`rounded px-1.5 py-0.5 font-bold transition ${lengthUnit === "m" ? "bg-emerald-700 text-white" : "text-slate-600 hover:bg-slate-100"}`}
              >
                m
              </button>
            </div>
            <label className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-1.5 py-0.5 text-[11px]">
              <span className="font-semibold text-slate-600">Cosφ:</span>
              <input
                type="number"
                step="0.01"
                min={0.5}
                max={1.0}
                value={cosphiDef}
                onChange={(e) => onChangeInputs({ ...inputs, cosphi_default: Math.min(1, Math.max(0.5, Number(e.target.value) || 0.95)) })}
                className="w-12 bg-amber-50 px-1 text-right font-mono font-bold text-slate-900"
              />
            </label>
            <span className="rounded bg-sky-100 px-1.5 py-0.5 text-[10px] font-semibold text-sky-900" title="Nếu nhập > 150 ở chế độ km, hệ thống tự quy đổi từ mét để chống tràn số BFS">
              Auto-guard m/km: BẬT
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={() => loadSampleTopology("case_a_sea")}
              className="rounded border border-cyan-400 bg-cyan-50 px-2 py-1 text-[11px] font-bold text-cyan-900 hover:bg-cyan-100"
              title="Nạp mẫu 2 tuyến cáp biển 35kV (5 đoạn nhập theo mét)"
            >
              Mẫu 2 Tuyến Biển (m)
            </button>
            <button
              type="button"
              onClick={() => loadSampleTopology("case_b_ohl")}
              className="rounded border border-amber-400 bg-amber-50 px-2 py-1 text-[11px] font-bold text-amber-900 hover:bg-amber-100"
              title="Nạp mẫu tuyến ĐZ trên không TS1–TS5 → TBA (km)"
            >
              Mẫu TS1–TS5 (km)
            </button>
            <button
              type="button"
              onClick={() => addBranch("cable", false)}
              className="rounded bg-blue-600 px-2.5 py-1 font-semibold text-white hover:bg-blue-700"
            >
              + Cáp ngầm đất
            </button>
            <button
              type="button"
              onClick={() => addBranch("submarine", false)}
              className="rounded bg-cyan-600 px-2.5 py-1 font-semibold text-white hover:bg-cyan-700"
            >
              + Cáp ngầm biển
            </button>
            <button
              type="button"
              onClick={() => addBranch("ohl", true)}
              className="rounded bg-amber-600 px-2.5 py-1 font-semibold text-white hover:bg-amber-700"
            >
              + Nhánh rẽ ĐZ không
            </button>
            <button type="button" onClick={onClose} className="rounded border border-slate-300 bg-white px-2 py-1 text-slate-600 hover:bg-slate-100">
              Thu gọn ✕
            </button>
          </div>
        </div>

        <div className="overflow-x-auto rounded border border-emerald-200 bg-white">
          <table className="w-full border-collapse text-[11px]">
            <thead>
              <tr className="bg-slate-100 text-left text-slate-700">
                <th className="border px-1.5 py-1">Mã tuyến</th>
                <th className="border px-1.5 py-1">Từ nút</th>
                <th className="border px-1.5 py-1">Đến nút</th>
                <th className="border px-1.5 py-1">Loại tuyến</th>
                <th className="border px-1.5 py-1">Chọn CatalogDB</th>
                <th className="border px-1.5 py-1">Vật liệu</th>
                <th className="border px-1.5 py-1 bg-emerald-50 text-emerald-900">L ({lengthUnit})</th>
                <th className="border px-1.5 py-1">R20 (Ω/km)</th>
                <th className="border px-1.5 py-1">X (Ω/km)</th>
                <th className="border px-1.5 py-1">C0 (μF/km)</th>
                <th className="border px-1.5 py-1">I_cp (A)</th>
                <th className="border px-1.5 py-1">P_phát (MW)</th>
                <th className="border px-1.5 py-1">Q (MVAr)</th>
                <th className="border px-1.5 py-1 text-center">Xóa</th>
              </tr>
            </thead>
            <tbody>
              {branches.map((br, idx) => (
                <tr key={idx} className="hover:bg-amber-50/40">
                  <td className="border p-0.5"><input className="w-20 bg-amber-50 px-1 py-0.5 font-mono" value={String(br.branch_id ?? "")} onChange={(e) => updateBranch(idx, "branch_id", e.target.value)} /></td>
                  <td className="border p-0.5"><input className="w-16 bg-amber-50 px-1 py-0.5 font-mono" value={String(br.from_node ?? "")} onChange={(e) => updateBranch(idx, "from_node", e.target.value)} /></td>
                  <td className="border p-0.5"><input className="w-16 bg-amber-50 px-1 py-0.5 font-mono" value={String(br.to_node ?? "")} onChange={(e) => updateBranch(idx, "to_node", e.target.value)} /></td>
                  <td className="border p-0.5">
                    <select className="bg-amber-50 px-1 py-0.5 font-semibold" value={String(br.line_type ?? "cable")} onChange={(e) => updateBranch(idx, "line_type", e.target.value)}>
                      <option value="cable">Cáp ngầm bờ</option>
                      <option value="submarine">Cáp ngầm biển</option>
                      <option value="ohl">ĐZ trên không</option>
                    </select>
                  </td>
                  <td className="border p-0.5">
                    <select
                      className="max-w-[155px] bg-sky-50 px-1 py-0.5 text-[10px] font-medium text-sky-900"
                      value={String(br.catalog_id ?? "")}
                      onChange={(e) => {
                        const cid = e.target.value;
                        if (!cid) return;
                        const foundCable = cableList.find((c) => String(c.id) === cid);
                        const foundAcsr = acsrList.find((a) => String(a.id) === cid);
                        const cObj = (foundCable || foundAcsr) as Record<string, unknown> | undefined;
                        if (!cObj) return;
                        const isAcsr = Boolean(foundAcsr);
                        const isSub = Boolean(cObj.is_submarine) || String(cObj.environment) === "submarine";
                        const next = branches.map((item, i) =>
                          i === idx
                            ? {
                                ...item,
                                catalog_id: cid,
                                cable_name: String(cObj.cable_type || cObj.name || cid),
                                line_type: isAcsr ? "ohl" : isSub ? "submarine" : "cable",
                                material: String(cObj.conductor_material || (isAcsr ? "Al" : item.material || "Cu")).toUpperCase() === "CU" ? "Cu" : "Al",
                                R20_ohm_km: Number(cObj.R20_ohm_km ?? item.R20_ohm_km ?? 0.1),
                                X_ohm_km: Number(cObj.X_ohm_km ?? (isAcsr ? 0.376 : item.X_ohm_km ?? 0.11)),
                                C0_uF_km: Number(cObj.C_uF_km ?? (isAcsr ? 0.0095 : item.C0_uF_km ?? 0.245)),
                                I_amp_A: Number(cObj.I_amp_A ?? cObj.I_qcvn_A ?? item.I_amp_A ?? 450),
                              }
                            : item
                        );
                        onChangeInputs({ ...inputs, branches: next });
                      }}
                    >
                      <option value="">-- Tự nhập --</option>
                      <optgroup label="Cáp ngầm / Cáp biển">
                        {cableList.map((c) => {
                          const id = String(c.id || "");
                          return <option key={id} value={id}>{String(c.name || id)}</option>;
                        })}
                      </optgroup>
                      <optgroup label="Dây ĐZ Trên không (ACSR)">
                        {acsrList.map((a) => {
                          const id = String(a.id || "");
                          return <option key={id} value={id}>{String(a.name || id)}</option>;
                        })}
                      </optgroup>
                    </select>
                  </td>
                  <td className="border p-0.5">
                    <select className="bg-amber-50 px-1 py-0.5" value={String(br.material ?? "Al")} onChange={(e) => updateBranch(idx, "material", e.target.value)}>
                      <option value="Al">Al</option>
                      <option value="Cu">Cu</option>
                    </select>
                  </td>
                  <td className="border p-0.5"><input type="number" step={lengthUnit === "m" ? "10" : "0.01"} className="w-16 bg-amber-50 px-1 py-0.5 text-right font-mono font-semibold" value={Number(br.length_km ?? 1)} onChange={(e) => updateBranch(idx, "length_km", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="0.001" className="w-16 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(br.R20_ohm_km ?? 0.1)} onChange={(e) => updateBranch(idx, "R20_ohm_km", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="0.001" className="w-16 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(br.X_ohm_km ?? 0.11)} onChange={(e) => updateBranch(idx, "X_ohm_km", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="0.005" className="w-16 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(br.C0_uF_km ?? 0.24)} onChange={(e) => updateBranch(idx, "C0_uF_km", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="10" className="w-14 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(br.I_amp_A ?? 400)} onChange={(e) => updateBranch(idx, "I_amp_A", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="0.5" className="w-14 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(br.P_gen_MW ?? 0)} onChange={(e) => updateBranch(idx, "P_gen_MW", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="0.1" className="w-14 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(br.Q_gen_MVAr ?? 0)} onChange={(e) => updateBranch(idx, "Q_gen_MVAr", Number(e.target.value))} /></td>
                  <td className="border p-0.5 text-center">
                    <button type="button" onClick={() => removeBranch(idx)} disabled={branches.length <= 1} className="rounded px-1.5 py-0.5 text-red-600 hover:bg-red-50 disabled:opacity-30">✕</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  // === WB07: Plant/Substation/MBA/SVG + Collector Segments Editor ===
  if (wbId === "WB07") {
    const segments = (Array.isArray(inputs.segments) ? inputs.segments : []) as Record<string, unknown>[];

    const updateSeg = (idx: number, key: string, val: unknown) => {
      const next = segments.map((s, i) => (i === idx ? { ...s, [key]: val } : s));
      onChangeInputs({ ...inputs, segments: next });
    };

    const addSeg = (segType: "cable" | "submarine" | "ohl") => {
      const n = segments.length + 1;
      const preset =
        segType === "submarine"
          ? { length_km: 3.0, B_mS_km: 0.28, X_ohm_km: 0.115, P_downstream_MW: 25.0 }
          : segType === "ohl"
          ? { length_km: 4.0, B_mS_km: 0.003, X_ohm_km: 0.37, P_downstream_MW: 20.0 }
          : { length_km: 2.0, B_mS_km: 0.32, X_ohm_km: 0.103, P_downstream_MW: 25.0 };
      onChangeInputs({
        ...inputs,
        segments: [
          ...segments,
          {
            segment_id: `F${n}_${segType === "submarine" ? "BIEN" : segType === "ohl" ? "OHL" : "CAP"}`,
            segment_type: segType,
            ...preset,
          },
        ],
      });
    };

    const removeSeg = (idx: number) => {
      if (segments.length <= 1) return;
      onChangeInputs({ ...inputs, segments: segments.filter((_, i) => i !== idx) });
    };

    const plantFields = [
      "P_rated_MW", "n_wtg", "U_collector_kV", "U_poc_kV",
      "wtg_q_cap_full_pu", "wtg_q_cap_low_pu", "mba_wtg_Sn_MVA", "mba_wtg_uk_pct",
      "mba_main_Sn_MVA", "mba_main_uk_pct", "export_line_L_km", "export_line_X_ohm_km",
      "export_line_C_uF_km", "svg_installed_MVAr", "svg_unit_cost_MUSD_MVAr",
    ];

    return (
      <div className="border-b-2 border-indigo-500 bg-indigo-50/40 px-4 py-3 text-xs">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <span className="font-bold text-indigo-900">
            Biên tập Cấu hình Nhà máy / TBA / MBA / SVG &amp; Các đoạn mạng thu gom (WB07)
          </span>
          <div className="flex flex-wrap items-center gap-1.5">
            <button onClick={() => addSeg("cable")} className="rounded bg-blue-600 px-2.5 py-1 font-semibold text-white hover:bg-blue-700">+ Đoạn Cáp đất</button>
            <button onClick={() => addSeg("submarine")} className="rounded bg-cyan-600 px-2.5 py-1 font-semibold text-white hover:bg-cyan-700">+ Đoạn Cáp biển</button>
            <button onClick={() => addSeg("ohl")} className="rounded bg-amber-600 px-2.5 py-1 font-semibold text-white hover:bg-amber-700">+ Đoạn ĐZ không</button>
            <button onClick={onClose} className="rounded border border-slate-300 bg-white px-2 py-1 text-slate-600 hover:bg-slate-100">Thu gọn ✕</button>
          </div>
        </div>

        <div className="mb-2.5 grid grid-cols-2 gap-1.5 sm:grid-cols-3 lg:grid-cols-5">
          {plantFields.map((k) => (
            <label key={k} className="flex flex-col rounded border border-indigo-200 bg-white px-2 py-1">
              <span className="truncate text-[10px] font-medium text-slate-500">{FIELD_LABELS_VI[k] || k}</span>
              <input
                type="number"
                step="any"
                className="mt-0.5 bg-amber-50 px-1 py-0.5 font-mono text-[11px] font-semibold text-slate-900"
                value={Number(inputs[k] ?? 0)}
                onChange={(e) => onChangeInputs({ ...inputs, [k]: Number(e.target.value) })}
              />
            </label>
          ))}
        </div>

        <div className="overflow-x-auto rounded border border-indigo-200 bg-white">
          <table className="w-full border-collapse text-[11px]">
            <thead>
              <tr className="bg-slate-100 text-left text-slate-700">
                <th className="border px-1.5 py-1">Mã đoạn tuyến</th>
                <th className="border px-1.5 py-1">Loại đoạn</th>
                <th className="border px-1.5 py-1">Chọn CatalogDB</th>
                <th className="border px-1.5 py-1">L (km)</th>
                <th className="border px-1.5 py-1">B (mS/km)</th>
                <th className="border px-1.5 py-1">X (Ω/km)</th>
                <th className="border px-1.5 py-1">P qua đoạn (MW)</th>
                <th className="border px-1.5 py-1 text-center">Xóa</th>
              </tr>
            </thead>
            <tbody>
              {segments.map((seg, idx) => (
                <tr key={idx}>
                  <td className="border p-0.5"><input className="w-36 bg-amber-50 px-1 py-0.5 font-mono" value={String(seg.segment_id ?? "")} onChange={(e) => updateSeg(idx, "segment_id", e.target.value)} /></td>
                  <td className="border p-0.5">
                    <select className="bg-amber-50 px-1 py-0.5 font-semibold" value={String(seg.segment_type ?? "cable")} onChange={(e) => updateSeg(idx, "segment_type", e.target.value)}>
                      <option value="cable">Cáp ngầm bờ</option>
                      <option value="submarine">Cáp ngầm biển</option>
                      <option value="ohl">ĐZ trên không</option>
                    </select>
                  </td>
                  <td className="border p-0.5">
                    <select
                      className="max-w-[150px] bg-sky-50 px-1 py-0.5 text-[10px] font-medium text-sky-900"
                      value={String(seg.catalog_id ?? "")}
                      onChange={(e) => {
                        const cid = e.target.value;
                        if (!cid) return;
                        const foundCable = cableList.find((c) => String(c.id) === cid);
                        const foundAcsr = acsrList.find((a) => String(a.id) === cid);
                        const cObj = (foundCable || foundAcsr) as Record<string, unknown> | undefined;
                        if (!cObj) return;
                        const isAcsr = Boolean(foundAcsr);
                        const isSub = Boolean(cObj.is_submarine);
                        const c_uF = Number(cObj.C_uF_km ?? (isAcsr ? 0.0095 : 0.28));
                        const b_mS = Number((2 * Math.PI * 50 * c_uF * 1e-3).toFixed(4));
                        const next = segments.map((item, i) =>
                          i === idx
                            ? {
                                ...item,
                                catalog_id: cid,
                                segment_type: isAcsr ? "ohl" : isSub ? "submarine" : "cable",
                                B_mS_km: b_mS,
                                X_ohm_km: Number(cObj.X_ohm_km ?? (isAcsr ? 0.376 : item.X_ohm_km ?? 0.105)),
                              }
                            : item
                        );
                        onChangeInputs({ ...inputs, segments: next });
                      }}
                    >
                      <option value="">-- Tự nhập --</option>
                      <optgroup label="Cáp ngầm / Cáp biển">
                        {cableList.map((c) => {
                          const id = String(c.id || "");
                          return <option key={id} value={id}>{String(c.name || id)}</option>;
                        })}
                      </optgroup>
                      <optgroup label="Dây ĐZ Trên không (ACSR)">
                        {acsrList.map((a) => {
                          const id = String(a.id || "");
                          return <option key={id} value={id}>{String(a.name || id)}</option>;
                        })}
                      </optgroup>
                    </select>
                  </td>
                  <td className="border p-0.5"><input type="number" step="0.1" className="w-16 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(seg.length_km ?? 1)} onChange={(e) => updateSeg(idx, "length_km", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="0.01" className="w-16 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(seg.B_mS_km ?? 0.32)} onChange={(e) => updateSeg(idx, "B_mS_km", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="0.005" className="w-16 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(seg.X_ohm_km ?? 0.103)} onChange={(e) => updateSeg(idx, "X_ohm_km", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="1" className="w-16 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(seg.P_downstream_MW ?? 25)} onChange={(e) => updateSeg(idx, "P_downstream_MW", Number(e.target.value))} /></td>
                  <td className="border p-0.5 text-center">
                    <button onClick={() => removeSeg(idx)} disabled={segments.length <= 1} className="rounded px-1.5 py-0.5 text-red-600 hover:bg-red-50 disabled:opacity-30">✕</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  // === WB08: 4-Mode Environment Switcher + Multi-Turbine & Substation Earthing (v3.1) ===
  if (wbId === "WB08") {
    const extraSites = (Array.isArray(inputs.extra_sites) ? inputs.extra_sites : []) as Record<string, unknown>[];
    const currentMode = String(inputs.design_mode ?? "onshore_ring_square_grid");

    const modeOptions = [
      { id: "onshore_ring_square_grid", label: "1. Trên bờ (Vòng móng + Lưới vuông)", activeClass: "bg-emerald-700 text-white border-emerald-700" },
      { id: "nearshore_high_pile", label: "2. Gần bờ / Bãi triều (Đài cọc cao)", activeClass: "bg-cyan-700 text-white border-cyan-700" },
      { id: "offshore_monopile_jacket", label: "3. Ngoài khơi (Monopile / Jacket)", activeClass: "bg-blue-700 text-white border-blue-700" },
      { id: "substation_ieee80", label: "4. Trạm biến áp TBA (IEEE 80)", activeClass: "bg-indigo-700 text-white border-indigo-700" },
    ];

    const isModeSelected = (id: string) => {
      if (id === "onshore_ring_square_grid") return currentMode === "onshore_ring_square_grid" || currentMode === "wtg_foundation";
      if (id === "substation_ieee80") return currentMode === "substation_ieee80" || currentMode === "substation_grid";
      return currentMode === id;
    };

    const updateSite = (idx: number, key: string, val: unknown) => {
      const next = extraSites.map((s, i) => (i === idx ? { ...s, [key]: val } : s));
      onChangeInputs({ ...inputs, extra_sites: next });
    };

    const addSite = (mode: "wtg_foundation" | "substation_grid") => {
      const n = extraSites.length + 2;
      const newSite =
        mode === "substation_grid"
          ? {
              site_id: `TBA_${n}`, design_mode: "substation_grid", geology_id: "Dat_TBA_Custom",
              rho_1_ohm_m: 150, rho_2_ohm_m: 80, h_layer1_m: 4.0,
              L_x_m: 80, L_y_m: 60, D_spacing_m: 6.0,
              n_rods: 24, n_deep_wells: 2, L_well_m: 30, I_fault_kA: 25.0, S_f: 0.7, t_s_s: 0.5,
            }
          : {
              site_id: `TB${n}`, design_mode: "wtg_foundation", geology_id: "Dat_WTG_Custom",
              rho_1_ohm_m: Number(inputs.rho_1_ohm_m ?? 250), rho_2_ohm_m: Number(inputs.rho_2_ohm_m ?? 120), h_layer1_m: Number(inputs.h_layer1_m ?? 5.0),
              L_x_m: 22, L_y_m: 22, D_spacing_m: 4.4,
              n_rods: 8, n_deep_wells: 1, L_well_m: 30, I_fault_kA: Number(inputs.I_fault_kA ?? 5.0), S_f: 0.6, t_s_s: 0.5,
            };
      onChangeInputs({ ...inputs, extra_sites: [...extraSites, newSite] });
    };

    const removeSite = (idx: number) => {
      onChangeInputs({ ...inputs, extra_sites: extraSites.filter((_, i) => i !== idx) });
    };

    return (
      <div className="border-b-2 border-amber-500 bg-amber-50/40 px-4 py-3 text-xs">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <div>
            <span className="font-bold text-amber-950">
              WB08 v3.1 — Chọn Môi trường Tuabin (Trên bờ / Gần bờ / Ngoài khơi / TBA) &amp; Quản lý Nhiều Vị trí
            </span>
            <span className="ml-2 text-[11px] text-slate-600">
              Đủ 5 Sheet Tabs: <strong>1_Do_Wenner_2Lop</strong> → <strong>5_TBA_va_TongHop</strong>.
            </span>
          </div>
          <div className="flex items-center gap-1.5">
            <button onClick={() => addSite("wtg_foundation")} className="rounded bg-emerald-600 px-2.5 py-1 font-semibold text-white hover:bg-emerald-700">+ Thêm Tuabin (TB)</button>
            <button onClick={() => addSite("substation_grid")} className="rounded bg-blue-600 px-2.5 py-1 font-semibold text-white hover:bg-blue-700">+ Thêm Trạm (TBA)</button>
            <button onClick={onClose} className="rounded border border-slate-300 bg-white px-2 py-1 text-slate-600 hover:bg-slate-100">Thu gọn ✕</button>
          </div>
        </div>

        {/* 4-Environment Mode Quick Switcher */}
        <div className="mb-2.5 flex flex-wrap items-center gap-1.5">
          {modeOptions.map((m) => {
            const active = isModeSelected(m.id);
            return (
              <button
                key={m.id}
                type="button"
                onClick={() => onChangeInputs({ ...inputs, design_mode: m.id })}
                className={`rounded-md border px-2.5 py-1 text-[11px] font-semibold transition ${
                  active ? m.activeClass : "border-amber-300 bg-white text-slate-700 hover:bg-amber-100/60"
                }`}
              >
                {m.label}
              </button>
            );
          })}
        </div>

        {/* Quick Mode-Specific Controls */}
        <div className="mb-2.5 flex flex-wrap items-center gap-3 rounded border border-amber-200 bg-white px-3 py-1.5 text-[11px]">
          <label className="flex items-center gap-1.5 font-medium text-slate-700">
            <input
              type="checkbox"
              checked={inputs.include_foundation_ring !== false}
              onChange={(e) => onChangeInputs({ ...inputs, include_foundation_ring: e.target.checked })}
            />
            Vòng tiếp địa móng (Onshore)
          </label>
          <label className="flex items-center gap-1.5 font-medium text-slate-700">
            <input
              type="checkbox"
              checked={inputs.include_square_grid !== false}
              onChange={(e) => onChangeInputs({ ...inputs, include_square_grid: e.target.checked })}
            />
            Lưới tiếp địa vuông (Schwarz Rm)
          </label>
          <span className="text-slate-300">|</span>
          <label className="flex items-center gap-1 font-medium text-cyan-900">
            Cọc bãi triều:
            <select
              className="rounded border border-cyan-300 bg-cyan-50 px-1.5 py-0.5 font-semibold"
              value={String(inputs.nearshore_pile_type ?? "rc_concrete")}
              onChange={(e) => onChangeInputs({ ...inputs, nearshore_pile_type: e.target.value })}
            >
              <option value="rc_concrete">Cọc BTCT (rc_concrete)</option>
              <option value="steel_pipe">Cọc Ống thép (steel_pipe)</option>
            </select>
          </label>
          <label className="flex items-center gap-1 font-medium text-cyan-900">
            Vật liệu bãi triều:
            <select
              className={`rounded border px-1.5 py-0.5 font-semibold ${
                String(inputs.nearshore_material) === "bare_copper"
                  ? "border-red-500 bg-red-100 text-red-800"
                  : "border-cyan-300 bg-cyan-50 text-slate-800"
              }`}
              value={String(inputs.nearshore_material ?? "ss316l")}
              onChange={(e) => onChangeInputs({ ...inputs, nearshore_material: e.target.value })}
            >
              <option value="ss316l">Inox 316L (Khuyên dùng)</option>
              <option value="galvanized_steel">Thép mạ kẽm nhúng nóng</option>
              <option value="bare_copper">⚠ Đồng trần (Test cảnh báo ăn mòn)</option>
            </select>
          </label>
          <span className="text-slate-300">|</span>
          <label className="flex items-center gap-1 font-medium text-blue-900">
            Móng Ngoài khơi:
            <select
              className="rounded border border-blue-300 bg-blue-50 px-1.5 py-0.5 font-semibold"
              value={String(inputs.offshore_type ?? "monopile")}
              onChange={(e) => onChangeInputs({ ...inputs, offshore_type: e.target.value })}
            >
              <option value="monopile">Monopile (Đơn cọc)</option>
              <option value="jacket">Jacket (Chân đế 4 chân)</option>
            </select>
          </label>
          <label className="flex items-center gap-1.5 font-medium text-blue-900">
            <input
              type="checkbox"
              checked={inputs.offshore_gacp_compatible !== false}
              onChange={(e) => onChangeInputs({ ...inputs, offshore_gacp_compatible: e.target.checked })}
            />
            Phối hợp Anode GACP
          </label>
        </div>

        <div className="overflow-x-auto rounded border border-amber-200 bg-white">
          <table className="w-full border-collapse text-[11px]">
            <thead>
              <tr className="bg-slate-100 text-left text-slate-700">
                <th className="border px-1.5 py-1">Vị trí</th>
                <th className="border px-1.5 py-1">Loại</th>
                <th className="border px-1.5 py-1">ρ1 (Ω·m)</th>
                <th className="border px-1.5 py-1">ρ2 (Ω·m)</th>
                <th className="border px-1.5 py-1">H1 (m)</th>
                <th className="border px-1.5 py-1">Lx (m)</th>
                <th className="border px-1.5 py-1">Ly (m)</th>
                <th className="border px-1.5 py-1">D (m)</th>
                <th className="border px-1.5 py-1">Cọc</th>
                <th className="border px-1.5 py-1">Giếng sâu</th>
                <th className="border px-1.5 py-1">L_giếng</th>
                <th className="border px-1.5 py-1">I_f (kA)</th>
                <th className="border px-1.5 py-1">t_s (s)</th>
                <th className="border px-1.5 py-1 text-center">Xóa</th>
              </tr>
            </thead>
            <tbody>
              {/* Primary site row */}
              <tr className="bg-blue-50/40 font-semibold">
                <td className="border p-0.5"><input className="w-16 bg-amber-50 px-1 py-0.5" value={String(inputs.turbine_id ?? "TB1")} onChange={(e) => onChangeInputs({ ...inputs, turbine_id: e.target.value })} /></td>
                <td className="border p-0.5">
                  <select className="bg-amber-50 px-1 py-0.5" value={currentMode} onChange={(e) => onChangeInputs({ ...inputs, design_mode: e.target.value })}>
                    <option value="onshore_ring_square_grid">Onshore WTG</option>
                    <option value="nearshore_high_pile">Nearshore</option>
                    <option value="offshore_monopile_jacket">Offshore</option>
                    <option value="substation_ieee80">TBA IEEE80</option>
                  </select>
                </td>
                <td className="border p-0.5"><input type="number" className="w-14 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(inputs.rho_1_ohm_m ?? 250)} onChange={(e) => onChangeInputs({ ...inputs, rho_1_ohm_m: Number(e.target.value) })} /></td>
                <td className="border p-0.5"><input type="number" className="w-14 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(inputs.rho_2_ohm_m ?? 120)} onChange={(e) => onChangeInputs({ ...inputs, rho_2_ohm_m: Number(e.target.value) })} /></td>
                <td className="border p-0.5"><input type="number" step="0.5" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(inputs.h_layer1_m ?? 5)} onChange={(e) => onChangeInputs({ ...inputs, h_layer1_m: Number(e.target.value) })} /></td>
                <td className="border p-0.5"><input type="number" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(inputs.L_x_m ?? 22)} onChange={(e) => onChangeInputs({ ...inputs, L_x_m: Number(e.target.value) })} /></td>
                <td className="border p-0.5"><input type="number" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(inputs.L_y_m ?? 22)} onChange={(e) => onChangeInputs({ ...inputs, L_y_m: Number(e.target.value) })} /></td>
                <td className="border p-0.5"><input type="number" step="0.2" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(inputs.D_spacing_m ?? 4.4)} onChange={(e) => onChangeInputs({ ...inputs, D_spacing_m: Number(e.target.value) })} /></td>
                <td className="border p-0.5"><input type="number" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(inputs.n_rods ?? 8)} onChange={(e) => onChangeInputs({ ...inputs, n_rods: Number(e.target.value) })} /></td>
                <td className="border p-0.5"><input type="number" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(inputs.n_deep_wells ?? 1)} onChange={(e) => onChangeInputs({ ...inputs, n_deep_wells: Number(e.target.value) })} /></td>
                <td className="border p-0.5"><input type="number" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(inputs.L_well_m ?? 30)} onChange={(e) => onChangeInputs({ ...inputs, L_well_m: Number(e.target.value) })} /></td>
                <td className="border p-0.5"><input type="number" step="0.5" className="w-14 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(inputs.I_fault_kA ?? 5)} onChange={(e) => onChangeInputs({ ...inputs, I_fault_kA: Number(e.target.value) })} /></td>
                <td className="border p-0.5"><input type="number" step="0.05" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(inputs.t_s_s ?? 0.5)} onChange={(e) => onChangeInputs({ ...inputs, t_s_s: Number(e.target.value) })} /></td>
                <td className="border p-0.5 text-center text-[10px] text-blue-700">Chính</td>
              </tr>
              {extraSites.map((st, idx) => (
                <tr key={idx}>
                  <td className="border p-0.5"><input className="w-16 bg-amber-50 px-1 py-0.5" value={String(st.site_id ?? "")} onChange={(e) => updateSite(idx, "site_id", e.target.value)} /></td>
                  <td className="border p-0.5">
                    <select className="bg-amber-50 px-1 py-0.5" value={String(st.design_mode ?? "wtg_foundation")} onChange={(e) => updateSite(idx, "design_mode", e.target.value)}>
                      <option value="wtg_foundation">WTG</option>
                      <option value="substation_grid">TBA</option>
                    </select>
                  </td>
                  <td className="border p-0.5"><input type="number" className="w-14 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(st.rho_1_ohm_m ?? 250)} onChange={(e) => updateSite(idx, "rho_1_ohm_m", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" className="w-14 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(st.rho_2_ohm_m ?? 120)} onChange={(e) => updateSite(idx, "rho_2_ohm_m", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="0.5" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(st.h_layer1_m ?? 5)} onChange={(e) => updateSite(idx, "h_layer1_m", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(st.L_x_m ?? 22)} onChange={(e) => updateSite(idx, "L_x_m", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(st.L_y_m ?? 22)} onChange={(e) => updateSite(idx, "L_y_m", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="0.2" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(st.D_spacing_m ?? 4.4)} onChange={(e) => updateSite(idx, "D_spacing_m", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(st.n_rods ?? 8)} onChange={(e) => updateSite(idx, "n_rods", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(st.n_deep_wells ?? 1)} onChange={(e) => updateSite(idx, "n_deep_wells", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(st.L_well_m ?? 30)} onChange={(e) => updateSite(idx, "L_well_m", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="0.5" className="w-14 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(st.I_fault_kA ?? 5)} onChange={(e) => updateSite(idx, "I_fault_kA", Number(e.target.value))} /></td>
                  <td className="border p-0.5"><input type="number" step="0.05" className="w-12 bg-amber-50 px-1 py-0.5 text-right font-mono" value={Number(st.t_s_s ?? 0.5)} onChange={(e) => updateSite(idx, "t_s_s", Number(e.target.value))} /></td>
                  <td className="border p-0.5 text-center">
                    <button onClick={() => removeSite(idx)} className="rounded px-1.5 py-0.5 text-red-600 hover:bg-red-50">✕</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  // === Universal Full-Parameter Editor (WB01..WB05, WB09, WB10) ===
  const scalarEntries = Object.entries(inputs).filter(([, v]) => typeof v !== "object" || v === null);

  return (
    <div className="border-b-2 border-blue-500 bg-blue-50/40 px-4 py-3 text-xs">
      <div className="mb-2 flex items-center justify-between">
        <div>
          <span className="font-bold text-blue-950">
            Tùy chỉnh Toàn bộ Thông số Đầu vào ({wbId} — {scalarEntries.length} tham số)
          </span>
          <span className="ml-2 text-[11px] text-slate-600">
            Mọi thay đổi tự động tính lại toàn bộ Sheet, Biểu đồ ECharts &amp; Hình vẽ SVG.
          </span>
        </div>
        <button onClick={onClose} className="rounded border border-slate-300 bg-white px-2 py-1 text-slate-600 hover:bg-slate-100">
          Thu gọn ✕
        </button>
      </div>
      <div className="grid max-h-60 grid-cols-2 gap-1.5 overflow-y-auto sm:grid-cols-3 lg:grid-cols-5">
        {scalarEntries.map(([k, val]) => (
          <label key={k} className="flex flex-col rounded border border-blue-200 bg-white px-2 py-1">
            <span className="truncate text-[10px] font-medium text-slate-500" title={k}>
              {FIELD_LABELS_VI[k] || k}
            </span>
            {typeof val === "boolean" ? (
              <select
                className="mt-0.5 bg-amber-50 px-1 py-0.5 text-[11px] font-semibold"
                value={val ? "true" : "false"}
                onChange={(e) => onChangeInputs({ ...inputs, [k]: e.target.value === "true" })}
              >
                <option value="true">Có (True)</option>
                <option value="false">Không (False)</option>
              </select>
            ) : typeof val === "number" || val === null ? (
              <input
                type="number"
                step="any"
                placeholder="Mặc định"
                className="mt-0.5 bg-amber-50 px-1 py-0.5 font-mono text-[11px] font-semibold text-slate-900"
                value={val === null ? "" : val}
                onChange={(e) => {
                  const raw = e.target.value;
                  onChangeInputs({ ...inputs, [k]: raw === "" ? null : Number(raw) });
                }}
              />
            ) : (
              <input
                type="text"
                className="mt-0.5 bg-amber-50 px-1 py-0.5 font-mono text-[11px] font-semibold text-slate-900"
                value={String(val)}
                onChange={(e) => onChangeInputs({ ...inputs, [k]: e.target.value })}
              />
            )}
          </label>
        ))}
      </div>
    </div>
  );
}
