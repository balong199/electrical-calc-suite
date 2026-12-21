"use client";

import React from "react";
import type { ModuleCalcResponse, WorkbookId } from "@/types/suite";

interface SingleLineDiagramSvgProps {
  wbId: WorkbookId;
  inputs: Record<string, unknown>;
  result: ModuleCalcResponse;
  compact?: boolean;
}

function statusColor(status: string | undefined) {
  if (status === "FAIL") return { stroke: "#dc2626", fill: "#fee2e2", text: "#991b1b", badge: "#dc2626" };
  if (status === "WARN") return { stroke: "#d97706", fill: "#fef3c7", text: "#92400e", badge: "#d97706" };
  return { stroke: "#16a34a", fill: "#dcfce7", text: "#166534", badge: "#16a34a" };
}

function StatusBadge({ x, y, status }: { x: number; y: number; status: string }) {
  const c = statusColor(status);
  return (
    <g transform={`translate(${x}, ${y})`}>
      <rect x={0} y={0} width={44} height={16} rx={4} fill={c.badge} />
      <text x={22} y={11.5} textAnchor="middle" fontSize={9} fontWeight="bold" fill="#ffffff" fontFamily="monospace">
        {status}
      </text>
    </g>
  );
}

/**
 * WB01: IEC 60287-1-1 Fig.1 Cable Cross-Section + Carson Earth Return Depth De + EMTP Pi-Model
 */
function SldWB01({ inputs, result }: { inputs: Record<string, unknown>; result: ModuleCalcResponse }) {
  const o = result.outputs as Record<string, unknown>;
  const rc = Number(inputs.r_c_mm ?? 25);
  const ri = Number(inputs.r_i_mm ?? 52);
  const rs = Number(inputs.r_screen_mm ?? 54.5);
  const unKv = Number(inputs.Un_kV ?? 500);
  const scale = 68 / Math.max(rs + 10, 40);

  return (
    <svg viewBox="0 0 880 315" className="w-full h-auto bg-white">
      <rect x={0} y={0} width={880} height={34} fill="#0f172a" />
      <text x={14} y={21} fontSize={11.5} fontWeight="bold" fill="#f8fafc">
        WB01 — MẶT CẮT CÁP XLPE (IEC 60287-1-1) &amp; MÔ HÌNH Π / SÓNG TRUYỀN EMTP ({unKv} kV · {String(inputs.n_circuits ?? 1)} MẠCH × {String(inputs.L_km ?? 10)} km)
      </text>
      <StatusBadge x={822} y={9} status={result.overall_status} />

      {/* LEFT PANEL: Concentric Cross-Section + Carson Earth Return */}
      <rect x={14} y={44} width={386} height={258} rx={8} fill="#f8fafc" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={26} y={62} fontSize={10} fontWeight="bold" fill="#1e3a8a">
        1. CẤU TRÚC ĐỒNG TÂM &amp; MẶT ĐẤT CARSON–POLLACZEK
      </text>

      {/* Concentric rings */}
      <g transform="translate(115, 146)">
        <circle cx={0} cy={0} r={Math.min(72, (rs + 8) * scale)} fill="#1e293b" stroke="#0f172a" strokeWidth={2} />
        <circle cx={0} cy={0} r={Math.min(64, rs * scale)} fill="#94a3b8" stroke="#475569" strokeWidth={1.5} />
        <circle cx={0} cy={0} r={Math.min(56, ri * scale)} fill="#e0f2fe" stroke="#0284c7" strokeWidth={1.5} />
        <circle cx={0} cy={0} r={Math.max(14, Math.min(34, rc * scale))} fill="#d97706" stroke="#92400e" strokeWidth={1.5} />
        {/* Electric field radial arrows inside XLPE */}
        {[0, 90, 180, 270].map((deg) => (
          <line
            key={deg}
            x1={Math.cos((deg * Math.PI) / 180) * 18}
            y1={Math.sin((deg * Math.PI) / 180) * 18}
            x2={Math.cos((deg * Math.PI) / 180) * 44}
            y2={Math.sin((deg * Math.PI) / 180) * 44}
            stroke="#0284c7"
            strokeWidth={1}
            strokeDasharray="2 2"
          />
        ))}
        <text x={0} y={4} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#fff">
          {String(inputs.conductor_material ?? "Cu")}
        </text>
      </g>

      {/* Radial dimension callouts */}
      <g fontSize={9} fontFamily="monospace" fill="#0f172a">
        <line x1={122} y1={142} x2={212} y2={92} stroke="#92400e" strokeDasharray="3 2" />
        <text x={216} y={95} fontWeight="bold" fill="#92400e">Ruột: r_c = {rc} mm</text>

        <line x1={154} y1={134} x2={212} y2={122} stroke="#0284c7" strokeDasharray="3 2" />
        <text x={216} y={125} fontWeight="bold" fill="#0369a1">XLPE: r_i = {ri} mm (εr={String(inputs.eps_r ?? 2.5)})</text>

        <line x1={172} y1={146} x2={212} y2={152} stroke="#475569" strokeDasharray="3 2" />
        <text x={216} y={155} fontWeight="bold" fill="#334155">Màn chắn: r_s = {rs} mm</text>

        <line x1={178} y1={170} x2={212} y2={182} stroke="#0f172a" strokeDasharray="3 2" />
        <text x={216} y={185} fill="#0f172a">Vỏ HDPE bọc ngoài</text>
      </g>

      {/* Carson Earth Return Depth Plane */}
      <line x1={28} y1={246} x2={384} y2={246} stroke="#15803d" strokeWidth={2} strokeDasharray="6 3" />
      <line x1={115} y1={218} x2={115} y2={246} stroke="#dc2626" strokeWidth={1.3} />
      <text x={28} y={264} fontSize={9} fontWeight="bold" fill="#166534" fontFamily="monospace">
        Mặt về đất Carson: De = 658.5√(ρ/f) = {String(o.De_m)} m (ρ={String(inputs.rho_soil_ohm_m)} Ω·m)
      </text>
      <text x={28} y={282} fontSize={9} fill="#334155" fontFamily="monospace">
        Thứ tự không: R0 = {String(o.R0_ohm_km)} Ω/km | X0 = {String(o.X0_ohm_km)} Ω/km
      </text>

      {/* RIGHT PANEL: Equivalent Pi-Model & Travelling Wave */}
      <rect x={412} y={44} width={454} height={258} rx={8} fill="#ffffff" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={424} y={62} fontSize={10} fontWeight="bold" fill="#1e3a8a">
        2. SƠ ĐỒ TƯƠNG ĐƯƠNG MÔ HÌNH Π &amp; SÓNG TRUYỀN (EMTP / BERGERON)
      </text>

      {/* Pi-Model Circuit Drawing */}
      <g transform="translate(432, 84)">
        {/* Left Bus */}
        <line x1={10} y1={10} x2={10} y2={88} stroke="#0f172a" strokeWidth={4} />
        <text x={10} y={4} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#0f172a">ĐẦU</text>
        {/* Main series line */}
        <line x1={10} y1={34} x2={116} y2={34} stroke="#1d4ed8" strokeWidth={2.5} />
        {/* Series R1 + jX1 box */}
        <rect x={116} y={18} width={174} height={32} rx={5} fill="#eff6ff" stroke="#1d4ed8" strokeWidth={1.8} />
        <text x={203} y={32} textAnchor="middle" fontSize={9} fontWeight="bold" fill="#1e3a8a" fontFamily="monospace">
          Z1 = R1 + jX1
        </text>
        <text x={203} y={44} textAnchor="middle" fontSize={8.5} fill="#0f172a" fontFamily="monospace">
          {String(o.R1_ohm_km)} + j{String(o.X1_ohm_km)} Ω/km
        </text>
        <line x1={290} y1={34} x2={398} y2={34} stroke="#1d4ed8" strokeWidth={2.5} />
        {/* Right Bus */}
        <line x1={398} y1={10} x2={398} y2={88} stroke="#0f172a" strokeWidth={4} />
        <text x={398} y={4} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#0f172a">CUỐI</text>

        {/* Left & Right Shunt Capacitances jwC1/2 */}
        {[64, 344].map((cx, i) => (
          <g key={i}>
            <line x1={cx} y1={34} x2={cx} y2={62} stroke="#0284c7" strokeWidth={2} />
            <line x1={cx - 12} y1={62} x2={cx + 12} y2={62} stroke="#0284c7" strokeWidth={2.5} />
            <line x1={cx - 12} y1={70} x2={cx + 12} y2={70} stroke="#0284c7" strokeWidth={2.5} />
            <line x1={cx} y1={70} x2={cx} y2={90} stroke="#0284c7" strokeWidth={2} />
            {/* Ground */}
            <line x1={cx - 10} y1={90} x2={cx + 10} y2={90} stroke="#334155" strokeWidth={1.6} />
            <line x1={cx - 6} y1={94} x2={cx + 6} y2={94} stroke="#334155" strokeWidth={1.2} />
            <text x={cx} y={106} textAnchor="middle" fontSize={8} fontWeight="bold" fill="#0369a1" fontFamily="monospace">
              C1/2 ({String(o.C1_uF_km)} μF/km)
            </text>
          </g>
        ))}
        <text x={203} y={76} textAnchor="middle" fontSize={8.5} fill="#64748b" fontFamily="monospace">
          L1 = {String(o.L1_mH_km)} mH/km · B1 = {String(o.B1_uS_km)} μS/km
        </text>
      </g>

      {/* Travelling Wave & Reactive Summary Cards */}
      <g transform="translate(424, 206)" fontFamily="monospace">
        <rect x={0} y={0} width={210} height={84} rx={6} fill="#f5f3ff" stroke="#7c3aed" strokeWidth={1.3} />
        <text x={10} y={17} fontSize={9.5} fontWeight="bold" fill="#5b21b6">SÓNG TRUYỀN (EMTP)</text>
        <text x={10} y={36} fontSize={10} fontWeight="bold" fill="#0f172a">Zc = {String(o.Zc_ohm)} Ω</text>
        <text x={10} y={53} fontSize={9.5} fill="#334155">τ = {String(o.tau_us)} μs (v = {String(o.v_km_ms)} km/ms)</text>
        <text x={10} y={71} fontSize={9.5} fontWeight="bold" fill="#6d28d9">SIL = {String(o.SIL_MW)} MW</text>

        <rect x={220} y={0} width={210} height={84} rx={6} fill={statusColor(result.checks[0]?.status).fill} fillOpacity={0.5} stroke={statusColor(result.checks[0]?.status).stroke} strokeWidth={1.3} />
        <text x={230} y={17} fontSize={9.5} fontWeight="bold" fill="#0f172a">CÔNG SUẤT ĐIỆN DUNG</text>
        <StatusBadge x={378} y={6} status={result.checks[0]?.status || "PASS"} />
        <text x={230} y={38} fontSize={10.5} fontWeight="bold" fill="#1d4ed8">Qc = {String(o.Qc_total_MVAr)} MVAr</text>
        <text x={230} y={56} fontSize={9.5} fill="#0f766e">Ic tổng = {String(o.Ic_total_A)} A</text>
        <text x={230} y={72} fontSize={8.5} fill="#475569">({String(o.Ic_per_circuit_A)} A/mạch)</text>
      </g>
    </svg>
  );
}

