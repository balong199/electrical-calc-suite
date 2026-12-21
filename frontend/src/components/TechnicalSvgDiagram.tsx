"use client";

import React from "react";

interface TechnicalSvgDiagramProps {
  diagramType?: string | null;
  params?: Record<string, unknown>;
}

export default function TechnicalSvgDiagram({
  diagramType,
  params = {},
}: TechnicalSvgDiagramProps) {
  const num = (k: string, fb: number) => Number(params[k] ?? fb);
  const str = (k: string, fb: string) => String(params[k] ?? fb);

  if (diagramType === "cable_cross_section") {
    const rc = num("r_c", 25);
    const ri = num("r_i", 52);
    const rs = num("r_s", 54.5);
    const scale = 72 / Math.max(rs + 10, 40);
    return (
      <svg viewBox="0 0 460 200" className="w-full h-48 bg-slate-50 rounded-lg border border-slate-200">
        <text x="14" y="20" fontSize="11" fontWeight="700" fill="#1e3a8a">MẶT CẮT CÁP NGẦM XLPE ({num("Un_kV", 500)} kV)</text>
        <circle cx="135" cy="108" r={Math.min(78, (rs + 8) * scale)} fill="#1e293b" stroke="#0f172a" strokeWidth="2" />
        <circle cx="135" cy="108" r={Math.min(70, rs * scale)} fill="#94a3b8" stroke="#475569" strokeWidth="1.5" />
        <circle cx="135" cy="108" r={Math.min(62, ri * scale)} fill="#e0f2fe" stroke="#0284c7" strokeWidth="1.5" />
        <circle cx="135" cy="108" r={Math.max(12, Math.min(34, rc * scale))} fill="#d97706" stroke="#92400e" strokeWidth="1.5" />
        <line x1="135" y1="108" x2="255" y2="62" stroke="#92400e" strokeDasharray="3 2" />
        <text x="260" y="65" fontSize="10" fill="#0f172a">Ruột dẫn: r_c = {rc} mm</text>
        <line x1="175" y1="90" x2="255" y2="95" stroke="#0284c7" strokeDasharray="3 2" />
        <text x="260" y="98" fontSize="10" fill="#0f172a">Cách điện XLPE: r_i = {ri} mm</text>
        <line x1="190" y1="115" x2="255" y2="128" stroke="#475569" strokeDasharray="3 2" />
        <text x="260" y="131" fontSize="10" fill="#0f172a">Màn chắn/Vỏ: r_s = {rs} mm</text>
        <rect x="255" y="148" width="188" height="36" rx="5" fill="#eff6ff" stroke="#93c5fd" />
        <text x="264" y="164" fontSize="10" fontWeight="700" fill="#1d4ed8">Zc = {num("Zc", 28.68)} Ω</text>
        <text x="264" y="178" fontSize="10" fontWeight="700" fill="#047857">Qc tổng = {num("Qc", 299.47)} MVAr</text>
      </svg>
    );
  }

  if (diagramType === "jtube_cable") {
    const depth = num("burial_depth_m", 1.5);
    const gap = num("j_tube_gap", 0);
    const iAmp = num("I_amp", 1200);
    const iLoad = num("I_load", 950);
    return (
      <svg viewBox="0 0 460 200" className="w-full h-48 bg-slate-50 rounded-lg border border-slate-200">
        <text x="14" y="20" fontSize="11" fontWeight="700" fill="#1e3a8a">
          {gap > 0 ? `MẶT CẮT CÁP BIỂN TRONG ỐNG J-TUBE (KHE KHÍ ${gap} mm)` : `MẶT CẮT HÀO CÁP NGẦM CHÔN ĐẤT (ĐỘ SÂU L = ${depth} m)`}
        </text>
        <rect x="20" y="45" width="210" height="135" fill="#fef3c7" stroke="#d97706" strokeWidth="1.2" />
        <line x1="14" y1="45" x2="236" y2="45" stroke="#15803d" strokeWidth="3" />
        <text x="26" y="40" fontSize="9" fill="#15803d">Mặt đất tự nhiên (T_amb)</text>
        {gap > 0 && <circle cx="125" cy="128" r="38" fill="#e2e8f0" stroke="#334155" strokeWidth="3" />}
        <circle cx="125" cy="128" r="22" fill="#1e293b" />
        <circle cx="125" cy="128" r="10" fill="#f59e0b" />
        <line x1="65" y1="45" x2="65" y2="128" stroke="#dc2626" strokeWidth="1.2" strokeDasharray="3 2" />
        <text x="26" y="92" fontSize="10" fontWeight="700" fill="#dc2626">L = {depth} m</text>
        <rect x="250" y="48" width="194" height="128" rx="6" fill="#ffffff" stroke="#cbd5e1" />
        <text x="262" y="70" fontSize="10" fontWeight="700" fill="#0f172a">Tóm tắt Nhiệt IEC 60287</text>
        <text x="262" y="95" fontSize="11" fill="#1d4ed8" fontWeight="700">I_amp = {iAmp} A</text>
        <text x="262" y="116" fontSize="11" fill="#334155">I_load = {iLoad} A</text>
        <text x="262" y="138" fontSize="11" fill={num("theta_op", 70) <= 90 ? "#15803d" : "#dc2626"} fontWeight="700">θ_op = {num("theta_op", 70)} °C</text>
        <text x="262" y="160" fontSize="9.5" fill="#64748b">Đường kính D_e = {num("d_outer_mm", 116)} mm</text>
      </svg>
    );
  }

  if (diagramType === "trefoil_cleat") {
    const form = str("formation", "trefoil");
    const F = num("F_trefoil", 11.08);
    return (
      <svg viewBox="0 0 460 200" className="w-full h-48 bg-slate-50 rounded-lg border border-slate-200">
        <text x="14" y="20" fontSize="11" fontWeight="700" fill="#1e3a8a">BỐ TRÍ KẸP CÁP & LỰC ĐIỆN ĐỘNG IEC 61914 ({form.toUpperCase()})</text>
        {form === "trefoil" ? (
          <g>
            <polygon points="130,62 90,132 170,132" fill="none" stroke="#94a3b8" strokeDasharray="4 2" />
            <circle cx="130" cy="72" r="24" fill="#ef4444" fillOpacity="0.2" stroke="#dc2626" strokeWidth="2.5" />
            <circle cx="102" cy="122" r="24" fill="#f59e0b" fillOpacity="0.2" stroke="#d97706" strokeWidth="2.5" />
            <circle cx="158" cy="122" r="24" fill="#2563eb" fillOpacity="0.2" stroke="#1d4ed8" strokeWidth="2.5" />
            <text x="125" y="76" fontSize="11" fontWeight="700" fill="#b91c1c">A</text>
            <text x="97" y="126" fontSize="11" fontWeight="700" fill="#b45309">B</text>
            <text x="153" y="126" fontSize="11" fontWeight="700" fill="#1e40af">C</text>
          </g>
        ) : (
          <g>
            <circle cx="66" cy="108" r="22" fill="#ef4444" fillOpacity="0.2" stroke="#dc2626" strokeWidth="2.5" />
            <circle cx="130" cy="108" r="22" fill="#f59e0b" fillOpacity="0.2" stroke="#d97706" strokeWidth="2.5" />
            <circle cx="194" cy="108" r="22" fill="#2563eb" fillOpacity="0.2" stroke="#1d4ed8" strokeWidth="2.5" />
            <text x="61" y="112" fontSize="11" fontWeight="700" fill="#b91c1c">A</text>
            <text x="125" y="112" fontSize="11" fontWeight="700" fill="#b45309">B</text>
            <text x="189" y="112" fontSize="11" fontWeight="700" fill="#1e40af">C</text>
          </g>
        )}
        <rect x="248" y="44" width="196" height="132" rx="6" fill="#ffffff" stroke="#cbd5e1" />
        <text x="258" y="68" fontSize="10.5" fontWeight="700" fill="#0f172a">Lực & Nhiệt Ngắn mạch</text>
        <text x="258" y="92" fontSize="11" fill="#1d4ed8" fontWeight="700">I_AD Ruột = {num("I_AD", 42.925)} kA</text>
        <text x="258" y="114" fontSize="11" fill="#7c3aed" fontWeight="700">I_SC Vỏ/Màn = {num("I_SC_sheath", 10.32)} kA</text>
        <text x="258" y="138" fontSize="11" fill="#dc2626" fontWeight="700">F_trefoil = {F} kN/m</text>
        <text x="258" y="158" fontSize="9.5" fill="#64748b">Khoảng cách pha S = {num("S_phase_m", 0.1)} m</text>
      </svg>
    );
  }

  if (diagramType === "earthing_grid") {
    const Lx = num("L_x", 22);
    const Ly = num("L_y", 22);
    const wells = num("n_wells", 1);
    return (
      <svg viewBox="0 0 460 200" className="w-full h-48 bg-slate-50 rounded-lg border border-slate-200">
        <text x="14" y="20" fontSize="11" fontWeight="700" fill="#1e3a8a">SƠ ĐỒ LƯỚI TIẾP ĐỊA MÓNG TUABIN / TBA ({Lx}m × {Ly}m)</text>
        <rect x="35" y="40" width="140" height="140" fill="#dcfce7" stroke="#15803d" strokeWidth="2" />
        {[1, 2, 3].map((i) => (
          <g key={i}>
            <line x1={35 + i * 35} y1="40" x2={35 + i * 35} y2="180" stroke="#16a34a" strokeWidth="1.2" />
            <line x1="35" y1={40 + i * 35} x2="175" y2={40 + i * 35} stroke="#16a34a" strokeWidth="1.2" />
          </g>
        ))}
        <circle cx="105" cy="110" r="24" fill="#94a3b8" fillOpacity="0.4" stroke="#334155" strokeWidth="2" />
        <text x="87" y="114" fontSize="10" fontWeight="700" fill="#0f172a">Móng</text>
        {wells > 0 && (
          <g>
            <circle cx="195" cy="110" r="8" fill="#2563eb" />
            <line x1="175" y1="110" x2="187" y2="110" stroke="#2563eb" strokeWidth="2" />
            <text x="186" y="132" fontSize="9" fill="#1d4ed8">{wells} Giếng</text>
          </g>
        )}
        <rect x="242" y="44" width="204" height="132" rx="6" fill="#ffffff" stroke="#cbd5e1" />
        <text x="254" y="68" fontSize="10.5" fontWeight="700" fill="#0f172a">Kiểm tra IEEE Std 80-2013</text>
        <text x="254" y="94" fontSize="11" fill="#15803d" fontWeight="700">R_g tổng = {num("R_g", 2.5)} Ω</text>
        <text x="254" y="118" fontSize="11" fill={num("E_m", 0) <= num("U_tx", 500) ? "#15803d" : "#dc2626"} fontWeight="700">Em = {num("E_m", 0)} V vs U_tx = {num("U_tx", 459.3)} V</text>
        <text x="254" y="142" fontSize="10" fill="#475569">Bước lưới D = {num("D", 4.4)} m</text>
      </svg>
    );
  }

  if (diagramType === "ohl_catenary") {
    const L = num("span_L", 120);
    const f = num("sag_m", 3.5);
    const H = num("H_attach", 14);
    const Hg = num("H_ground", 10.5);
    const sagPx = Math.min(62, Math.max(18, f * 9));
    return (
      <svg viewBox="0 0 460 200" className="w-full h-48 bg-slate-50 rounded-lg border border-slate-200">
        <text x="14" y="20" fontSize="11" fontWeight="700" fill="#1e3a8a">MẶT CẮT ĐỘ VÕNG CARDANO & KHOẢNG CÁCH ĐẤT (L = {L} m)</text>
        {/* Ground */}
        <line x1="20" y1="175" x2="440" y2="175" stroke="#15803d" strokeWidth="3" />
        {/* Left & Right Towers */}
        <path d="M55,175 L65,55 L75,175 M52,70 L78,70" stroke="#334155" strokeWidth="2.2" fill="none" />
        <path d="M375,175 L385,55 L395,175 M372,70 L398,70" stroke="#334155" strokeWidth="2.2" fill="none" />
        {/* Catenary Curve */}
        <path d={`M65,70 Q225,${70 + sagPx * 2} 385,70`} stroke="#dc2626" strokeWidth="2.5" fill="none" />
        <line x1="65" y1="70" x2="385" y2="70" stroke="#94a3b8" strokeDasharray="4 3" />
        {/* Sag & Clearance Arrows */}
        <line x1="225" y1="70" x2="225" y2={70 + sagPx} stroke="#2563eb" strokeWidth="1.8" />
        <text x="232" y={70 + sagPx / 2 + 4} fontSize="10" fontWeight="700" fill="#1d4ed8">f = {f} m</text>
        <line x1="225" y1={70 + sagPx} x2="225" y2="175" stroke="#15803d" strokeWidth="1.8" strokeDasharray="3 2" />
        <text x="232" y="152" fontSize="10" fontWeight="700" fill="#15803d">H_đất = {Hg} m (H_treo={H}m)</text>
        <text x="24" y="44" fontSize="9.5" fill="#475569">Chuỗi cách điện: {num("n_do", 8)} bát đỡ / {num("n_neo", 9)} bát néo · R_ht = {num("R_ht", 10)} Ω</text>
      </svg>
    );
  }

  // Generic single-line / schematic SVG for WB04, WB05, WB06, WB07, WB10
  return (
    <svg viewBox="0 0 460 185" className="w-full h-44 bg-slate-50 rounded-lg border border-slate-200">
      <text x="14" y="22" fontSize="11" fontWeight="700" fill="#1e3a8a">
        SƠ ĐỒ NGUYÊN LÝ & THÔNG SỐ CHÍNH ({diagramType?.toUpperCase() || "SCHEMATIC"})
      </text>
      <rect x="26" y="55" width="96" height="62" rx="8" fill="#dbeafe" stroke="#2563eb" strokeWidth="2" />
      <text x="40" y="84" fontSize="10.5" fontWeight="700" fill="#1e40af">NGUỒN / WTG</text>
      <text x="40" y="100" fontSize="9.5" fill="#334155">Đầu vào chuẩn SI</text>
      <line x1="122" y1="86" x2="180" y2="86" stroke="#334155" strokeWidth="2.5" />
      <rect x="180" y="55" width="104" height="62" rx="8" fill="#fef9c3" stroke="#d97706" strokeWidth="2" />
      <text x="192" y="84" fontSize="10.5" fontWeight="700" fill="#92400e">MẠNG / THIẾT BỊ</text>
      <text x="192" y="100" fontSize="9.5" fill="#334155">Cáp · MBA · SVL/CSV</text>
      <line x1="284" y1="86" x2="340" y2="86" stroke="#334155" strokeWidth="2.5" />
      <rect x="340" y="55" width="96" height="62" rx="8" fill="#dcfce7" stroke="#16a34a" strokeWidth="2" />
      <text x="354" y="84" fontSize="10.5" fontWeight="700" fill="#166534">POC / ĐẦU RA</text>
      <text x="354" y="100" fontSize="9.5" fill="#334155">Kiểm tra QCVN</text>
      <text x="26" y="152" fontSize="10" fill="#334155" fontFamily="monospace">
        {Object.entries(params).slice(0, 5).map(([k, v]) => `${k}=${v}`).join("  |  ")}
      </text>
    </svg>
  );
}
