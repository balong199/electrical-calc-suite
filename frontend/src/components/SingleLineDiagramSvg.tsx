"use client";

import React, { useEffect, useState } from "react";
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
 * WB08 v3.1: 4-View Dynamic Earthing CAD Diagrams:
 *   (1) Onshore Plan View: Foundation Ring + Dynamic Square Grid (nx×ny) + Rods + Deep Wells + Schwarz Rm
 *   (2) Nearshore / Intertidal Cross-Section: High Pile Cap (RC Concrete / Steel Pipe) + High/Low Tide + Galvanic Red Alert
 *   (3) Offshore Cross-Section: Monopile / Jacket + Coating f_bare + GACP Anodes + Transition Piece + Sea GPR
 *   (4) Multi-Site Overview (TB1..TBn & TBA)
 */
function SldWB08({ inputs, result }: { inputs: Record<string, unknown>; result: ModuleCalcResponse }) {
  const o = result.outputs as Record<string, unknown>;
  const sites = (Array.isArray(o.sites_summary) ? o.sites_summary : []) as Array<Record<string, unknown>>;
  const wenner = (o.wenner && typeof o.wenner === "object" ? o.wenner : {}) as Record<string, unknown>;
  const nearshore = (o.nearshore && typeof o.nearshore === "object" ? o.nearshore : {}) as Record<string, unknown>;
  const offshore = (o.offshore && typeof o.offshore === "object" ? o.offshore : {}) as Record<string, unknown>;

  const modeToView = (m: unknown): "onshore" | "nearshore" | "offshore" | "multisite" => {
    const s = String(m ?? "onshore_ring_square_grid");
    if (s === "nearshore_high_pile") return "nearshore";
    if (s === "offshore_monopile_jacket") return "offshore";
    if ((s === "substation_grid" || s === "substation_ieee80") && sites.length > 1) return "multisite";
    return "onshore";
  };

  const [view, setView] = useState<"onshore" | "nearshore" | "offshore" | "multisite">(() =>
    modeToView(inputs.design_mode ?? o.design_mode)
  );

  useEffect(() => {
    setView(modeToView(inputs.design_mode ?? o.design_mode));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [inputs.design_mode]);

  const fmt = (v: unknown, fallback = "—") => (v === null || v === undefined || Number.isNaN(Number(v)) ? fallback : String(v));

  // Shared numeric parameters
  const Lx = Math.max(4, Number(inputs.L_x_m ?? 22));
  const Ly = Math.max(4, Number(inputs.L_y_m ?? 22));
  const Dsp = Math.max(1, Number(inputs.D_spacing_m ?? 4.4));
  const rRing = Math.max(2, Number(inputs.r_ring_m ?? 9.5));
  const nRods = Math.max(0, Math.round(Number(inputs.n_rods ?? 8)));
  const nWells = Math.max(0, Math.round(Number(inputs.n_deep_wells ?? 1)));
  const LWell = Number(inputs.L_well_m ?? 30);
  const incRing = inputs.include_foundation_ring !== false;
  const incGrid = inputs.include_square_grid !== false;

  const Em = Number(o.E_m_V ?? 0);
  const Utx = Number(o.U_tx_V ?? 1);
  const Es = Number(o.E_s_V ?? 0);
  const Ub = Number(o.U_b_V ?? 1);
  const emOk = Em <= Utx;
  const esOk = Es <= Ub;

  const nsGalvanic = Boolean(nearshore.galvanic_alert);
  const nsPileType = String(nearshore.pile_type ?? inputs.nearshore_pile_type ?? "rc_concrete");
  const nsMaterial = String(nearshore.material ?? inputs.nearshore_material ?? "ss316l");
  const nsNPiles = Math.max(2, Math.round(Number(inputs.nearshore_n_piles ?? 12)));
  const nsHTide = Number(inputs.nearshore_h_tide_max_m ?? 4.0);
  const nsLEmb = Number(inputs.nearshore_L_emb_m ?? 22.0);
  const nsRhoMud = Number(inputs.nearshore_rho_mud_ohm_m ?? 25.0);
  const nsRLow = Number(nearshore.R_low_tide_ohm ?? 0);
  const nsRHigh = Number(nearshore.R_high_tide_ohm ?? 0);

  const offType = String(offshore.offshore_type ?? inputs.offshore_type ?? "monopile");
  const offD = Number(inputs.offshore_D_m ?? 7.0);
  const offHWater = Number(inputs.offshore_h_water_m ?? 25.0);
  const offLEmb = Number(inputs.offshore_L_emb_m ?? 30.0);
  const offFBare = Number(offshore.f_bare ?? inputs.offshore_f_bare ?? 0.15);
  const offNLegs = Math.max(3, Math.min(4, Math.round(Number(inputs.offshore_n_legs ?? 4))));
  const offGacp = offshore.gacp_compatible !== false;
  const offR = Number(offshore.R_offshore_ohm ?? 0);
  const offGpr = Number(offshore.GPR_sea_V ?? 0);

  // Dynamic Onshore Plan geometry
  const nxDraw = Math.min(9, Math.max(2, Math.round(Lx / Dsp) + 1));
  const nyDraw = Math.min(8, Math.max(2, Math.round(Ly / Dsp) + 1));
  const gridBoxX = 56;
  const gridBoxY = 76;
  const gridBoxW = 356;
  const gridBoxH = 228;
  const ringRpx = Math.min(gridBoxW, gridBoxH) * 0.44 * Math.min(1.05, Math.max(0.35, (2 * rRing) / Math.max(Lx, Ly)));
  const cxGrid = gridBoxX + gridBoxW / 2;
  const cyGrid = gridBoxY + gridBoxH / 2;

  // Compute perimeter rod positions
  const rodCoords: Array<{ x: number; y: number }> = [];
  const rodsToDraw = Math.min(24, nRods);
  for (let i = 0; i < rodsToDraw; i++) {
    const t = i / Math.max(1, rodsToDraw);
    const perim = 2 * (gridBoxW + gridBoxH);
    const dist = t * perim;
    if (dist <= gridBoxW) rodCoords.push({ x: gridBoxX + dist, y: gridBoxY });
    else if (dist <= gridBoxW + gridBoxH) rodCoords.push({ x: gridBoxX + gridBoxW, y: gridBoxY + (dist - gridBoxW) });
    else if (dist <= 2 * gridBoxW + gridBoxH) rodCoords.push({ x: gridBoxX + gridBoxW - (dist - gridBoxW - gridBoxH), y: gridBoxY + gridBoxH });
    else rodCoords.push({ x: gridBoxX, y: gridBoxY + gridBoxH - (dist - 2 * gridBoxW - gridBoxH) });
  }

  // Deep well corners
  const wellCorners = [
    { x: gridBoxX + 12, y: gridBoxY + 12 },
    { x: gridBoxX + gridBoxW - 12, y: gridBoxY + 12 },
    { x: gridBoxX + gridBoxW - 12, y: gridBoxY + gridBoxH - 12 },
    { x: gridBoxX + 12, y: gridBoxY + gridBoxH - 12 },
  ];

  // Multi-site SVG dimensions
  const cols = Math.min(3, Math.max(1, sites.length));
  const rows = Math.ceil(Math.max(1, sites.length) / cols);
  const cardW = 264;
  const cardH = 162;
  const gap = 16;
  const msSvgW = Math.max(660, cols * cardW + (cols + 1) * gap);
  const msSvgH = 66 + rows * (cardH + gap) + 16;

  return (
    <div className="bg-white">
      {/* Interactive 4-View Selector Bar */}
      <div className="flex flex-wrap items-center gap-1.5 border-b border-slate-200 bg-slate-50 px-3 py-1.5 text-[11px]">
        <span className="font-bold text-slate-600 mr-1">Hình vẽ kỹ thuật WB08:</span>
        {(
          [
            { id: "onshore", label: "1. Trên bờ (Vòng móng + Lưới)" },
            { id: "nearshore", label: nsGalvanic ? "2. Gần bờ (⚠ Ăn mòn Đỏ)" : "2. Gần bờ / Bãi triều" },
            { id: "offshore", label: `3. Ngoài khơi (${offType === "jacket" ? "Jacket" : "Monopile"})` },
            { id: "multisite", label: `4. Nhiều TB & TBA (${sites.length})` },
          ] as const
        ).map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setView(tab.id)}
            className={`rounded px-2.5 py-0.5 font-semibold transition ${
              view === tab.id
                ? tab.id === "nearshore" && nsGalvanic
                  ? "bg-red-600 text-white"
                  : "bg-amber-800 text-white"
                : "border border-slate-300 bg-white text-slate-700 hover:bg-amber-50"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* VIEW 1: ONSHORE PLAN VIEW (FOUNDATION RING + SQUARE GRID + SCHWARZ Rm + DEEP WELLS) */}
      {view === "onshore" && (
        <svg viewBox="0 0 880 360" className="w-full h-auto bg-white">
          <rect x={0} y={0} width={880} height={34} fill="#78350f" />
          <text x={14} y={21} fontSize={11} fontWeight="bold" fill="#fef3c7">
            WB08.2 — MẶT BẰNG TIẾP ĐỊA TUABIN TRÊN BỜ: VÒNG MÓNG + LƯỚI VUÔNG &amp; GIẾNG SÂU (IEEE 80-2013)
          </text>
          <StatusBadge x={822} y={9} status={result.overall_status} />

          {/* Left CAD Panel: Plan View */}
          <rect x={14} y={44} width={452} height={304} rx={8} fill="#fffbeb" stroke="#d97706" strokeWidth={1.2} />
          <text x={26} y={62} fontSize={9.5} fontWeight="bold" fill="#92400e">
            MẶT BẰNG BỐ TRÍ (PLAN VIEW): {Lx}m × {Ly}m · Bước D = {Dsp}m · r_móng = {rRing}m
          </text>

          {/* Outer Square Grid */}
          {incGrid ? (
            <g>
              <rect x={gridBoxX} y={gridBoxY} width={gridBoxW} height={gridBoxH} fill="#ffffff" stroke="#b45309" strokeWidth={2.2} />
              {Array.from({ length: nxDraw - 2 }).map((_, i) => {
                const gx = gridBoxX + ((i + 1) * gridBoxW) / (nxDraw - 1);
                return <line key={`vx-${i}`} x1={gx} y1={gridBoxY} x2={gx} y2={gridBoxY + gridBoxH} stroke="#d97706" strokeWidth={1.1} strokeDasharray="4 2" />;
              })}
              {Array.from({ length: nyDraw - 2 }).map((_, j) => {
                const gy = gridBoxY + ((j + 1) * gridBoxH) / (nyDraw - 1);
                return <line key={`hy-${j}`} x1={gridBoxX} y1={gy} x2={gridBoxX + gridBoxW} y2={gy} stroke="#d97706" strokeWidth={1.1} strokeDasharray="4 2" />;
              })}
            </g>
          ) : (
            <rect x={gridBoxX} y={gridBoxY} width={gridBoxW} height={gridBoxH} fill="#ffffff" stroke="#cbd5e1" strokeWidth={1.2} strokeDasharray="6 4" />
          )}

          {/* Circular WTG Foundation Ring + Equipotential Bonding Straps */}
          {incRing && (
            <g>
              {/* 4 Radial Bonding Straps linking Ring to Grid */}
              <line x1={cxGrid - ringRpx} y1={cyGrid} x2={gridBoxX} y2={cyGrid} stroke="#15803d" strokeWidth={2} />
              <line x1={cxGrid + ringRpx} y1={cyGrid} x2={gridBoxX + gridBoxW} y2={cyGrid} stroke="#15803d" strokeWidth={2} />
              <line x1={cxGrid} y1={cyGrid - ringRpx} x2={cxGrid} y2={gridBoxY} stroke="#15803d" strokeWidth={2} />
              <line x1={cxGrid} y1={cyGrid + ringRpx} x2={cxGrid} y2={gridBoxY + gridBoxH} stroke="#15803d" strokeWidth={2} />
              {/* Foundation Ring Conductor */}
              <circle cx={cxGrid} cy={cyGrid} r={ringRpx} fill="#ffedd5" fillOpacity={0.55} stroke="#ea580c" strokeWidth={3} />
              {/* Inner Concrete Foundation & Steel Tower Base */}
              <circle cx={cxGrid} cy={cyGrid} r={ringRpx * 0.72} fill="#e2e8f0" stroke="#64748b" strokeWidth={1.4} strokeDasharray="4 2" />
              <circle cx={cxGrid} cy={cyGrid} r={Math.max(18, ringRpx * 0.34)} fill="#334155" stroke="#0f172a" strokeWidth={1.6} />
              <text x={cxGrid} y={cyGrid + 3} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#f8fafc" fontFamily="monospace">
                {String(inputs.turbine_id ?? "TB1")}
              </text>
              <text x={cxGrid} y={cyGrid + ringRpx * 0.56} textAnchor="middle" fontSize={7.8} fontWeight="bold" fill="#9a3412" fontFamily="monospace">
                Vòng móng r={rRing}m
              </text>
            </g>
          )}

          {/* Perimeter Vertical Rods */}
          {rodCoords.map((pt, idx) => (
            <circle key={`rod-${idx}`} cx={pt.x} cy={pt.y} r={3.6} fill="#15803d" stroke="#ffffff" strokeWidth={0.9} />
          ))}

          {/* Deep Well Boreholes */}
          {wellCorners.slice(0, Math.min(4, nWells)).map((pt, idx) => (
            <g key={`well-${idx}`}>
              <circle cx={pt.x} cy={pt.y} r={7} fill="#dbeafe" stroke="#1d4ed8" strokeWidth={2} />
              <circle cx={pt.x} cy={pt.y} r={2.5} fill="#1d4ed8" />
            </g>
          ))}

          {/* Dimension labels & Legend */}
          <text x={cxGrid} y={gridBoxY + gridBoxH + 15} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#78350f" fontFamily="monospace">
            Lx = {Lx} m ({nxDraw} thanh) · L_c = {fmt(o.L_c_m)} m
          </text>
          <text x={28} y={cyGrid} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#78350f" fontFamily="monospace" transform={`rotate(-90, 28, ${cyGrid})`}>
            Ly = {Ly} m ({nyDraw} thanh)
          </text>

          {/* Mini Legend row at bottom of left panel */}
          <g transform="translate(26, 330)" fontSize={8} fontFamily="monospace" fill="#334155">
            <circle cx={5} cy={3} r={3.5} fill="#15803d" />
            <text x={13} y={6}>Cọc ({nRods}×{String(inputs.L_rod_m ?? 2.4)}m)</text>
            <circle cx={120} cy={3} r={5} fill="#dbeafe" stroke="#1d4ed8" strokeWidth={1.6} />
            <text x={130} y={6}>Giếng sâu ({nWells}×{LWell}m)</text>
            <line x1={264} y1={3} x2={280} y2={3} stroke="#ea580c" strokeWidth={3} />
            <text x={285} y={6}>Vòng móng ({incRing ? "BẬT" : "TẮT"})</text>
          </g>

          {/* Right Panel 1: 2-Layer Soil Stratigraphy & Wenner Fit */}
          <rect x={478} y={44} width={388} height={92} rx={8} fill="#f8fafc" stroke="#94a3b8" strokeWidth={1.2} />
          <text x={490} y={61} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
            1. ĐỊA CHẤT 2 LỚP (WENNER 4 CỌC — RMS = {fmt(wenner.rms_error_pct)}%)
          </text>
          <rect x={490} y={70} width={150} height={24} fill="#fef3c7" stroke="#d97706" strokeWidth={1} />
          <text x={565} y={85} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#92400e" fontFamily="monospace">
            Lớp 1: ρ1={String(inputs.rho_1_ohm_m ?? 250)} Ω·m (H1={String(inputs.h_layer1_m ?? 5)}m)
          </text>
          <rect x={490} y={94} width={150} height={30} fill="#fde68a" stroke="#b45309" strokeWidth={1} />
          <text x={565} y={112} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#78350f" fontFamily="monospace">
            Lớp 2: ρ2={String(inputs.rho_2_ohm_m ?? 120)} Ω·m (∞)
          </text>
          <g transform="translate(652, 74)" fontFamily="monospace" fontSize={8.8} fill="#0f172a">
            <text x={0} y={10} fontWeight="bold">ρ_eff = {fmt(o.rho_eff_ohm_m)} Ω·m</text>
            <text x={0} y={26}>Hệ số phản xạ K = {fmt(wenner.reflection_K)}</text>
            <text x={0} y={42}>Đá dăm Cs = {fmt(o.C_s)}</text>
          </g>

          {/* Right Panel 2: Schwarz Mutual Resistance Rm & Deep Well BUG-09 */}
          <rect x={478} y={146} width={388} height={96} rx={8} fill="#eff6ff" stroke="#2563eb" strokeWidth={1.2} />
          <text x={490} y={163} fontSize={9.5} fontWeight="bold" fill="#1e40af">
            2. ĐIỆN TRỞ TƯƠNG HỖ SCHWARZ (IEEE 80 EQ. 53) &amp; GIẾNG SÂU
          </text>
          <g transform="translate(490, 178)" fontFamily="monospace" fontSize={9} fill="#0f172a">
            <text x={0} y={6}>R1 (Lưới+Vòng) = {fmt(o.R_1_schwarz_ohm)} Ω</text>
            <text x={200} y={6}>R2 (Cọc) = {fmt(o.R_2_schwarz_ohm, "N/A")} Ω</text>
            <text x={0} y={24} fontWeight="bold" fill="#1d4ed8">Rm (Tương hỗ) = {fmt(o.R_m_schwarz_ohm)} Ω</text>
            <text x={200} y={24}>R_giếng = {fmt(o.R_well_single_ohm, "N/A")} Ω</text>
            <text x={0} y={44} fontSize={10.5} fontWeight="bold" fill="#0f766e">
              R_onshore = {fmt(o.R_onshore_ohm)} Ω
            </text>
            <text x={200} y={44} fontWeight="bold" fill="#475569">
              A_min (Eq.37) = {fmt(o.A_min_mm2)} mm²
            </text>
          </g>

          {/* Right Panel 3: Step & Touch Safety */}
          <rect x={478} y={252} width={388} height={96} rx={8} fill={emOk && esOk ? "#f0fdf4" : "#fef2f2"} stroke={emOk && esOk ? "#16a34a" : "#dc2626"} strokeWidth={1.4} />
          <text x={490} y={269} fontSize={9.5} fontWeight="bold" fill={emOk && esOk ? "#166534" : "#991b1b"}>
            3. KIỂM TRA AN TOÀN ÁP TIẾP XÚC &amp; ÁP BƯỚC (I_G = {fmt(o.I_G_A)} A)
          </text>
          <g transform="translate(490, 286)" fontFamily="monospace" fontSize={9.5}>
            <text x={0} y={8} fontWeight="bold" fill={emOk ? "#15803d" : "#b91c1c"}>
              Áp tiếp xúc Em = {fmt(o.E_m_V)} V  vs  U_tx ≤ {fmt(o.U_tx_V)} V
            </text>
            <StatusBadge x={316} y={-4} status={emOk ? "PASS" : "FAIL"} />
            <text x={0} y={32} fontWeight="bold" fill={esOk ? "#15803d" : "#b91c1c"}>
              Áp bước Es = {fmt(o.E_s_V)} V  vs  U_b ≤ {fmt(o.U_b_V)} V
            </text>
            <StatusBadge x={316} y={20} status={esOk ? "PASS" : "FAIL"} />
            <text x={0} y={52} fontSize={8.5} fill="#475569">
              GPR = {fmt(o.GPR_V)} V · Thời gian cắt t_s = {String(inputs.t_s_s ?? 0.5)} s · Người {String(inputs.body_weight_kg ?? 50)} kg
            </text>
          </g>
        </svg>
      )}

      {/* VIEW 2: NEARSHORE / INTERTIDAL HIGH PILE CAP + LOW/HIGH TIDE + GALVANIC ALERT */}
      {view === "nearshore" && (
        <svg viewBox="0 0 880 375" className="w-full h-auto bg-white">
          <rect x={0} y={0} width={880} height={34} fill="#0e7490" />
          <text x={14} y={21} fontSize={11} fontWeight="bold" fill="#ecfeff">
            WB08.3 — MẶT CẮT TIẾP ĐỊA TUABIN GẦN BỜ / BÃI TRIỀU (ĐÀI CỌC CAO — TRIỀU KIỆT &amp; TRIỀU CƯỜNG)
          </text>
          <StatusBadge x={822} y={9} status={nsGalvanic || nsRLow > 4.0 ? "FAIL" : "PASS"} />

          {/* Galvanic Corrosion Red Alert Banner */}
          {nsGalvanic && (
            <g transform="translate(14, 40)">
              <rect x={0} y={0} width={852} height={26} rx={5} fill="#dc2626" />
              <text x={426} y={17} textAnchor="middle" fontSize={10} fontWeight="bold" fill="#ffffff" fontFamily="monospace">
                ⚠ CẢNH BÁO ĐỎ ĂN MÒN GALVANIC (DNV-RP-B401): CẤM DÙNG ĐỒNG TRẦN TRONG NƯỚC MẶN — ĐỔI SANG INOX 316L / THÉP MẠ KẼM!
              </text>
            </g>
          )}

          {/* Left Cross-Section Diagram */}
          <g transform={`translate(14, ${nsGalvanic ? 72 : 44})`}>
            <rect x={0} y={0} width={474} height={294} rx={8} fill="#f0f9ff" stroke="#0284c7" strokeWidth={1.2} />
            <text x={12} y={18} fontSize={9.5} fontWeight="bold" fill="#075985">
              MẶT CẮT ĐÀI CỌC CAO ({nsPileType === "rc_concrete" ? "Cọc BTCT" : "Cọc Ống thép"} · N_p = {nsNPiles} cọc)
            </text>

            {/* WTG Tower Silhouette (shifted right to cx=305 to leave clean x=16..188 label column) */}
            <polygon points="290,26 320,26 328,84 282,84" fill="#e2e8f0" stroke="#334155" strokeWidth={1.8} />
            <text x={305} y={58} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">WTG</text>

            {/* Concrete High Pile Cap */}
            <rect x={198} y={84} width={214} height={28} rx={3} fill="#94a3b8" stroke="#334155" strokeWidth={2} />
            <text x={305} y={102} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#ffffff" fontFamily="monospace">
              ĐÀI CỌC CAO BTCT (NỐI ĐẲNG THẾ)
            </text>

            {/* Equipotential Bonding Bar on Pile Cap */}
            <line x1={210} y1={112} x2={400} y2={112} stroke={nsGalvanic ? "#dc2626" : "#16a34a"} strokeWidth={3.5} />

            {/* High Tide Seawater Zone */}
            <rect x={16} y={136} width={442} height={64} fill="#bae6fd" fillOpacity={0.75} />
            <path d="M 16 136 Q 40 131 64 136 T 112 136 T 160 136 T 208 136 T 256 136 T 304 136 T 352 136 T 400 136 T 458 136" fill="none" stroke="#0284c7" strokeWidth={2} />
            <rect x={20} y={142} width={164} height={46} rx={4} fill="#ffffff" fillOpacity={0.88} stroke="#38bdf8" strokeWidth={0.9} />
            <text x={26} y={157} fontSize={8.2} fontWeight="bold" fill="#0369a1" fontFamily="monospace">
              Triều cường: h_max = {nsHTide} m
            </text>
            <text x={26} y={171} fontSize={7.8} fill="#0c4a6e" fontFamily="monospace">
              Nước mặn ρ_sw = {String(inputs.nearshore_rho_sw_ohm_m ?? 0.3)} Ω·m
            </text>
            <text x={26} y={183} fontSize={7.5} fill="#0369a1" fontFamily="monospace">
              R_cường = {fmt(nearshore.R_high_tide_ohm)} Ω
            </text>

            {/* Mud / Intertidal Seabed Zone (Low Tide h=0m line) */}
            <rect x={16} y={200} width={442} height={82} fill="#d6c5b3" stroke="#78350f" strokeWidth={1} />
            <line x1={16} y1={200} x2={458} y2={200} stroke="#dc2626" strokeWidth={2} strokeDasharray="6 3" />
            <rect x={20} y={208} width={164} height={62} rx={4} fill="#fffbeb" fillOpacity={0.92} stroke="#b45309" strokeWidth={0.9} />
            <text x={26} y={222} fontSize={8} fontWeight="bold" fill="#991b1b" fontFamily="monospace">
              Triều kiệt (h_0 = 0 m)
            </text>
            <text x={26} y={235} fontSize={7.6} fill="#78350f" fontFamily="monospace">
              Kịch bản xấu nhất (cạn nước)
            </text>
            <text x={26} y={249} fontSize={7.8} fontWeight="bold" fill="#78350f" fontFamily="monospace">
              Đất bùn: ρ_mud = {nsRhoMud} Ω·m
            </text>
            <text x={26} y={263} fontSize={7.8} fill="#78350f" fontFamily="monospace">
              Ngàm cọc: L_emb = {nsLEmb} m
            </text>

            {/* Dynamic Piles (5 visual columns representing N_p piles, cleanly inside x=212..398) */}
            {Array.from({ length: Math.min(6, Math.max(3, Math.round(nsNPiles / 2))) }).map((_, idx, arr) => {
              const px = 216 + (idx * 178) / Math.max(1, arr.length - 1);
              return (
                <g key={`pile-${idx}`}>
                  <rect
                    x={px - 7.5}
                    y={112}
                    width={15}
                    height={156}
                    fill={nsPileType === "rc_concrete" ? "#cbd5e1" : "#475569"}
                    stroke={nsPileType === "rc_concrete" ? "#475569" : "#0f172a"}
                    strokeWidth={1.5}
                  />
                  {/* Rebar cage inside RC Concrete pile */}
                  {nsPileType === "rc_concrete" && (
                    <line x1={px} y1={114} x2={px} y2={266} stroke="#ea580c" strokeWidth={2.2} strokeDasharray="4 2" />
                  )}
                </g>
              );
            })}

            {/* Dimension L_emb on far right */}
            <line x1={422} y1={200} x2={422} y2={268} stroke="#78350f" strokeWidth={1.5} />
            <line x1={418} y1={200} x2={426} y2={200} stroke="#78350f" strokeWidth={1.2} />
            <line x1={418} y1={268} x2={426} y2={268} stroke="#78350f" strokeWidth={1.2} />
            <text x={426} y={238} fontSize={7.8} fontWeight="bold" fill="#78350f" fontFamily="monospace">
              {nsLEmb}m
            </text>
          </g>

          {/* Right Results Cards */}
          <g transform={`translate(500, ${nsGalvanic ? 72 : 44})`}>
            {/* Card 1: Low Tide (Worst Case) */}
            <rect x={0} y={0} width={366} height={92} rx={8} fill={nsRLow <= 4.0 ? "#f0fdf4" : "#fef2f2"} stroke={nsRLow <= 4.0 ? "#16a34a" : "#dc2626"} strokeWidth={1.4} />
            <text x={12} y={18} fontSize={9.5} fontWeight="bold" fill="#0f172a">
              1. KỊCH BẢN TRIỀU KIỆT (h_0 = 0 m — XẤU NHẤT)
            </text>
            <StatusBadge x={312} y={6} status={nsRLow <= 4.0 ? "PASS" : "FAIL"} />
            <g transform="translate(12, 36)" fontFamily="monospace" fontSize={9} fill="#0f172a">
              <text x={0} y={6}>R_sb,1 (đất bùn) = {fmt(nearshore.R_sb_1_ohm)} Ω</text>
              <text x={196} y={6}>R_conc,1 = {fmt(nearshore.R_conc_1_ohm)} Ω</text>
              <text x={0} y={26} fontSize={10.5} fontWeight="bold" fill={nsRLow <= 4.0 ? "#15803d" : "#b91c1c"}>
                R_kiệt = {fmt(nearshore.R_low_tide_ohm)} Ω (≤ 4.0 Ω)
              </text>
              <text x={0} y={44} fill="#475569">GPR Triều kiệt = {fmt(nearshore.GPR_low_tide_V)} V</text>
            </g>

            {/* Card 2: High Tide */}
            <rect x={0} y={102} width={366} height={88} rx={8} fill="#eff6ff" stroke="#2563eb" strokeWidth={1.2} />
            <text x={12} y={120} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
              2. KỊCH BẢN TRIỀU CƯỜNG (NGẬP NƯỚC h = {nsHTide} m)
            </text>
            <StatusBadge x={312} y={108} status={nsRHigh <= 4.0 ? "PASS" : "FAIL"} />
            <g transform="translate(12, 138)" fontFamily="monospace" fontSize={9} fill="#0f172a">
              <text x={0} y={6}>R_sw,1 (nước mặn) = {fmt(nearshore.R_sw_1_ohm, "N/A")} Ω</text>
              <text x={0} y={24} fontSize={10.5} fontWeight="bold" fill="#1d4ed8">
                R_cường = {fmt(nearshore.R_high_tide_ohm)} Ω
              </text>
              <text x={196} y={24} fill="#475569">GPR = {fmt(nearshore.GPR_high_tide_V)} V</text>
              <text x={0} y={40} fontSize={8.2} fill="#475569">Hiệu suất nhóm cọc: N_p = {nsNPiles} · η_p = {String(inputs.nearshore_eta_group ?? 0.65)}</text>
            </g>

            {/* Card 3: Material & Galvanic DNV-RP-B401 */}
            <rect x={0} y={200} width={366} height={94} rx={8} fill={nsGalvanic ? "#fef2f2" : "#f8fafc"} stroke={nsGalvanic ? "#dc2626" : "#64748b"} strokeWidth={1.4} />
            <text x={12} y={218} fontSize={9.5} fontWeight="bold" fill={nsGalvanic ? "#991b1b" : "#0f172a"}>
              3. VẬT LIỆU &amp; CHỐNG ĂN MÒN (DNV-RP-B401)
            </text>
            <StatusBadge x={312} y={206} status={nsGalvanic ? "FAIL" : "PASS"} />
            <g transform="translate(12, 238)" fontFamily="monospace" fontSize={9}>
              <text x={0} y={6} fontWeight="bold" fill={nsGalvanic ? "#b91c1c" : "#15803d"}>
                Vật liệu chọn: {nsMaterial === "bare_copper" ? "ĐỒNG TRẦN (CẤM!)" : nsMaterial === "ss316l" ? "INOX 316L (ĐẠT)" : "THÉP MẠ KẼM (ĐẠT)"}
              </text>
              <text x={0} y={24} fill="#0f172a">
                Dây đẳng thế tối thiểu A_min (Eq.37) = {fmt(o.A_min_mm2)} mm²
              </text>
              <text x={0} y={42} fontSize={8.2} fill="#475569">
                Đường kính cọc D = {String(inputs.nearshore_D_pile_m ?? 1.8)} m · Lồng thép = {String(inputs.nearshore_D_rebar_m ?? 1.6)} m
              </text>
            </g>
          </g>
        </svg>
      )}

      {/* VIEW 3: OFFSHORE MONOPILE / JACKET + GACP ANODES + TRANSITION PIECE */}
      {view === "offshore" && (
        <svg viewBox="0 0 880 365" className="w-full h-auto bg-white">
          <rect x={0} y={0} width={880} height={34} fill="#1e3a8a" />
          <text x={14} y={21} fontSize={11} fontWeight="bold" fill="#dbeafe">
            WB08.4 — MẶT CẮT TIẾP ĐỊA TUABIN NGOÀI KHƠI ({offType === "jacket" ? `JACKET ${offNLegs} CHÂN` : "MONOPILE ĐƠN CỌC"} — DNV-RP-B401 &amp; IEC 61400-24)
          </text>
          <StatusBadge x={822} y={9} status={offR <= 4.0 && offGacp ? "PASS" : "FAIL"} />

          {/* Left Cross-Section Diagram */}
          <g transform="translate(14, 44)">
            <rect x={0} y={0} width={474} height={310} rx={8} fill="#eff6ff" stroke="#1d4ed8" strokeWidth={1.2} />
            <text x={12} y={18} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
              KẾT CẤU MÓNG THÉP NGOÀI KHƠI + ANODE HY SINH GACP + SÀN TP
            </text>

            {/* Seawater Band */}
            <rect x={14} y={108} width={446} height={116} fill="#93c5fd" fillOpacity={0.55} />
            <path d="M 14 108 Q 38 103 62 108 T 110 108 T 158 108 T 206 108 T 254 108 T 302 108 T 350 108 T 398 108 T 460 108" fill="none" stroke="#1d4ed8" strokeWidth={2.2} />
            <text x={22} y={124} fontSize={8.5} fontWeight="bold" fill="#1e40af" fontFamily="monospace">
              Nước biển: h_0 = {offHWater} m
            </text>
            <text x={22} y={137} fontSize={8} fill="#1e3a8a" fontFamily="monospace">
              ρ_sw = {String(inputs.offshore_rho_sw_ohm_m ?? 0.25)} Ω·m
            </text>
            <text x={22} y={150} fontSize={8} fontWeight="bold" fill="#0f766e" fontFamily="monospace">
              f_bare = {Math.round(offFBare * 100)}% trần
            </text>

            {/* Seabed Band */}
            <rect x={14} y={224} width={446} height={76} fill="#cbb89d" stroke="#78350f" strokeWidth={1.2} />
            <text x={22} y={240} fontSize={8.5} fontWeight="bold" fill="#78350f" fontFamily="monospace">
              Đáy biển: ρ_sb = {String(inputs.offshore_rho_sb_ohm_m ?? 10)} Ω·m
            </text>
            <text x={22} y={253} fontSize={8} fill="#78350f" fontFamily="monospace">
              Ngàm sâu L_emb = {offLEmb} m
            </text>

            {/* WTG Tower + Yellow Transition Piece */}
            <polygon points="222,26 250,26 256,66 216,66" fill="#f1f5f9" stroke="#334155" strokeWidth={1.6} />
            {/* Yellow TP Platform */}
            <rect x={198} y={66} width={76} height={42} rx={2} fill="#facc15" stroke="#a16207" strokeWidth={2} />
            <text x={236} y={84} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#713f12" fontFamily="monospace">SÀN TP</text>
            <text x={236} y={98} textAnchor="middle" fontSize={7.5} fontWeight="bold" fill="#713f12" fontFamily="monospace">Đẳng thế</text>

            {/* J-Tube & Submarine Cable exiting TP */}
            <path d="M 274 88 L 296 88 L 296 226 Q 296 244 332 244 L 444 244" fill="none" stroke="#0f172a" strokeWidth={3} strokeDasharray="5 2" />
            <text x={378} y={238} textAnchor="middle" fontSize={8} fontWeight="bold" fill="#0f172a" fontFamily="monospace">Cáp ngầm biển + PE</text>

            {/* Monopile vs Jacket Geometry */}
            {offType === "jacket" ? (
              <g>
                {/* Braced Jacket Steel Legs */}
                <line x1={206} y1={108} x2={166} y2={288} stroke="#334155" strokeWidth={7} />
                <line x1={266} y1={108} x2={306} y2={288} stroke="#334155" strokeWidth={7} />
                <line x1={226} y1={108} x2={208} y2={284} stroke="#475569" strokeWidth={4.5} />
                <line x1={246} y1={108} x2={264} y2={284} stroke="#475569" strokeWidth={4.5} />
                {/* X-Braces */}
                <line x1={196} y1={146} x2={284} y2={188} stroke="#334155" strokeWidth={3} />
                <line x1={276} y1={146} x2={188} y2={188} stroke="#334155" strokeWidth={3} />
                <line x1={182} y1={188} x2={292} y2={224} stroke="#334155" strokeWidth={3} />
                <line x1={290} y1={188} x2={180} y2={224} stroke="#334155" strokeWidth={3} />
                {/* GACP Sacrificial Anodes on Jacket Legs */}
                <rect x={182} y={156} width={8} height={18} rx={2} fill="#22d3ee" stroke="#0e7490" strokeWidth={1.2} />
                <rect x={282} y={156} width={8} height={18} rx={2} fill="#22d3ee" stroke="#0e7490" strokeWidth={1.2} />
              </g>
            ) : (
              <g>
                {/* Monopile Steel Cylinder */}
                <rect x={208} y={108} width={56} height={180} fill="#475569" stroke="#0f172a" strokeWidth={2} />
                {/* Coating breakdown exposed steel window */}
                <rect x={212} y={142} width={48} height={Math.max(12, Math.min(72, offFBare * 72))} fill="#94a3b8" stroke="#e2e8f0" strokeWidth={1} strokeDasharray="3 2" />
                <text x={236} y={176} textAnchor="middle" fontSize={8} fontWeight="bold" fill="#ffffff" fontFamily="monospace">
                  D={offD}m
                </text>
                {/* GACP Sacrificial Anodes mounted on Monopile */}
                <rect x={198} y={148} width={9} height={24} rx={2} fill="#22d3ee" stroke="#0e7490" strokeWidth={1.3} />
                <rect x={265} y={148} width={9} height={24} rx={2} fill="#22d3ee" stroke="#0e7490" strokeWidth={1.3} />
              </g>
            )}

            {/* GACP Anode Callout */}
            <rect x={312} y={136} width={142} height={36} rx={5} fill="#ecfeff" stroke="#0891b2" strokeWidth={1.2} />
            <text x={320} y={150} fontSize={8} fontWeight="bold" fill="#0e7490" fontFamily="monospace">Anode GACP (Al-Zn-In)</text>
            <text x={320} y={164} fontSize={7.8} fill="#155e75" fontFamily="monospace">
              {offGacp ? "Phối hợp ĐẠT (DNV)" : "⚠ CHƯA PHỐI HỢP!"}
            </text>

            {/* CTV / Diver Safety Marker */}
            <rect x={316} y={70} width={138} height={30} rx={5} fill="#ffffff" stroke="#2563eb" strokeWidth={1.2} />
            <text x={324} y={83} fontSize={8} fontWeight="bold" fill="#1e3a8a" fontFamily="monospace">Tàu CTV / Thợ lặn</text>
            <text x={324} y={94} fontSize={8} fontWeight="bold" fill={offGpr <= 500 ? "#15803d" : "#b91c1c"} fontFamily="monospace">
              GPR_sea = {fmt(offshore.GPR_sea_V)} V
            </text>
          </g>

          {/* Right Results Cards */}
          <g transform="translate(500, 44)">
            {/* Card 1: Seawater // Seabed Resistance */}
            <rect x={0} y={0} width={366} height={102} rx={8} fill={offR <= 4.0 ? "#f0fdf4" : "#fef2f2"} stroke={offR <= 4.0 ? "#16a34a" : "#dc2626"} strokeWidth={1.4} />
            <text x={12} y={18} fontSize={9.5} fontWeight="bold" fill="#0f172a">
              1. ĐIỆN TRỞ NỐI ĐẤT NGOÀI KHƠI (R_sw ∥ R_sb)
            </text>
            <StatusBadge x={312} y={6} status={offR <= 4.0 ? "PASS" : "FAIL"} />
            <g transform="translate(12, 36)" fontFamily="monospace" fontSize={9} fill="#0f172a">
              <text x={0} y={6}>R_sw (nước biển) = {fmt(offshore.R_sw_ohm, "N/A")} Ω</text>
              <text x={0} y={24}>R_sb (đáy biển) = {fmt(offshore.R_sb_ohm)} Ω</text>
              <text x={200} y={24}>k_mut = {String(inputs.offshore_k_mut ?? 1.1)}</text>
              <text x={0} y={48} fontSize={11} fontWeight="bold" fill={offR <= 4.0 ? "#15803d" : "#b91c1c"}>
                R_offshore = {fmt(offshore.R_offshore_ohm)} Ω (≤ 4.0 Ω)
              </text>
            </g>

            {/* Card 2: Sea Surface GPR & Transition Piece Bonding */}
            <rect x={0} y={112} width={366} height={92} rx={8} fill="#eff6ff" stroke="#2563eb" strokeWidth={1.2} />
            <text x={12} y={130} fontSize={9.5} fontWeight="bold" fill="#1e3a8a">
              2. AN TOÀN TÀU CTV / THỢ LẶN &amp; SÀN TP
            </text>
            <StatusBadge x={312} y={118} status={offGpr <= 500 ? "PASS" : "WARN"} />
            <g transform="translate(12, 148)" fontFamily="monospace" fontSize={9} fill="#0f172a">
              <text x={0} y={6} fontWeight="bold" fill={offGpr <= 500 ? "#15803d" : "#b45309"}>
                GPR bề mặt biển = {fmt(offshore.GPR_sea_V)} V (≤ 500 V)
              </text>
              <text x={0} y={24}>Dòng sự cố tản đất I_G = {fmt(o.I_G_A)} A</text>
              <text x={0} y={42} fontWeight="bold" fill="#1d4ed8">
                Cỡ dây đẳng thế sàn TP A_min = {fmt(offshore.A_min_bonding_mm2)} mm²
              </text>
            </g>

            {/* Card 3: Coating & GACP Coordination */}
            <rect x={0} y={214} width={366} height={96} rx={8} fill={offGacp ? "#f8fafc" : "#fef2f2"} stroke={offGacp ? "#0891b2" : "#dc2626"} strokeWidth={1.4} />
            <text x={12} y={232} fontSize={9.5} fontWeight="bold" fill={offGacp ? "#0e7490" : "#991b1b"}>
              3. HỆ SỐ SƠN PHỦ &amp; PHỐI HỢP ANODE GACP
            </text>
            <StatusBadge x={312} y={220} status={offGacp ? "PASS" : "FAIL"} />
            <g transform="translate(12, 252)" fontFamily="monospace" fontSize={9} fill="#0f172a">
              <text x={0} y={6}>Loại móng: {offType === "jacket" ? `Jacket (${offNLegs} chân · η=${String(inputs.offshore_eta_leg ?? 0.75)})` : `Monopile (D=${offD} m)`}</text>
              <text x={0} y={24}>Tỷ lệ thép trần f_bare = {fmt(offshore.f_bare)} ({Math.round(offFBare * 100)}%)</text>
              <text x={0} y={42} fontWeight="bold" fill={offGacp ? "#0f766e" : "#b91c1c"}>
                GACP (DNV-RP-B401): {offGacp ? "TƯƠNG THÍCH TỐT" : "KHÔNG ĐẠT — KIỂM TRA!"}
              </text>
            </g>
          </g>
        </svg>
      )}

      {/* VIEW 4: MULTI-SITE OVERVIEW (TB1..TBn & TBA) */}
      {view === "multisite" && (
        <svg viewBox={`0 0 ${msSvgW} ${msSvgH}`} className="w-full h-auto bg-white">
          <rect x={0} y={0} width={msSvgW} height={34} fill="#78350f" />
          <text x={14} y={21} fontSize={11} fontWeight="bold" fill="#fef3c7">
            WB08.5 — TỔNG HỢP TIẾP ĐỊA WTG &amp; TBA + ĐỊA CHẤT 2 LỚP ({sites.length} VỊ TRÍ — IEEE 80)
          </text>
          <StatusBadge x={msSvgW - 58} y={9} status={result.overall_status} />

          <line x1={gap} y1={50} x2={msSvgW - gap} y2={50} stroke="#15803d" strokeWidth={2.5} strokeDasharray="6 3" />
          <text x={msSvgW / 2} y={46} textAnchor="middle" fontSize={8.5} fontWeight="bold" fill="#166534" fontFamily="monospace">
            DÂY TIẾP ĐỊA LIÊN KẾT MẠNG THU GOM (PE / VỎ CÁP)
          </text>

          {sites.map((st, idx) => {
            const c = idx % cols;
            const r = Math.floor(idx / cols);
            const x = gap + c * (cardW + gap);
            const y = 66 + r * (cardH + gap);
            const siteStatus = String(st.status || "PASS");
            const sc = statusColor(siteStatus);
            const dm = String(st.design_mode ?? "");
            const modeTag =
              dm === "substation_grid" || dm === "substation_ieee80"
                ? "TBA"
                : dm === "nearshore_high_pile"
                ? "Bãi triều"
                : dm === "offshore_monopile_jacket"
                ? "Ngoài khơi"
                : "Trên bờ";

            return (
              <g key={idx} transform={`translate(${x}, ${y})`}>
                {r === 0 && <line x1={cardW / 2} y1={-16} x2={cardW / 2} y2={0} stroke="#15803d" strokeWidth={2} />}
                <rect x={0} y={0} width={cardW} height={cardH} rx={8} fill={sc.fill} fillOpacity={0.3} stroke={sc.stroke} strokeWidth={1.8} />
                <text x={10} y={18} fontSize={10.5} fontWeight="bold" fill="#0f172a" fontFamily="monospace">
                  {String(st.site_id || `TB${idx + 1}`)} ({modeTag})
                </text>
                <StatusBadge x={cardW - 52} y={6} status={siteStatus} />

                <g transform="translate(12, 28)">
                  <rect x={0} y={0} width={72} height={52} fill="#ffffff" stroke="#b45309" strokeWidth={1.4} />
                  {[18, 36, 54].map((gx) => <line key={gx} x1={gx} y1={0} x2={gx} y2={52} stroke="#d97706" strokeWidth={0.9} />)}
                  {[17, 34].map((gy) => <line key={gy} x1={0} y1={gy} x2={72} y2={gy} stroke="#d97706" strokeWidth={0.9} />)}
                  <circle cx={0} cy={0} r={2.5} fill="#0f172a" />
                  <circle cx={72} cy={0} r={2.5} fill="#0f172a" />
                  <circle cx={0} cy={52} r={2.5} fill="#0f172a" />
                  <circle cx={72} cy={52} r={2.5} fill="#0f172a" />
                  <rect x={0} y={60} width={72} height={22} fill="#fef3c7" stroke="#d97706" strokeWidth={0.9} />
                  <text x={36} y={74} textAnchor="middle" fontSize={7.8} fontWeight="bold" fill="#92400e" fontFamily="monospace">ρ1={String(st.rho_1_ohm_m)}</text>
                  <rect x={0} y={82} width={72} height={24} fill="#fde68a" stroke="#b45309" strokeWidth={0.9} />
                  <text x={36} y={97} textAnchor="middle" fontSize={7.8} fontWeight="bold" fill="#78350f" fontFamily="monospace">ρ2={String(st.rho_2_ohm_m)}</text>
                  <line x1={62} y1={52} x2={62} y2={106} stroke="#2563eb" strokeWidth={2.5} />
                </g>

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
                  <text x={0} y={92} fontSize={8} fill="#1d4ed8">IEEE 80 / DNV-RP-B401</text>
                  <text x={0} y={106} fontSize={8} fill="#475569">Đất 2 lớp (Ω·m)</text>
                </g>
              </g>
            );
          })}
        </svg>
      )}
    </div>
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
          <SldWB08 inputs={inputs} result={result} />
        ) : wbId === "WB09" ? (
          <SldWB09 inputs={inputs} result={result} />
        ) : (
          <SldWB10 inputs={inputs} result={result} />
        )}
      </div>
    </div>
  );
}