/**
 * WB02: IEC 60287-2-1 Trench / Offshore J-Tube Cross-Section + IEC 60287 Thermal Ladder Network
 */
function SldWB02({ inputs, result }: { inputs: Record<string, unknown>; result: ModuleCalcResponse }) {
  const o = result.outputs as Record<string, unknown>;
  const depth = Number(inputs.burial_depth_m ?? 1.5);
  const gap = Number(inputs.j_tube_air_gap_mm ?? 0);
  const isJtube = gap > 0;
  const util = Math.min(130, Number(o.utilization_pct ?? 0));
  const st = result.overall_status;
  const sc = statusColor(st);

  return (
    <svg viewBox="0 0 880 325" className="w-full h-auto bg-white">
      <rect x={0} y={0} width={880} height={34} fill="#0f172a" />
      <text x={14} y={21} fontSize={11.5} fontWeight="bold" fill="#f8fafc">
        WB02 — MẶT CẮT LẮP ĐẶT &amp; MẠCH NHIỆT TƯƠNG ĐƯƠNG IEC 60287-1-1 / 2-1 ({String(inputs.Un_kV ?? 220)} kV · {isJtube ? "J-TUBE BIỂN" : "CHÔN ĐẤT"})
      </text>
      <StatusBadge x={822} y={9} status={st} />

      {/* LEFT PANEL: Trench + Kennelly Mirror OR Offshore J-Tube */}
      <rect x={14} y={44} width={310} height={268} rx={8} fill="#f8fafc" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={24} y={62} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
        {isJtube ? "1. MẶT CẮT ỐNG J-TUBE CÁP BIỂN (IEC 60287)" : "1. HÀO CÁP & ẢNH GƯƠNG KENNELLY (2·L_b)"}
      </text>

      {isJtube ? (
        <g transform="translate(26, 74)">
          <rect x={0} y={0} width={286} height={186} rx={6} fill="#e0f2fe" stroke="#0284c7" strokeWidth={1.2} />
          <text x={143} y={18} textAnchor="middle" fontSize={9} fontWeight="bold" fill="#0369a1">
            Môi trường Biển / Khí quyển (T_amb = {String(inputs.T_amb_C)}°C)
          </text>
          {/* Steel J-Tube */}
          <circle cx={143} cy={104} r={66} fill="#cbd5e1" stroke="#334155" strokeWidth={5} />
          {/* Air Gap */}
          <circle cx={143} cy={104} r={54} fill="#fefce8" stroke="#ca8a04" strokeWidth={1.2} strokeDasharray="4 2" />
          {/* Cable */}
          <circle cx={143} cy={104} r={30} fill="#1e293b" stroke="#0f172a" strokeWidth={2} />
          <circle cx={143} cy={104} r={14} fill="#f59e0b" />
          <text x={143} y={108} textAnchor="middle" fontSize={9} fontWeight="bold" fill="#fff">
            {String(inputs.conductor_material ?? "Cu")}
          </text>
          <text x={143} y={178} textAnchor="middle" fontSize={9} fontWeight="bold" fill="#92400e" fontFamily="monospace">
            Khe khí J-Tube = {gap} mm | D_e = {String(inputs.d_outer_mm)} mm
          </text>
        </g>
      ) : (
        <g transform="translate(26, 74)">
          {/* Air above ground */}
          <rect x={0} y={0} width={286} height={36} fill="#e0f2fe" />
          {/* Ground surface */}
          <line x1={0} y1={36} x2={286} y2={36} stroke="#15803d" strokeWidth={3} />
          <text x={8} y={24} fontSize={9} fontWeight="bold" fill="#166534">
            Mặt đất đẳng nhiệt T_amb = {String(inputs.T_amb_C)}°C
          </text>
          {/* Soil block */}
          <rect x={0} y={36} width={286} height={150} fill="#fef3c7" stroke="#d97706" strokeWidth={1} />
          {/* Real Cable */}
          <circle cx={154} cy={104} r={22} fill="#1e293b" stroke="#0f172a" strokeWidth={2} />
          <circle cx={154} cy={104} r={10} fill="#f59e0b" />
          {/* Depth arrow */}
          <line x1={68} y1={36} x2={68} y2={104} stroke="#dc2626" strokeWidth={1.6} />
          <line x1={62} y1={104} x2={132} y2={104} stroke="#dc2626" strokeWidth={1} strokeDasharray="3 2" />
          <text x={10} y={76} fontSize={9.5} fontWeight="bold" fill="#dc2626" fontFamily="monospace">
            L_b={depth}m
          </text>
          {/* Mirror Image Cable (Kennelly) */}
          <circle cx={154} cy={162} r={14} fill="none" stroke="#64748b" strokeWidth={1.5} strokeDasharray="3 2" />
          <text x={174} y={166} fontSize={8.5} fill="#475569" fontFamily="monospace">
            Ảnh gương (2·L_b)
          </text>
          <text x={8} y={180} fontSize={8.5} fontWeight="bold" fill="#92400e" fontFamily="monospace">
            Đất: ρ_T={String(inputs.rho_T_K_m_W)} K·m/W · f1={String(o.f1_group)}
          </text>
        </g>
      )}

      <text x={26} y={280} fontSize={9} fontFamily="monospace" fill="#334155">
        U0 = {String(o.U_0_V)} V | Rac = {String(o.R_ac_ohm_km)} Ω/km
      </text>
      <text x={26} y={298} fontSize={9} fontWeight="bold" fontFamily="monospace" fill="#0369a1">
        Wd (điện môi) = {String(o.Wd_W_m)} W/m (Fix BUG-01)
      </text>

      {/* RIGHT PANEL: IEC 60287-1-1 Equivalent Thermal Ladder Circuit */}
      <rect x={336} y={44} width={530} height={268} rx={8} fill="#ffffff" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={348} y={62} fontSize={10} fontWeight="bold" fill="#1e3a8a">
        2. MẠCH NHIỆT TƯƠNG ĐƯƠNG IEC 60287-1-1 (T1 → T2 → T3 → T4 → T_amb)
      </text>

      {/* Thermal Ladder Circuit SVG */}
      <g transform="translate(350, 80)">
        {/* Conductor heat source node */}
        <circle cx={24} cy={46} r={18} fill="#fee2e2" stroke="#dc2626" strokeWidth={2} />
        <text x={24} y={44} textAnchor="middle" fontSize={9} fontWeight="bold" fill="#991b1b">θ_c</text>
        <text x={24} y={55} textAnchor="middle" fontSize={7.5} fill="#991b1b" fontFamily="monospace">{String(o.theta_op_C)}°</text>
        <text x={24} y={16} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#dc2626" fontFamily="monospace">Wc=I²R</text>
        <line x1={24} y1={20} x2={24} y2={28} stroke="#dc2626" strokeWidth={1.5} />

        {/* T1, T2, T3, T4 Thermal Resistors */}
        {[
          { lbl: "T1 (XLPE)", val: o.T1_Km_W, x: 58, col: "#0284c7", sub: "+Wd/2" },
          { lbl: "T2 (Đệm)", val: o.T2_Km_W, x: 162, col: "#0891b2", sub: "+λ1·Wc" },
          { lbl: "T3 (HDPE)", val: o.T3_Km_W, x: 266, col: "#7c3aed", sub: "+λ2·Wc" },
          { lbl: isJtube ? "T4 (J-Tube)" : "T4 (Đất)", val: o.T4_Km_W, x: 370, col: "#d97706", sub: "Kennelly" },
        ].map((tr, i) => (
          <g key={i}>
            <line x1={tr.x - 16} y1={46} x2={tr.x} y2={46} stroke="#334155" strokeWidth={2} />
            <rect x={tr.x} y={30} width={88} height={32} rx={4} fill="#f8fafc" stroke={tr.col} strokeWidth={1.8} />
            <text x={tr.x + 44} y={44} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill={tr.col} fontFamily="monospace">
              {tr.lbl}
            </text>
            <text x={tr.x + 44} y={56} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">
              {String(tr.val)} K·m/W
            </text>
            <text x={tr.x + 44} y={76} textAnchor="middle" fontSize={7.8} fill="#64748b" fontFamily="monospace">
              {tr.sub}
            </text>
          </g>
        ))}

        {/* Ambient Ground Node */}
        <line x1={458} y1={46} x2={478} y2={46} stroke="#334155" strokeWidth={2} />
        <line x1={478} y1={46} x2={478} y2={68} stroke="#15803d" strokeWidth={2} />
        <line x1={464} y1={68} x2={492} y2={68} stroke="#15803d" strokeWidth={2.5} />
        <line x1={469} y1={73} x2={487} y2={73} stroke="#15803d" strokeWidth={1.6} />
        <line x1={474} y1={78} x2={482} y2={78} stroke="#15803d" strokeWidth={1.2} />
        <text x={478} y={38} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#166534" fontFamily="monospace">
          T_amb={String(inputs.T_amb_C)}°C
        </text>
      </g>

      {/* Bottom Live Ampacity & Thermal Margin Box */}
      <g transform="translate(350, 184)" fontFamily="monospace">
        <rect x={0} y={0} width={502} height={114} rx={8} fill={sc.fill} fillOpacity={0.35} stroke={sc.stroke} strokeWidth={1.6} />
        <text x={14} y={20} fontSize={10} fontWeight="bold" fill="#0f172a">
          KẾT QUẢ KIỂM TRA DÒNG MANG TẢI &amp; PHÁT NÓNG RUỘT DẪN
        </text>
        <StatusBadge x={446} y={8} status={st} />

        <text x={14} y={44} fontSize={11} fontWeight="bold" fill="#1d4ed8">
          I_tải = {String(inputs.I_load_A)} A  vs  I_cp (hiệu chỉnh) = {String(o.I_amp_derated_A)} A ({String(o.utilization_pct)}% tải)
        </text>
        {/* Utilization Bar */}
        <rect x={14} y={52} width={474} height={12} rx={6} fill="#e2e8f0" />
        <rect x={14} y={52} width={Math.min(474, (474 * util) / 100)} height={12} rx={6} fill={sc.badge} />

        <text x={14} y={84} fontSize={10} fontWeight="bold" fill={Number(o.theta_op_C) <= Number(inputs.T_max_C ?? 90) ? "#166534" : "#b91c1c"}>
          Nhiệt độ vận hành: θ_op = {String(o.theta_op_C)} °C  ≤  Giới hạn XLPE T_max = {String(inputs.T_max_C ?? 90)} °C
        </text>
        <text x={14} y={102} fontSize={9} fill="#475569">
          I_amp cơ bản (chưa nhân f1): {String(o.I_amp_base_A)} A · Hệ số nhóm f1 = {String(o.f1_group)}
        </text>
      </g>
    </svg>
  );
}

/**
 * WB03: IEC 61914:2021 Trefoil/Flat Cleat Electrodynamic Force + IEC 60949 / DNV-RP-F401 Fault Split
 */
function SldWB03({ inputs, result }: { inputs: Record<string, unknown>; result: ModuleCalcResponse }) {
  const o = result.outputs as Record<string, unknown>;
  const form = String(inputs.formation ?? "trefoil");
  const c = result.checks;

  return (
    <svg viewBox="0 0 880 315" className="w-full h-auto bg-white">
      <rect x={0} y={0} width={880} height={34} fill="#0f172a" />
      <text x={14} y={21} fontSize={11.5} fontWeight="bold" fill="#f8fafc">
        WB03 — ỔN ĐỊNH NHIỆT NGẮN MẠCH (IEC 60949 / DNV-RP-F401) &amp; LỰC KẸP CÁP (IEC 61914:2021)
      </text>
      <StatusBadge x={822} y={9} status={result.overall_status} />

      {/* LEFT PANEL: IEC 61914 Cleat Electrodynamic Force Diagram */}
      <rect x={14} y={44} width={376} height={258} rx={8} fill="#f8fafc" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={24} y={62} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
        1. BỐ TRÍ KẸP CÁP &amp; VECTƠ LỰC ĐIỆN ĐỘNG ({form.toUpperCase()})
      </text>
      <StatusBadge x={338} y={50} status={c[2]?.status || "PASS"} />

      {form === "trefoil" ? (
        <g transform="translate(202, 148)">
          {/* Outer metallic cleat clamp outline */}
          <path d="M 0,-66 L 62,42 L -62,42 Z" fill="none" stroke="#334155" strokeWidth={6} strokeLinejoin="round" />
          {/* 3 Phases A, B, C */}
          <circle cx={0} cy={-26} r={22} fill="#fee2e2" stroke="#dc2626" strokeWidth={2.4} />
          <circle cx={-25} cy={18} r={22} fill="#fef3c7" stroke="#d97706" strokeWidth={2.4} />
          <circle cx={25} cy={18} r={22} fill="#dbeafe" stroke="#2563eb" strokeWidth={2.4} />
          <text x={0} y={-22} textAnchor="middle" fontSize={11} fontWeight="bold" fill="#991b1b">A</text>
          <text x={-25} y={22} textAnchor="middle" fontSize={11} fontWeight="bold" fill="#92400e">B</text>
          <text x={25} y={22} textAnchor="middle" fontSize={11} fontWeight="bold" fill="#1e40af">C</text>
          {/* Outward Lorentz Repulsive Force Vectors */}
          <line x1={0} y1={-48} x2={0} y2={-78} stroke="#dc2626" strokeWidth={2.5} />
          <polygon points="0,-84 -5,-74 5,-74" fill="#dc2626" />
          <line x1={-44} y1={28} x2={-70} y2={44} stroke="#dc2626" strokeWidth={2.5} />
          <line x1={44} y1={28} x2={70} y2={44} stroke="#dc2626" strokeWidth={2.5} />
          <text x={10} y={-74} fontSize={9} fontWeight="bold" fill="#dc2626" fontFamily="monospace">F_t={String(o.F_trefoil_kN_m)} kN/m</text>
          {/* Phase spacing S */}
          <line x1={-25} y1={48} x2={25} y2={48} stroke="#0f172a" strokeWidth={1.2} />
          <text x={0} y={60} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">
            S = {String(inputs.S_phase_m)} m
          </text>
        </g>
      ) : (
        <g transform="translate(202, 146)">
          {/* Horizontal Flat Clamp */}
          <rect x={-112} y={-32} width={224} height={64} rx={10} fill="none" stroke="#334155" strokeWidth={5} />
          <circle cx={-68} cy={0} r={22} fill="#fee2e2" stroke="#dc2626" strokeWidth={2.4} />
          <circle cx={0} cy={0} r={22} fill="#fef3c7" stroke="#d97706" strokeWidth={2.4} />
          <circle cx={68} cy={0} r={22} fill="#dbeafe" stroke="#2563eb" strokeWidth={2.4} />
          <text x={-68} y={4} textAnchor="middle" fontSize={11} fontWeight="bold" fill="#991b1b">A</text>
          <text x={0} y={4} textAnchor="middle" fontSize={11} fontWeight="bold" fill="#92400e">B</text>
          <text x={68} y={4} textAnchor="middle" fontSize={11} fontWeight="bold" fill="#1e40af">C</text>
          <line x1={-90} y1={0} x2={-130} y2={0} stroke="#dc2626" strokeWidth={2.5} />
          <line x1={90} y1={0} x2={130} y2={0} stroke="#dc2626" strokeWidth={2.5} />
          <text x={0} y={-42} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#dc2626" fontFamily="monospace">
            F_flat = {String(o.F_flat_kN_m)} kN/m (S={String(inputs.S_phase_m)}m)
          </text>
        </g>
      )}

      <rect x={26} y={230} width={352} height={62} rx={6} fill="#ffffff" stroke="#cbd5e1" />
      <text x={36} y={248} fontSize={9.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">
        Dòng xung kích: i_p = {String(inputs.i_peak_kA)} kA | Bước kẹp L_kẹp = {String(inputs.cleat_spacing_m)} m
      </text>
      <text x={36} y={266} fontSize={10} fontWeight="bold" fill={statusColor(c[2]?.status).text} fontFamily="monospace">
        Lực/kẹp = {String(o.F_per_cleat_kN)} kN  ≤  Tải kẹp = {String(inputs.cleat_rating_kN)} kN
      </text>
      <text x={36} y={282} fontSize={8.5} fill="#64748b" fontFamily="monospace">
        F_trefoil = {String(o.F_trefoil_kN_m)} kN/m | F_flat = {String(o.F_flat_kN_m)} kN/m
      </text>

      {/* RIGHT PANEL: IEC 60949 Thermal Short-Circuit & Earth Fault Split */}
      <rect x={402} y={44} width={464} height={258} rx={8} fill="#ffffff" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={414} y={62} fontSize={10} fontWeight="bold" fill="#1e3a8a">
        2. NGẮN MẠCH RUỘT DẪN &amp; PHÂN DÒNG CHẠM ĐẤT MÀN CHẮN / GIÁP THÉP
      </text>

      {/* Top: 3-Phase Conductor Short-Circuit */}
      <g transform="translate(414, 74)">
        <rect x={0} y={0} width={440} height={92} rx={6} fill={statusColor(c[0]?.status).fill} fillOpacity={0.35} stroke={statusColor(c[0]?.status).stroke} strokeWidth={1.5} />
        <text x={12} y={18} fontSize={9.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">
          A. NGẮN MẠCH 3 PHA RUỘT DẪN ({String(inputs.conductor_material)} {String(inputs.S_cond_mm2)} mm² · t={String(inputs.t_fault_s)}s)
        </text>
        <StatusBadge x={386} y={6} status={c[0]?.status || "PASS"} />
        <text x={12} y={42} fontSize={10.5} fontWeight="bold" fill="#1d4ed8" fontFamily="monospace">
          I_sc,3p = {String(inputs.Isc_3p_kA)} kA  ≤  I_AD = {String(o.I_AD_cond_kA)} kA
        </text>
        <text x={12} y={62} fontSize={9} fill="#334155" fontFamily="monospace">
          Khả năng chịu tại 3s: I_AD(3s) = {String(o.I_AD_cond_3s_kA)} kA
        </text>
        <text x={12} y={78} fontSize={8.5} fill="#64748b" fontFamily="monospace">
          Nhiệt độ sự cố: θ_i = {String(inputs.theta_i_cond_C)}°C → θ_f = {String(inputs.theta_f_cond_C)}°C (IEC 60949 Table I)
        </text>
      </g>

      {/* Bottom: 1-Phase Earth Fault Split (Sheath + Armour) */}
      <g transform="translate(414, 178)">
        <rect x={0} y={0} width={440} height={114} rx={6} fill={statusColor(c[1]?.status).fill} fillOpacity={0.35} stroke={statusColor(c[1]?.status).stroke} strokeWidth={1.5} />
        <text x={12} y={18} fontSize={9.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">
          B. PHÂN DÒNG SỰ CỐ CHẠM ĐẤT (I_earth = {String(inputs.Isc_earth_kA)} kA)
        </text>
        <StatusBadge x={386} y={6} status={c[1]?.status || "PASS"} />

        {/* Visual current split diagram */}
        <rect x={12} y={32} width={220} height={44} rx={4} fill="#ffffff" stroke="#7c3aed" strokeWidth={1.3} />
        <text x={20} y={47} fontSize={8.5} fontWeight="bold" fill="#5b21b6" fontFamily="monospace">
          Màn chắn/Vỏ ({String(inputs.sheath_material)} {String(inputs.S_sheath_mm2)}mm² · {(Number(o.k_sheath_share ?? 1) * 100).toFixed(1)}%)
        </text>
        <text x={20} y={64} fontSize={9.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">
          I_vỏ = {String(o.I_sheath_actual_kA)} kA ≤ I_SC = {String(o.I_SC_sheath_kA)} kA
        </text>

        <rect x={244} y={32} width={184} height={44} rx={4} fill="#ffffff" stroke="#0284c7" strokeWidth={1.3} />
        <text x={252} y={47} fontSize={8.5} fontWeight="bold" fill="#0369a1" fontFamily="monospace">
          Giáp thép / Đất ({(Number(o.k_armour_share ?? 0) * 100).toFixed(1)}%)
        </text>
        <text x={252} y={64} fontSize={9} fill="#334155" fontFamily="monospace">
          DNV-RP-F401 / ECC
        </text>

        <text x={12} y={96} fontSize={8.8} fill="#334155" fontFamily="monospace">
          Hệ số phi đoạn nhiệt ε = {String(o.epsilon_non_adiabatic)} (M={String(o.M_factor)}) | Chịu 3s: {String(o.I_SC_sheath_3s_kA)} kA
        </text>
      </g>
    </svg>
  );
}

/**
 * WB04: IEEE Std 575-2014 Sheath Bonding Schematic + Standing Voltage Profile Es(x) + SVL Coordination
 */
function SldWB04({ inputs, result }: { inputs: Record<string, unknown>; result: ModuleCalcResponse }) {
  const o = result.outputs as Record<string, unknown>;
  const scheme = String(inputs.bonding_scheme ?? "cross_bonded");
  const Lsec = Number(inputs.L_sec_km ?? 0.45);
  const c = result.checks;

  return (
    <svg viewBox="0 0 880 340" className="w-full h-auto bg-white">
      <rect x={0} y={0} width={880} height={34} fill="#0f172a" />
      <text x={14} y={21} fontSize={11.5} fontWeight="bold" fill="#f8fafc">
        WB04 — SƠ ĐỒ NỐI ĐẤT VỎ CÁP (IEEE STD 575-2014: {scheme.toUpperCase()}) &amp; BIỂU ĐỒ ĐIỆN ÁP CẢM ỨNG + SVL
      </text>
      <StatusBadge x={822} y={9} status={result.overall_status} />

      {/* TOP PANEL: IEEE Std 575 Bonding Topology */}
      <rect x={14} y={44} width={852} height={138} rx={8} fill="#f8fafc" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={26} y={62} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
        1. SƠ ĐỒ ĐẤU NỐI VỎ KIM LOẠI &amp; CHỐNG SÉT VỎ SVL ({scheme === "cross_bonded" ? "CHUYỂN VỊ 3 PHÂN ĐOẠN — MAJOR SECTION" : scheme === "single_point" ? "NỐI ĐẤT 1 ĐẦU + DÂY ECC" : "NỐI ĐẤT 2 ĐẦU"})
      </text>

      {scheme === "cross_bonded" ? (
        <g transform="translate(46, 76)">
          {/* 3 Minor Sections */}
          {[0, 250, 500].map((sx, idx) => (
            <g key={idx}>
              <line x1={sx} y1={14} x2={sx + 215} y2={14} stroke="#dc2626" strokeWidth={2.5} />
              <line x1={sx} y1={32} x2={sx + 215} y2={32} stroke="#d97706" strokeWidth={2.5} />
              <line x1={sx} y1={50} x2={sx + 215} y2={50} stroke="#2563eb" strokeWidth={2.5} />
              <text x={sx + 108} y={68} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#475569" fontFamily="monospace">
                Đoạn {idx + 1} (L_sec = {Lsec} km)
              </text>
            </g>
          ))}
          {/* 2 Transposition Link Boxes with SVL */}
          {[215, 465].map((lx, idx) => (
            <g key={idx} transform={`translate(${lx}, 6)`}>
              <rect x={0} y={0} width={35} height={52} rx={4} fill="#fef3c7" stroke="#d97706" strokeWidth={1.6} />
              <line x1={4} y1={8} x2={31} y2={26} stroke="#dc2626" strokeWidth={1.2} />
              <line x1={4} y1={26} x2={31} y2={44} stroke="#d97706" strokeWidth={1.2} />
              <line x1={4} y1={44} x2={31} y2={8} stroke="#2563eb" strokeWidth={1.2} />
              {/* SVL drop */}
              <line x1={17.5} y1={52} x2={17.5} y2={76} stroke="#7c3aed" strokeWidth={2} />
              <rect x={-14} y={76} width={63} height={18} rx={3} fill="#f5f3ff" stroke="#7c3aed" strokeWidth={1.3} />
              <text x={17.5} y={88} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#5b21b6" fontFamily="monospace">
                SVL #{idx + 1}
              </text>
            </g>
          ))}
          {/* Solid Earthing at both ends */}
          {[0, 715].map((ex, idx) => (
            <g key={idx}>
              <line x1={ex} y1={14} x2={ex} y2={80} stroke="#15803d" strokeWidth={2.5} />
              <line x1={ex - 12} y1={80} x2={ex + 12} y2={80} stroke="#15803d" strokeWidth={2.5} />
              <line x1={ex - 7} y1={85} x2={ex + 7} y2={85} stroke="#15803d" strokeWidth={1.6} />
              <text x={ex} y={98} textAnchor="middle" fontSize={8} fontWeight="bold" fill="#166534">NỐI ĐẤT CỨNG</text>
            </g>
          ))}
        </g>
      ) : (
        <g transform="translate(64, 76)">
          <line x1={0} y1={14} x2={680} y2={14} stroke="#dc2626" strokeWidth={2.8} />
          <line x1={0} y1={32} x2={680} y2={32} stroke="#d97706" strokeWidth={2.8} />
          <line x1={0} y1={50} x2={680} y2={50} stroke="#2563eb" strokeWidth={2.8} />
          <text x={340} y={70} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#334155" fontFamily="monospace">
            Chiều dài phân đoạn vỏ cáp L_sec = {Lsec} km (S = {String(inputs.S_phase_mm)} mm · {String(inputs.formation)})
          </text>
          {/* Left solid earth */}
          <line x1={0} y1={14} x2={0} y2={82} stroke="#15803d" strokeWidth={2.5} />
          <line x1={-12} y1={82} x2={12} y2={82} stroke="#15803d" strokeWidth={2.5} />
          <text x={0} y={96} textAnchor="middle" fontSize={8} fontWeight="bold" fill="#166534">NỐI ĐẤT CỨNG</text>
          {/* Right end: SVL or Solid */}
          {scheme === "single_point" ? (
            <g transform="translate(680, 14)">
              <line x1={0} y1={0} x2={0} y2={54} stroke="#7c3aed" strokeWidth={2.5} />
              <rect x={-32} y={54} width={64} height={22} rx={4} fill="#f5f3ff" stroke="#7c3aed" strokeWidth={1.6} />
              <text x={0} y={68} textAnchor="middle" fontSize={9} fontWeight="bold" fill="#5b21b6" fontFamily="monospace">SVL + ECC</text>
            </g>
          ) : (
            <g transform="translate(680, 14)">
              <line x1={0} y1={0} x2={0} y2={68} stroke="#15803d" strokeWidth={2.5} />
              <line x1={-12} y1={68} x2={12} y2={68} stroke="#15803d" strokeWidth={2.5} />
              <text x={0} y={82} textAnchor="middle" fontSize={8} fontWeight="bold" fill="#166534">NỐI ĐẤT 2 ĐẦU</text>
            </g>
          )}
        </g>
      )}

      {/* BOTTOM LEFT: Standing Voltage Profile Es(x) */}
      <rect x={14} y={194} width={450} height={132} rx={8} fill="#ffffff" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={26} y={212} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
        2. PHÂN BỐ ĐIỆN ÁP CẢM ỨNG VỎ DỌC TUYẾN Es(x) — CHẾ ĐỘ BÌNH THƯỜNG
      </text>
      <StatusBadge x={410} y={200} status={c[0]?.status || "PASS"} />

      <g transform="translate(38, 224)">
        {/* Axes */}
        <line x1={0} y1={74} x2={394} y2={74} stroke="#334155" strokeWidth={1.4} />
        <line x1={0} y1={6} x2={0} y2={74} stroke="#334155" strokeWidth={1.4} />
        {/* Limit dashed line */}
        <line x1={0} y1={24} x2={394} y2={24} stroke="#dc2626" strokeWidth={1.4} strokeDasharray="5 3" />
        <text x={392} y={20} textAnchor="end" fontSize={8.5} fontWeight="bold" fill="#dc2626" fontFamily="monospace">
          Ngưỡng ≤ {String(inputs.limit_normal_V)} V
        </text>
        {/* Standing Voltage Waveform */}
        {scheme === "cross_bonded" ? (
          <polyline points="0,74 130,36 260,36 390,74" fill="#dbeafe" fillOpacity={0.5} stroke="#2563eb" strokeWidth={2.4} />
        ) : (
          <polyline points="0,74 390,32 390,74" fill="#dbeafe" fillOpacity={0.5} stroke="#2563eb" strokeWidth={2.4} />
        )}
        <text x={195} y={62} textAnchor="middle" fontSize={10} fontWeight="bold" fill="#1e40af" fontFamily="monospace">
          Es,norm = {String(o.E_s_norm_V)} V (I_load = {String(inputs.I_load_A)} A)
        </text>
        <text x={0} y={88} fontSize={8} fill="#64748b" fontFamily="monospace">0 km (Đất)</text>
        <text x={390} y={88} textAnchor="end" fontSize={8} fill="#64748b" fontFamily="monospace">
          {scheme === "cross_bonded" ? `${(3 * Lsec).toFixed(2)} km (3×L_sec)` : `${Lsec} km (Đầu SVL)`}
        </text>
      </g>

      {/* BOTTOM RIGHT: Fault Transient & SVL Coordination */}
      <rect x={476} y={194} width={390} height={132} rx={8} fill="#ffffff" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={488} y={212} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
        3. PHỐI HỢP SVL KHI NGẮN MẠCH 1 PHA &amp; CÁCH ĐIỆN VỎ HDPE
      </text>

      <g transform="translate(488, 224)" fontFamily="monospace">
        <rect x={0} y={0} width={366} height={42} rx={5} fill={statusColor(c[1]?.status).fill} fillOpacity={0.45} stroke={statusColor(c[1]?.status).stroke} />
        <text x={10} y={16} fontSize={9.5} fontWeight="bold" fill="#0f172a">
          Sự cố 1P (Isc={String(inputs.Isc_1p_kA)}kA): Es,fault = {String(o.E_s_fault_kV)} kV
        </text>
        <text x={10} y={33} fontSize={8.8} fill="#334155">
          Chịu đựng SVL U_TOV(5s) = {String(inputs.svl_Utov_5s_kV)} kV (De={String(o.De_m)}m)
        </text>
        <StatusBadge x={314} y={12} status={c[1]?.status || "PASS"} />

        <rect x={0} y={50} width={366} height={42} rx={5} fill={statusColor(c[2]?.status).fill} fillOpacity={0.45} stroke={statusColor(c[2]?.status).stroke} />
        <text x={10} y={66} fontSize={9.5} fontWeight="bold" fill="#0f172a">
          Dự trữ bảo vệ vỏ HDPE: BIL / Upl = {String(o.svl_margin)} pu
        </text>
        <text x={10} y={83} fontSize={8.8} fill="#334155">
          Yêu cầu IEC 60099-4 ≥ 1.25 pu (Upl = {String(inputs.svl_Upl_kV)} kV)
        </text>
        <StatusBadge x={314} y={62} status={c[2]?.status || "PASS"} />
      </g>
    </svg>
  );
}

/**
 * WB05: IEC 62271-100:2021 4-Parameter TRV Envelope Waveform + HV Substation Bay & Bundle Corona
 */
function SldWB05({ inputs, result }: { inputs: Record<string, unknown>; result: ModuleCalcResponse }) {
  const o = result.outputs as Record<string, unknown>;
  const c = result.checks;
  const nBundle = Math.max(1, Math.min(6, Number(inputs.n_bundle ?? 4)));
  const trvFail = c[0]?.status === "FAIL" || c[1]?.status === "FAIL";
  const ucRatio = Math.min(1.25, Number(o.uc_actual_kV ?? 600) / Math.max(1, Number(o.uc_limit_kV ?? 800)));

  return (
    <svg viewBox="0 0 880 335" className="w-full h-auto bg-white">
      <rect x={0} y={0} width={880} height={34} fill="#0f172a" />
      <text x={14} y={21} fontSize={11.5} fontWeight="bold" fill="#f8fafc">
        WB05 — ĐƯỜNG BAO TRV 4 THAM SỐ (IEC 62271-100 / QĐ 789), CSV ZnO &amp; VẦNG QUANG ({String(inputs.Um_kV ?? 550)} kV)
      </text>
      <StatusBadge x={822} y={9} status={result.overall_status} />

      {/* LEFT PANEL: IEC 62271-100 4-Parameter TRV Withstand Envelope */}
      <rect x={14} y={44} width={434} height={278} rx={8} fill="#f8fafc" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={26} y={62} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
        1. ĐƯỜNG BAO QUÁ ÁP PHỤC HỒI TRV 4 THAM SỐ (u_1, t_1, u_c, t_2)
      </text>
      <StatusBadge x={396} y={50} status={trvFail ? "FAIL" : "PASS"} />

      <g transform="translate(52, 80)">
        {/* Plot area */}
        <rect x={0} y={0} width={372} height={154} fill="#ffffff" stroke="#e2e8f0" />
        {/* Axes */}
        <line x1={0} y1={142} x2={366} y2={142} stroke="#0f172a" strokeWidth={1.5} />
        <line x1={0} y1={8} x2={0} y2={142} stroke="#0f172a" strokeWidth={1.5} />
        <text x={-6} y={16} textAnchor="end" fontSize={8.5} fontWeight="bold" fill="#334155">u(kVp)</text>
        <text x={364} y={152} textAnchor="end" fontSize={8.5} fontWeight="bold" fill="#334155">t (μs)</text>

        {/* IEC 62271-100 Standard 4-Parameter Withstand Envelope */}
        <polyline
          points="0,142 96,62 210,36 356,36"
          fill="none"
          stroke="#16a34a"
          strokeWidth={2.2}
          strokeDasharray="6 3"
        />
        <text x={220} y={28} fontSize={8.5} fontWeight="bold" fill="#166534" fontFamily="monospace">
          IEC Giới hạn: uc = {String(o.uc_limit_kV)} kVp | RRRV ≤ {String(o.rrrv_limit_kV_us)} kV/μs
        </text>
        <circle cx={96} cy={62} r={3} fill="#16a34a" />
        <text x={102} y={70} fontSize={8} fill="#166534" fontFamily="monospace">(t1, u1)</text>

        {/* Actual Calculated TRV Curve */}
        <path
          d={`M 0,142 Q 70,${Math.max(14, 142 - 106 * ucRatio)} 175,${Math.max(12, 142 - 106 * ucRatio)} T 356,${Math.max(20, 142 - 86 * ucRatio)}`}
          fill="none"
          stroke={trvFail ? "#dc2626" : "#2563eb"}
          strokeWidth={2.8}
        />
        <text x={12} y={128} fontSize={9} fontWeight="bold" fill={trvFail ? "#b91c1c" : "#1d4ed8"} fontFamily="monospace">
          Thực tế: uc = {String(o.uc_actual_kV)} kVp ({String(o.trv_pu)} pu) | RRRV = {String(o.rrrv_actual_kV_us)} kV/μs
        </text>
      </g>

      {/* TRV + DC Time Constant Summary */}
      <g transform="translate(26, 248)" fontFamily="monospace" fontSize={9}>
        <rect x={0} y={0} width={410} height={62} rx={6} fill="#ffffff" stroke="#cbd5e1" />
        <text x={10} y={18} fontWeight="bold" fill="#0f172a">
          Phân nhánh QĐ 789: {String(o.trv_branch)}
        </text>
        <text x={10} y={36} fontWeight="bold" fill={statusColor(c[2]?.status).text}>
          Hằng số DC: τ_dc = {String(o.tau_dc_ms)} ms (X/R = {String(inputs.X_R_ratio)})
        </text>
        <text x={10} y={53} fill="#475569">
          TOV Ferranti = {String(o.U_tov_kV)} kV (k_ferranti = {String(o.ferranti_factor)})
        </text>
        <StatusBadge x={356} y={22} status={c[2]?.status || "PASS"} />
      </g>

      {/* RIGHT TOP: HV Substation Bay SLD (Bus -> CB -> CSV -> Line) */}
      <rect x={460} y={44} width={406} height={134} rx={8} fill="#ffffff" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={472} y={62} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
        2. NGĂN LỘ TRẠM BIẾN ÁP &amp; PHỐI HỢP CHỐNG SÉT VAN CSV ZnO
      </text>
      <StatusBadge x={812} y={50} status={c[3]?.status || "PASS"} />

      <g transform="translate(474, 78)" fontFamily="monospace">
        {/* Busbar */}
        <line x1={10} y1={6} x2={10} y2={68} stroke="#0f172a" strokeWidth={5} />
        <text x={10} y={84} textAnchor="middle" fontSize={8} fontWeight="bold" fill="#0f172a">TC {String(inputs.Um_kV)}kV</text>
        <line x1={10} y1={36} x2={72} y2={36} stroke="#2563eb" strokeWidth={2.5} />

        {/* Circuit Breaker Box */}
        <rect x={72} y={16} width={76} height={40} rx={4} fill="#eff6ff" stroke="#1d4ed8" strokeWidth={2} />
        <text x={110} y={33} textAnchor="middle" fontSize={9} fontWeight="bold" fill="#1e3a8a">MC {String(inputs.CB_Isc_rated_kA)}kA</text>
        <text x={110} y={47} textAnchor="middle" fontSize={8} fill="#334155">I_nm={String(o.Isc_eff_kA)}kA</text>

        <line x1={148} y1={36} x2={252} y2={36} stroke="#2563eb" strokeWidth={2.5} />

        {/* CSV Arrester T-tap */}
        <line x1={210} y1={36} x2={210} y2={58} stroke="#7c3aed" strokeWidth={2} />
        <rect x={164} y={58} width={96} height={32} rx={4} fill="#f5f3ff" stroke="#7c3aed" strokeWidth={1.5} />
        <text x={212} y={71} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#5b21b6">CSV Ur={String(inputs.csv_Ur_kV)}kV</text>
        <text x={212} y={84} textAnchor="middle" fontSize={8} fill="#334155">K_li={String(o.K_li)} · K_si={String(o.K_si)}</text>

        {/* Outgoing Feeder */}
        <rect x={252} y={16} width={126} height={40} rx={5} fill="#f0fdf4" stroke="#16a34a" strokeWidth={1.6} />
        <text x={315} y={33} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#166534">PHÁT TUYẾN / CÁP</text>
        <text x={315} y={47} textAnchor="middle" fontSize={8} fill="#334155">Zc={String(inputs.Zc_eff_ohm)}Ω · CLR={String(inputs.clr_X_ohm)}Ω</text>
      </g>

      {/* RIGHT BOTTOM: Bundle Conductor Corona Geometry */}
      <rect x={460} y={190} width={406} height={132} rx={8} fill="#ffffff" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={472} y={208} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
        3. KIỂM TRA PHÓNG ĐIỆN VẦNG QUANG PHÂN PHA (QCVN 26:2025)
      </text>
      <StatusBadge x={812} y={196} status={c[4]?.status || "PASS"} />

      {/* Bundle sub-conductors ring */}
      <g transform="translate(526, 266)">
        <circle cx={0} cy={0} r={34} fill="#e0f2fe" fillOpacity={0.5} stroke="#38bdf8" strokeWidth={1.2} strokeDasharray="3 2" />
        {Array.from({ length: nBundle }).map((_, idx) => {
          const ang = (idx * 2 * Math.PI) / nBundle - Math.PI / 4;
          const bx = nBundle === 1 ? 0 : Math.cos(ang) * 22;
          const by = nBundle === 1 ? 0 : Math.sin(ang) * 22;
          return <circle key={idx} cx={bx} cy={by} r={8} fill="#1d4ed8" stroke="#0f172a" strokeWidth={1.4} />;
        })}
        <text x={0} y={46} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#0369a1" fontFamily="monospace">
          n={nBundle} × d={String(inputs.d_cond_mm)}mm
        </text>
      </g>

      <g transform="translate(594, 228)" fontFamily="monospace">
        <rect x={0} y={0} width={258} height={80} rx={6} fill={statusColor(c[4]?.status).fill} fillOpacity={0.35} stroke={statusColor(c[4]?.status).stroke} />
        <text x={10} y={20} fontSize={10} fontWeight="bold" fill="#0f172a">
          E_rms = {String(o.E_rms_kV_cm)} kV/cm
        </text>
        <text x={10} y={38} fontSize={9.5} fontWeight="bold" fill="#166534">
          Ngưỡng 0.9·E0 = {String(o.E_limit_kV_cm)} kV/cm
        </text>
        <text x={10} y={56} fontSize={8.5} fill="#475569">
          U_cor = {String(inputs.U_cor_kV)} kV (Hệ số 0.2507 rms)
        </text>
        <text x={10} y={71} fontSize={8.5} fill="#475569">
          Bước phân pha a = {String(inputs.a_bundle_cm)} cm
        </text>
      </g>
    </svg>
  );
}

/**
 * WB06: Dynamic Branched Tree Single-Line Diagram (Land Cable / Submarine Cable / OHL)
 */
function SldWB06({ inputs, result }: { inputs: Record<string, unknown>; result: ModuleCalcResponse }) {
  const o = result.outputs as Record<string, unknown>;
  const outBranches = (Array.isArray(o.branches) ? o.branches : []) as Array<Record<string, unknown>>;
  const inBranches = (Array.isArray(inputs.branches) ? inputs.branches : []) as Array<Record<string, unknown>>;
  const inMap = new Map(inBranches.map((b) => [String(b.branch_id), b]));

  const childrenMap = new Map<string, Array<Record<string, unknown>>>();
  const toNodes = new Set<string>();
  const allFromNodes = new Set<string>();
  for (const br of outBranches) {
    const f = String(br.from_node || "TBA");
    const t = String(br.to_node || "N");
    allFromNodes.add(f);
    toNodes.add(t);
    if (!childrenMap.has(f)) childrenMap.set(f, []);
    childrenMap.get(f)!.push(br);
  }
  const roots = Array.from(allFromNodes).filter((n) => !toNodes.has(n));
  const rootNode = roots[0] || String(outBranches[0]?.from_node || "TBA");

  interface NodePos { id: string; x: number; y: number; V_pu: number; P_gen: number; }
  interface EdgePos { br: Record<string, unknown>; inp: Record<string, unknown> | undefined; x1: number; y1: number; x2: number; y2: number; }

  const nodePos = new Map<string, NodePos>();
  const edges: EdgePos[] = [];
  let leafRow = 0;
  const colStep = 258;
  const rowStep = 114;
  const startX = 76;
  const startY = 82;

  const visited = new Set<string>();
  function layout(nodeId: string, depth: number, vPu: number, pGen: number): number {
    visited.add(nodeId);
    const kids = (childrenMap.get(nodeId) || []).filter((k) => !visited.has(String(k.to_node)));
    let myRow: number;
    if (kids.length === 0) {
      myRow = leafRow++;
    } else {
      const childRows: number[] = [];
      for (const k of kids) {
        const toId = String(k.to_node);
        const inp = inMap.get(String(k.branch_id));
        const r = layout(toId, depth + 1, Number(k.V_to_pu ?? 1), Number(inp?.P_gen_MW ?? 0));
        childRows.push(r);
      }
      myRow = (childRows[0] + childRows[childRows.length - 1]) / 2;
    }
    const x = startX + depth * colStep;
    const y = startY + myRow * rowStep;
    nodePos.set(nodeId, { id: nodeId, x, y, V_pu: vPu, P_gen: pGen });

    for (const k of kids) {
      const child = nodePos.get(String(k.to_node));
      if (child) {
        edges.push({ br: k, inp: inMap.get(String(k.branch_id)), x1: x, y1: y, x2: child.x, y2: child.y });
      }
    }
    return myRow;
  }

  layout(rootNode, 0, Number(inputs.V_slack_pu ?? 1.0), 0);

  const maxX = Math.max(820, ...Array.from(nodePos.values()).map((n) => n.x + 120));
  const maxY = Math.max(268, ...Array.from(nodePos.values()).map((n) => n.y + 98));
  const unKv = Number(inputs.Un_kV ?? 35);

  return (
    <svg viewBox={`0 0 ${maxX} ${maxY}`} className="w-full h-auto bg-white">
      <rect x={0} y={0} width={maxX} height={34} fill="#0f172a" />
      <text x={14} y={21} fontSize={12} fontWeight="bold" fill="#f8fafc">
        WB06 — SƠ ĐỒ 1 SỢI MẠNG THU GOM PHÂN NHÁNH {unKv} kV (CÁP ĐẤT · CÁP NGẦM BIỂN · ĐZ KHÔNG)
      </text>
      <StatusBadge x={maxX - 58} y={9} status={result.overall_status} />

      {/* Legend Bar */}
      <g transform="translate(14, 42)" fontSize={8.5} fontWeight="bold" fontFamily="monospace">
        <line x1={0} y1={6} x2={22} y2={6} stroke="#1d4ed8" strokeWidth={3} />
        <text x={28} y={9} fill="#1e3a8a">Cáp ngầm đất</text>
        <line x1={122} y1={6} x2={144} y2={6} stroke="#0284c7" strokeWidth={4} />
        <text x={150} y={9} fill="#0369a1">Cáp ngầm biển (Submarine)</text>
        <line x1={322} y1={6} x2={344} y2={6} stroke="#d97706" strokeWidth={3} strokeDasharray="6 3" />
        <text x={350} y={9} fill="#92400e">ĐZ trên không (OHL)</text>
        <text x={490} y={9} fill="#475569">Trung tính: {String(inputs.neutral_mode || "isolated").toUpperCase()} (QCVN 26:2025)</text>
      </g>

      {edges.map((e, idx) => {
        const lt = String(e.br.line_type || "cable");
        const st = String(e.br.status || "PASS");
        const isFail = st === "FAIL";
        const lineColor = isFail ? "#dc2626" : lt === "submarine" ? "#0284c7" : lt === "ohl" ? "#d97706" : "#1d4ed8";
        const typeTag = lt === "submarine" ? "CÁP BIỂN" : lt === "ohl" ? "ĐZ KHÔNG" : "CÁP ĐẤT";
        const iAmp = e.inp?.I_amp_A ?? "-";
        const mat = e.inp?.material ?? "Al";

        const elbowX = e.x1 + 32;
        const pathD =
          Math.abs(e.y1 - e.y2) < 2
            ? `M ${e.x1 + 22} ${e.y1} L ${e.x2 - 22} ${e.y2}`
            : `M ${e.x1 + 22} ${e.y1} L ${elbowX} ${e.y1} L ${elbowX} ${e.y2} L ${e.x2 - 22} ${e.y2}`;
        const boxX = (elbowX + e.x2 - 22) / 2 - 92;
        const boxY = e.y2 - 44;

        return (
          <g key={idx}>
            <path d={pathD} fill="none" stroke={lineColor} strokeWidth={lt === "submarine" ? 4 : 3} strokeDasharray={lt === "ohl" ? "7 4" : undefined} />
            {lt === "submarine" && (
              <path d={`M ${elbowX + 8} ${e.y2 + 6} q 8 -4 16 0 t 16 0 t 16 0 t 16 0 t 16 0`} fill="none" stroke="#38bdf8" strokeWidth={1.3} />
            )}
            <g transform={`translate(${Math.max(e.x1 + 26, boxX)}, ${Math.max(54, boxY)})`}>
              <rect x={0} y={0} width={186} height={58} rx={5} fill={isFail ? "#fef2f2" : lt === "submarine" ? "#f0f9ff" : "#f8fafc"} stroke={lineColor} strokeWidth={1.2} />
              <text x={6} y={13} fontSize={9} fontWeight="bold" fill="#0f172a" fontFamily="monospace">
                {String(e.br.branch_id).slice(0, 14)} [{typeTag}]
              </text>
              <rect x={146} y={3} width={36} height={13} rx={3} fill={statusColor(st).badge} />
              <text x={164} y={12} textAnchor="middle" fontSize={8} fontWeight="bold" fill="#fff" fontFamily="monospace">{st}</text>
              <text x={6} y={25} fontSize={8.5} fill="#334155" fontFamily="monospace">
                L={String(e.br.length_km)}km·{String(mat)}·Icp={String(iAmp)}A
              </text>
              <text x={6} y={37} fontSize={8.5} fontWeight="bold" fill={isFail ? "#b91c1c" : "#1e40af"} fontFamily="monospace">
                I={String(e.br.I_A)}A ({String(e.br.loading_pct)}%) | ΔU={String(e.br.dU_pct)}%
              </text>
              <text x={6} y={49} fontSize={8.5} fill="#0f766e" fontFamily="monospace">
                ΔP={String(e.br.P_loss_kW)}kW | Ic={String(e.br.Ic_A)}A
              </text>
            </g>
          </g>
        );
      })}

      {Array.from(nodePos.values()).map((n) => {
        const isRoot = n.id === rootNode;
        const vLow = n.V_pu < 0.95 || n.V_pu > 1.05;
        return (
          <g key={n.id} transform={`translate(${n.x}, ${n.y})`}>
            {isRoot ? (
              <>
                <rect x={-26} y={-30} width={48} height={60} rx={6} fill="#1e293b" stroke="#0ea5e9" strokeWidth={2} />
                <text x={-2} y={-8} textAnchor="middle" fontSize={10} fontWeight="bold" fill="#38bdf8" fontFamily="monospace">{n.id}</text>
                <text x={-2} y={6} textAnchor="middle" fontSize={8.5} fill="#f8fafc" fontFamily="monospace">{unKv} kV</text>
                <text x={-2} y={20} textAnchor="middle" fontSize={8} fill="#94a3b8" fontFamily="monospace">{String(inputs.neutral_mode || "isolated")}</text>
              </>
            ) : (
              <>
                <circle cx={0} cy={0} r={20} fill={vLow ? "#fee2e2" : "#eff6ff"} stroke={vLow ? "#dc2626" : "#2563eb"} strokeWidth={2} />
                <text x={0} y={-2} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">{n.id}</text>
                <text x={0} y={10} textAnchor="middle" fontSize={8} fill={vLow ? "#b91c1c" : "#1d4ed8"} fontFamily="monospace">{n.V_pu}pu</text>
                {n.P_gen > 0 && <text x={0} y={32} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#047857" fontFamily="monospace">+{n.P_gen} MW</text>}
              </>
            )}
          </g>
        );
      })}

      <rect x={0} y={maxY - 34} width={maxX} height={34} fill="#f1f5f9" stroke="#cbd5e1" />
      <text x={12} y={maxY - 13} fontSize={10} fontWeight="bold" fill="#0f172a" fontFamily="monospace">
        TỔNG: ΔP={String(o.total_P_loss_kW)}kW ({String(o.loss_pct)}%) | Cáp đất: {String(o.P_loss_cable_kW ?? 0)}kW / Ic={String(o.Ic_cable_A)}A | Cáp biển: {String(o.P_loss_submarine_kW ?? 0)}kW / Ic={String(o.Ic_submarine_A ?? 0)}A | ĐZ: {String(o.P_loss_ohl_kW ?? 0)}kW | Ic_tổng={String(o.Ic_total_A)}A
      </text>
    </svg>
  );
}

/**
 * WB07: Single-Line Diagram for Reactive Power & SVG Optimization at POC + TT 05/2025 P-Q Box
 */
function SldWB07({ inputs, result }: { inputs: Record<string, unknown>; result: ModuleCalcResponse }) {
  const o = result.outputs as Record<string, unknown>;
  const segments = (Array.isArray(inputs.segments) ? inputs.segments : []) as Array<Record<string, unknown>>;
  const segH = Math.max(1, segments.length) * 32;
  const svgH = Math.max(270, 142 + segH);
  const svgW = 860;
  const st = result.overall_status;

  return (
    <svg viewBox={`0 0 ${svgW} ${svgH}`} className="w-full h-auto bg-white">
      <rect x={0} y={0} width={svgW} height={34} fill="#1e1b4b" />
      <text x={14} y={21} fontSize={12} fontWeight="bold" fill="#eef2ff">
        WB07 — SƠ ĐỒ 1 SỢI CÂN BẰNG CSPK &amp; TỐI ƯU SVG TẠI POC ({String(inputs.U_collector_kV)} kV → {String(inputs.U_poc_kV)} kV · TT 05/2025)
      </text>
      <StatusBadge x={svgW - 58} y={9} status={st} />

      <g transform="translate(24, 72)">
        <rect x={0} y={0} width={118} height={82} rx={8} fill="#ecfdf5" stroke="#10b981" strokeWidth={2} />
        <text x={59} y={20} textAnchor="middle" fontSize={10} fontWeight="bold" fill="#065f46">CỤM TUABIN / NMĐ</text>
        <text x={59} y={38} textAnchor="middle" fontSize={11} fontWeight="bold" fill="#0f172a" fontFamily="monospace">{String(inputs.n_wtg)} × WTG</text>
        <text x={59} y={54} textAnchor="middle" fontSize={9.5} fill="#047857" fontFamily="monospace">Pn = {String(inputs.P_rated_MW)} MW</text>
        <text x={59} y={70} textAnchor="middle" fontSize={8.5} fill="#334155" fontFamily="monospace">Q = ±{String(inputs.wtg_q_cap_full_pu)} pu</text>
      </g>

      <line x1={142} y1={113} x2={182} y2={113} stroke="#0f172a" strokeWidth={2.5} />

      <g transform="translate(182, 54)">
        <rect x={0} y={0} width={226} height={Math.max(120, 46 + segH)} rx={8} fill="#f8fafc" stroke="#2563eb" strokeWidth={1.8} />
        <text x={113} y={18} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
          MẠNG THU GOM ({segments.length} ĐOẠN · {String(inputs.U_collector_kV)} kV)
        </text>
        <text x={113} y={32} textAnchor="middle" fontSize={9} fontWeight="bold" fill="#0284c7" fontFamily="monospace">
          Qc_cáp = {String(o.Qc_collector_kVAr)} kVAr ({String(o.Qc_collector_MVAr)} MVAr)
        </text>
        {segments.map((seg, i) => {
          const stp = String(seg.segment_type || "cable");
          const col = stp === "submarine" ? "#0284c7" : stp === "ohl" ? "#d97706" : "#1d4ed8";
          const y = 44 + i * 30;
          return (
            <g key={i} transform={`translate(8, ${y})`}>
              <rect x={0} y={0} width={210} height={24} rx={4} fill="#ffffff" stroke={col} strokeWidth={1} />
              <line x1={6} y1={12} x2={24} y2={12} stroke={col} strokeWidth={2.5} strokeDasharray={stp === "ohl" ? "4 2" : undefined} />
              <text x={30} y={10} fontSize={8.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">
                {String(seg.segment_id || `F${i + 1}`)} [{stp === "submarine" ? "BIỂN" : stp === "ohl" ? "ĐZ" : "ĐẤT"}]
              </text>
              <text x={30} y={20} fontSize={8} fill="#475569" fontFamily="monospace">
                L={String(seg.length_km)}km · B={String(seg.B_mS_km)}mS · P={String(seg.P_downstream_MW)}MW
              </text>
            </g>
          );
        })}
      </g>

      <line x1={408} y1={113} x2={466} y2={113} stroke="#0f172a" strokeWidth={2.5} />
      <line x1={466} y1={68} x2={466} y2={160} stroke="#0f172a" strokeWidth={5} />
      <text x={466} y={58} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#0f172a">TC {String(inputs.U_collector_kV)}kV</text>

      <line x1={466} y1={150} x2={466} y2={182} stroke="#7c3aed" strokeWidth={2.5} />
      <g transform="translate(414, 182)">
        <rect x={0} y={0} width={154} height={64} rx={6} fill={st === "FAIL" ? "#fef2f2" : "#f5f3ff"} stroke={st === "FAIL" ? "#dc2626" : "#7c3aed"} strokeWidth={1.8} />
        <text x={77} y={15} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#5b21b6">BÙ SVG (±MVAr)</text>
        <text x={77} y={31} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">Lắp: ±{String(inputs.svg_installed_MVAr)} MVAr</text>
        <text x={77} y={46} textAnchor="middle" fontSize={8.5} fill={st === "FAIL" ? "#b91c1c" : "#15803d"} fontFamily="monospace">Tối ưu: ±{String(o.Q_svg_optimal_MVAr)} MVAr</text>
        <text x={77} y={58} textAnchor="middle" fontSize={7.8} fill="#64748b" fontFamily="monospace">BUG-08: +{String(o.delta_Qc_bug08_kVAr)} kVAr</text>
      </g>

      <line x1={466} y1={113} x2={526} y2={113} stroke="#0f172a" strokeWidth={2.5} />
      <circle cx={542} cy={113} r={16} fill="#fff7ed" stroke="#ea580c" strokeWidth={2} />
      <circle cx={562} cy={113} r={16} fill="#fff7ed" stroke="#ea580c" strokeWidth={2} />
      <text x={552} y={88} textAnchor="middle" fontSize={9} fontWeight="bold" fill="#9a3412" fontFamily="monospace">MBA {String(inputs.mba_main_Sn_MVA)}MVA</text>
      <text x={552} y={144} textAnchor="middle" fontSize={8.5} fill="#9a3412" fontFamily="monospace">uk={String(inputs.mba_main_uk_pct)}%</text>

      <line x1={578} y1={113} x2={704} y2={113} stroke="#ea580c" strokeWidth={3} strokeDasharray="6 3" />
      <text x={641} y={96} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#9a3412" fontFamily="monospace">ĐZ {String(inputs.U_poc_kV)} kV</text>
      <text x={641} y={108} textAnchor="middle" fontSize={8} fill="#475569" fontFamily="monospace">L={String(inputs.export_line_L_km)} km</text>

      <g transform="translate(704, 68)">
        <rect x={0} y={0} width={136} height={92} rx={8} fill={st === "FAIL" ? "#fef2f2" : "#eff6ff"} stroke={st === "FAIL" ? "#dc2626" : "#2563eb"} strokeWidth={2.2} />
        <text x={68} y={20} textAnchor="middle" fontSize={10} fontWeight="bold" fill="#1e3a8a">ĐIỂM ĐẤU NỐI POC</text>
        <text x={68} y={38} textAnchor="middle" fontSize={10.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">{String(inputs.U_poc_kV)} kV</text>
        <text x={68} y={54} textAnchor="middle" fontSize={9} fill="#1d4ed8" fontFamily="monospace">Yêu cầu ±{String(o.Q_req_poc_MVAr)} MVAr</text>
        <text x={68} y={69} textAnchor="middle" fontSize={8.5} fill="#0f766e" fontFamily="monospace">Phát+{String(o.Q_svg_phat_MVAr)} / Hút-{String(o.Q_svg_hut_MVAr)}</text>
        <StatusBadge x={46} y={74} status={st} />
      </g>
    </svg>
  );
}

/**
 * WB08: Dynamic Multi-Turbine & Substation Earthing Grid + 2-Layer Soil Stratigraphy (IEEE 80-2013)
 */
function SldWB08({ result }: { result: ModuleCalcResponse }) {
  const o = result.outputs as Record<string, unknown>;
  const sites = (Array.isArray(o.sites_summary) ? o.sites_summary : []) as Array<Record<string, unknown>>;
  const cols = Math.min(3, Math.max(1, sites.length));
  const rows = Math.ceil(Math.max(1, sites.length) / cols);
  const cardW = 264;
  const cardH = 162;
  const gap = 16;
  const svgW = Math.max(660, cols * cardW + (cols + 1) * gap);
  const svgH = 66 + rows * (cardH + gap) + 16;

  return (
    <svg viewBox={`0 0 ${svgW} ${svgH}`} className="w-full h-auto bg-white">
      <rect x={0} y={0} width={svgW} height={34} fill="#78350f" />
      <text x={14} y={21} fontSize={11} fontWeight="bold" fill="#fef3c7">
        WB08 — TIẾP ĐỊA WTG &amp; TBA + ĐỊA CHẤT 2 LỚP ({sites.length} VỊ TRÍ — IEEE 80)
      </text>
      <StatusBadge x={svgW - 58} y={9} status={result.overall_status} />

      <line x1={gap} y1={50} x2={svgW - gap} y2={50} stroke="#15803d" strokeWidth={2.5} strokeDasharray="6 3" />
      <text x={svgW / 2} y={46} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#166534" fontFamily="monospace">
        DÂY TIẾP ĐỊA LIÊN KẾT MẠNG THU GOM (PE / VỎ CÁP)
      </text>

      {sites.map((st, idx) => {
        const c = idx % cols;
        const r = Math.floor(idx / cols);
        const x = gap + c * (cardW + gap);
        const y = 66 + r * (cardH + gap);
        const siteStatus = String(st.status || "PASS");
        const sc = statusColor(siteStatus);
        const isTba = String(st.design_mode) === "substation_grid";

        return (
          <g key={idx} transform={`translate(${x}, ${y})`}>
            {r === 0 && <line x1={cardW / 2} y1={-16} x2={cardW / 2} y2={0} stroke="#15803d" strokeWidth={2} />}
            <rect x={0} y={0} width={cardW} height={cardH} rx={8} fill={sc.fill} fillOpacity={0.3} stroke={sc.stroke} strokeWidth={1.8} />
            <text x={10} y={18} fontSize={10.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">
              {String(st.site_id || `TB${idx + 1}`)} ({isTba ? "Lưới TBA" : "Móng WTG"})
            </text>
            <StatusBadge x={cardW - 52} y={6} status={siteStatus} />

            {/* Mesh Grid + 2-Layer Soil Mini-Section */}
            <g transform="translate(12, 28)">
              {/* Top-down mesh */}
              <rect x={0} y={0} width={72} height={52} fill="#ffffff" stroke="#b45309" strokeWidth={1.4} />
              {[18, 36, 54].map((gx) => <line key={gx} x1={gx} y1={0} x2={gx} y2={52} stroke="#d97706" strokeWidth={0.9} />)}
              {[17, 34].map((gy) => <line key={gy} x1={0} y1={gy} x2={72} y2={gy} stroke="#d97706" strokeWidth={0.9} />)}
              <circle cx={0} cy={0} r={2.5} fill="#0f172a" />
              <circle cx={72} cy={0} r={2.5} fill="#0f172a" />
              <circle cx={0} cy={52} r={2.5} fill="#0f172a" />
              <circle cx={72} cy={52} r={2.5} fill="#0f172a" />
              {/* 2-Layer Soil bar below */}
              <rect x={0} y={60} width={72} height={22} fill="#fef3c7" stroke="#d97706" strokeWidth={0.9} />
              <text x={36} y={74} textAnchor="middle" fontSize={7.8} fontWeight="bold" fill="#92400e" fontFamily="monospace">ρ1={String(st.rho_1_ohm_m)}</text>
              <rect x={0} y={82} width={72} height={24} fill="#fde68a" stroke="#b45309" strokeWidth={0.9} />
              <text x={36} y={97} textAnchor="middle" fontSize={7.8} fontWeight="bold" fill="#78350f" fontFamily="monospace">ρ2={String(st.rho_2_ohm_m)}</text>
              {/* Deep well vertical shaft */}
              <line x1={62} y1={52} x2={62} y2={106} stroke="#2563eb" strokeWidth={2.5} />
            </g>

            {/* Engineering Results */}
            <g transform="translate(94, 34)" fontFamily="monospace" fontSize={9}>
              <text x={0} y={10} fontWeight="bold" fill="#0f172a">R_g = {String(st.R_total_ohm)} Ω</text>
              <text x={0} y={28} fontWeight="bold" fill={Number(st.E_m_V) > Number(st.U_tx_V) ? "#b91c1c" : "#15803d"}>
                Em = {String(st.E_m_V)} V
              </text>
              <text x={0} y={40} fill="#64748b">U_tx ≤ {String(st.U_tx_V)} V</text>
              <text x={0} y={58} fontWeight="bold" fill={Number(st.E_s_V) > Number(st.U_b_V) ? "#b91c1c" : "#15803d"}>
                Es = {String(st.E_s_V)} V
              </text>
              <text x={0} y={70} fill="#64748b">U_b ≤ {String(st.U_b_V)} V</text>
              <text x={0} y={92} fontSize={8} fill="#1d4ed8">Cọc sâu + Lưới IEEE 80</text>
              <text x={0} y={106} fontSize={8} fill="#475569">Đất 2 lớp (Ω·m)</text>
            </g>
          </g>
        );
      })}
    </svg>
  );
}

/**
 * WB09: Single-Line & Elevation Schematic for 22-500 kV Overhead Line (All 5 Sub-Items)
 */
function SldWB09({ inputs, result }: { inputs: Record<string, unknown>; result: ModuleCalcResponse }) {
  const o = result.outputs as Record<string, unknown>;
  const c = result.checks;
  return (
    <svg viewBox="0 0 840 276" className="w-full h-auto bg-white">
      <rect x={0} y={0} width={840} height={34} fill="#1e3a8a" />
      <text x={14} y={21} fontSize={12} fontWeight="bold" fill="#eff6ff">
        WB09 — MẶT CẮT THIẾT KẾ ĐƯỜNG DÂY TRÊN KHÔNG {String(inputs.Un_kV)} kV ({String(o.acsr_name)} + {String(o.opgw_name)})
      </text>
      <StatusBadge x={782} y={9} status={result.overall_status} />

      <line x1={30} y1={226} x2={810} y2={226} stroke="#78350f" strokeWidth={2.5} />
      <text x={420} y={244} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#78350f" fontFamily="monospace">
        Mặt đất tự nhiên — Khoảng cột L = {String(inputs.span_L_m)} m (L_3k = {String(o.L_3k_m)} m · p2 = {String(o.p2_wind_daN_m)} daN/m)
      </text>

      {[120, 720].map((tx, idx) => (
        <g key={idx}>
          <polygon points={`${tx},54 ${tx - 24},226 ${tx + 24},226`} fill="#f1f5f9" stroke="#334155" strokeWidth={2} />
          <line x1={tx - 28} y1={96} x2={tx + 28} y2={96} stroke="#334155" strokeWidth={3} />
          <line x1={idx === 0 ? tx + 24 : tx - 24} y1={96} x2={idx === 0 ? tx + 24 : tx - 24} y2={116} stroke="#0891b2" strokeWidth={4} strokeDasharray="3 2" />
          <line x1={tx - 16} y1={226} x2={tx - 44} y2={248} stroke="#16a34a" strokeWidth={2} />
          <line x1={tx + 16} y1={226} x2={tx + 44} y2={248} stroke="#16a34a" strokeWidth={2} />
        </g>
      ))}

      {/* OPGW Top Wire (9B) */}
      <path d="M 120 56 Q 420 82 720 56" fill="none" stroke="#d97706" strokeWidth={2} strokeDasharray="5 3" />
      <g transform="translate(230, 40)">
        <rect x={0} y={0} width={380} height={24} rx={4} fill="#fffbeb" stroke="#d97706" strokeWidth={1.2} />
        <text x={8} y={15} fontSize={9} fontWeight="bold" fill="#92400e" fontFamily="monospace">
          9B OPGW: {String(o.opgw_name)} | Icp={String(o.I_cp_opgw_kA)}kA vs {String(o.I_req_opgw_kA)}kA
        </text>
        <StatusBadge x={332} y={4} status={c[1]?.status || "PASS"} />
      </g>

      {/* Main Conductor Catenary */}
      <path d="M 144 116 Q 420 192 696 116" fill="none" stroke="#1d4ed8" strokeWidth={3} />
      {/* Vertical clearance dashed line */}
      <line x1={420} y1={154} x2={420} y2={226} stroke="#15803d" strokeWidth={1.6} strokeDasharray="3 2" />
      <text x={428} y={208} fontSize={9} fontWeight="bold" fill="#166534" fontFamily="monospace">
        H_đất = {String(o.H_ground_m)} m
      </text>

      <g transform="translate(172, 114)">
        <rect x={0} y={0} width={228} height={42} rx={5} fill="#eff6ff" stroke="#2563eb" strokeWidth={1.2} />
        <text x={8} y={15} fontSize={9} fontWeight="bold" fill="#1e3a8a" fontFamily="monospace">9A: {String(o.acsr_name).split(" (")[0]}</text>
        <text x={8} y={31} fontSize={8.5} fill="#0f172a" fontFamily="monospace">I={String(c[0]?.value ?? inputs.I_load_A)}A | QCVN={String(o.I_qcvn_A)}A | IEEE={String(o.I_ieee738_A)}A</text>
        <StatusBadge x={180} y={4} status={c[0]?.status || "PASS"} />
      </g>

      <g transform="translate(422, 114)">
        <rect x={0} y={0} width={246} height={42} rx={5} fill="#f5f3ff" stroke="#7c3aed" strokeWidth={1.2} />
        <text x={8} y={15} fontSize={9} fontWeight="bold" fill="#5b21b6" fontFamily="monospace">9C ĐỘ VÕNG: f={String(o.sag_maxT_m)}m | σ2={String(o.sigma_m2_daN_mm2)}</text>
        <text x={8} y={31} fontSize={8.5} fill="#0f172a" fontFamily="monospace">H_đất={String(o.H_ground_m)}m ≥ {String(o.H_qcvn_min_m)}m (H_treo={String(inputs.H_attach_m)}m)</text>
        <StatusBadge x={198} y={4} status={c[2]?.status || "PASS"} />
      </g>

      <g transform="translate(24, 156)">
        <rect x={0} y={0} width={140} height={46} rx={5} fill="#ecfeff" stroke="#0891b2" strokeWidth={1.2} />
        <text x={6} y={14} fontSize={8.5} fontWeight="bold" fill="#155e75" fontFamily="monospace">9D CÁCH ĐIỆN</text>
        <text x={6} y={28} fontSize={8.5} fill="#0f172a" fontFamily="monospace">{String(o.n_do)} đỡ / {String(o.n_neo)} neo</text>
        <text x={6} y={40} fontSize={8} fill="#475569" fontFamily="monospace">F={String(o.F_ins_req_kN)} kN</text>
        <StatusBadge x={92} y={4} status={c[3]?.status || "PASS"} />
      </g>

      <g transform="translate(668, 156)">
        <rect x={0} y={0} width={154} height={46} rx={5} fill="#f0fdf4" stroke="#16a34a" strokeWidth={1.2} />
        <text x={6} y={14} fontSize={8.5} fontWeight="bold" fill="#166534" fontFamily="monospace">9E NỐI ĐẤT CỘT</text>
        <text x={6} y={28} fontSize={8.5} fill="#0f172a" fontFamily="monospace">R_ht={String(o.R_ht_ohm)}Ω ≤ {String(o.R_cp_ohm)}Ω</text>
        <text x={6} y={40} fontSize={8} fill="#475569" fontFamily="monospace">{String(inputs.n_rays)} tia × {String(inputs.L_ray_m)}m</text>
        <StatusBadge x={106} y={4} status={c[4]?.status || "PASS"} />
      </g>
    </svg>
  );
}

/**
 * WB10: Power-to-Cashflow DPPA Architecture & 6-Config FIRR vs WACC Visual Comparison
 */
function SldWB10({ inputs, result }: { inputs: Record<string, unknown>; result: ModuleCalcResponse }) {
  const o = result.outputs as Record<string, unknown>;
  const six = (Array.isArray(o.six_configs) ? o.six_configs : []) as Array<Record<string, unknown>>;
  const wacc = Number(o.wacc_pct ?? 8.5);
  const st = result.overall_status;

  return (
    <svg viewBox="0 0 880 320" className="w-full h-auto bg-white">
      <rect x={0} y={0} width={880} height={34} fill="#312e81" />
      <text x={14} y={21} fontSize={11.5} fontWeight="bold" fill="#eef2ff">
        WB10 — KIẾN TRÚC DÒNG NĂNG LƯỢNG &amp; 3 DÒNG TIỀN TÁCH BẠCH (FCFF / FCFE / ECF — NĐ 57/2025/NĐ-CP)
      </text>
      <StatusBadge x={822} y={9} status={st} />

      {/* Top Row: Energy -> DPPA -> 3 Cashflow Channels */}
      <g transform="translate(18, 48)" fontFamily="monospace">
        <rect x={0} y={0} width={154} height={74} rx={8} fill="#ecfdf5" stroke="#10b981" strokeWidth={1.8} />
        <text x={77} y={20} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#065f46">NGUỒN NLTT + BESS</text>
        <text x={77} y={39} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#0f172a">Gió: {String(inputs.P_wind_MW)} MW</text>
        <text x={77} y={54} textAnchor="middle" fontSize={8.5} fill="#047857">ĐMT: {String(inputs.P_solar_MW ?? 0)} MW</text>
        <text x={77} y={67} textAnchor="middle" fontSize={8} fill="#475569">CF = {String(inputs.cf_wind_pct)}%</text>

        <line x1={154} y1={37} x2={194} y2={37} stroke="#334155" strokeWidth={2.5} />

        <rect x={194} y={0} width={186} height={74} rx={8} fill="#fff7ed" stroke="#ea580c" strokeWidth={1.8} />
        <text x={287} y={20} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#9a3412">TỔN THẤT &amp; GIÁ DPPA</text>
        <text x={287} y={39} textAnchor="middle" fontSize={10} fontWeight="bold" fill="#0f172a">{String(inputs.dppa_price_USD_MWh)} USD/MWh</text>
        <text x={287} y={54} textAnchor="middle" fontSize={8.5} fill="#c2410c">k_loss={String(inputs.k_loss_pct)}% · Curt={String(inputs.curtailment_pct)}%</text>
        <text x={287} y={67} textAnchor="middle" fontSize={8} fill="#475569">LCOE = {String(o.lcoe_USD_MWh)} USD/MWh</text>

        <line x1={380} y1={37} x2={418} y2={37} stroke="#334155" strokeWidth={2.5} />

        {/* 3 Separated Cashflow Channels (Fix BUG-14) */}
        <rect x={418} y={0} width={426} height={74} rx={8} fill="#eff6ff" stroke="#2563eb" strokeWidth={1.8} />
        <text x={631} y={18} textAnchor="middle" fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
          3 KÊNH DÒNG TIỀN TÁCH BẠCH (WACC = {wacc}% · HOÀN VỐN = {String(o.payback_yr)} NĂM)
        </text>
        <text x={432} y={40} fontSize={10} fontWeight="bold" fill="#1d4ed8">FCFF → Project FIRR = {String(o.project_firr_pct)}%</text>
        <text x={432} y={60} fontSize={10} fontWeight="bold" fill="#7c3aed">FCFE → Equity FIRR = {String(o.equity_firr_pct)}%</text>
        <text x={656} y={40} fontSize={10} fontWeight="bold" fill="#047857">ECF → EIRR = {String(o.eirr_pct)}%</text>
        <text x={656} y={60} fontSize={8.5} fill="#475569">SCF = 0.90 (Kinh tế)</text>
      </g>

      {/* Bottom: 6-Configuration Project FIRR Comparison Chart */}
      <rect x={18} y={136} width={844} height={170} rx={8} fill="#f8fafc" stroke="#cbd5e1" strokeWidth={1.2} />
      <text x={30} y={154} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
        SO SÁNH 6 CẤU HÌNH ĐẦU TƯ NLTT &amp; DPPA (PROJECT FIRR % vs WACC = {wacc}%)
      </text>

      {six.slice(0, 6).map((cfg, idx) => {
        const firr = Number(cfg.project_firr_pct ?? 0);
        const ok = firr > wacc;
        const barW = Math.min(360, Math.max(8, (firr / 20) * 360));
        const y = 166 + idx * 22;
        return (
          <g key={idx} transform={`translate(30, ${y})`} fontFamily="monospace">
            <text x={0} y={13} fontSize={8.8} fontWeight="bold" fill="#0f172a">{String(cfg.label).slice(0, 32)}</text>
            <rect x={232} y={2} width={360} height={14} rx={3} fill="#e2e8f0" />
            <rect x={232} y={2} width={barW} height={14} rx={3} fill={ok ? "#16a34a" : "#dc2626"} />
            {/* WACC marker line */}
            <line x1={232 + (wacc / 20) * 360} y1={0} x2={232 + (wacc / 20) * 360} y2={18} stroke="#f59e0b" strokeWidth={2} />
            <text x={604} y={13} fontSize={8.8} fontWeight="bold" fill={ok ? "#166534" : "#b91c1c"}>
              FIRR={firr}% | LCOE={String(cfg.lcoe_USD_MWh)}
            </text>
            <StatusBadge x={776} y={0} status={ok ? "PASS" : "FAIL"} />
          </g>
        );
      })}
    </svg>
  );
}

export default function SingleLineDiagramSvg({ wbId, inputs, result, compact = false }: SingleLineDiagramSvgProps) {
  return (
    <div className={compact ? "rounded-lg border border-slate-300 bg-white overflow-x-auto shadow-sm" : "p-4 bg-slate-100/80 min-h-full"}>
      <div className={compact ? "" : "max-w-[1120px] mx-auto rounded-xl border-2 border-slate-300 bg-white shadow-md overflow-x-auto"}>
        {wbId === "WB01" ? (
          <SldWB01 inputs={inputs} result={result} />
        ) : wbId === "WB02" ? (
          <SldWB02 inputs={inputs} result={result} />
        ) : wbId === "WB03" ? (
          <SldWB03 inputs={inputs} result={result} />
        ) : wbId === "WB04" ? (
          <SldWB04 inputs={inputs} result={result} />
        ) : wbId === "WB05" ? (
          <SldWB05 inputs={inputs} result={result} />
        ) : wbId === "WB06" ? (
          <SldWB06 inputs={inputs} result={result} />
        ) : wbId === "WB07" ? (
          <SldWB07 inputs={inputs} result={result} />
        ) : wbId === "WB08" ? (
          <SldWB08 result={result} />
        ) : wbId === "WB09" ? (
          <SldWB09 inputs={inputs} result={result} />
        ) : (
          <SldWB10 inputs={inputs} result={result} />
        )}
      </div>
    </div>
  );
}
