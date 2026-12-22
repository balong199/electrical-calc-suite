"use client";
import React, { useMemo, useRef, useState } from "react";

export interface SldSegment {
  code: string;
  from_node: string;
  to_node: string;
  route_type: "submarine" | "onshore_cable" | "overhead_line" | string;
  cable_name: string;
  length_km: number;
  length_m: number;
  i_load_A: number;
  i_cp_A: number;
  loading_pct: number;
  dp_kw: number;
  dq_kvar: number;
  du_kv: number;
  du_pct: number;
  ic_A: number;
  status: "PASS" | "FAIL";
}

export interface SldNodeCard {
  node: string;
  parent: string;
  depth: number;
  p_mw: number;
  q_mvar: number;
  s_mva: number;
  cosphi: number;
  u_dm_kv: number;
  u_calc_kv: number;
  u_pu: number;
  outgoing_segment: SldSegment;
}

export interface SldFeeder {
  feeder_id: string;
  name: string;
  sink_node: string;
  nodes: SldNodeCard[];
  totals: {
    sum_du_pct: number;
    sum_dp_kw: number;
    sum_dq_kvar: number;
    sum_ic_A: number;
    status: "PASS" | "FAIL";
  };
}

interface Props {
  u_n_kv: number;
  feeders: SldFeeder[];
  summary: {
    total_ic_A: number;
    max_du_pct: number;
    total_dp_kw: number;
    total_dq_kvar: number;
    total_dp_pct: number;
    segment_count: number;
  };
}

const ROUTE_STYLE: Record<string, { color: string; dash?: string; label: string }> = {
  submarine: { color: "#1d4ed8", dash: "6,3", label: "Cáp ngầm biển" },
  onshore_cable: { color: "#0284c7", label: "Cáp ngầm đất" },
  overhead_line: { color: "#d97706", label: "ĐZ trên không" },
};

export const Wb06FeederSLD: React.FC<Props> = ({ u_n_kv, feeders, summary }) => {
  const svgRef = useRef<SVGSVGElement | null>(null);
  const [expanded, setExpanded] = useState(false);

  const layout = useMemo(() => {
    const colW = 225;
    const feederH = 310;
    const padL = 40;
    const padR = 230;
    const maxCols = Math.max(1, ...feeders.map((f) => f.nodes.length));
    const width = padL + maxCols * colW + padR;
    const height = Math.max(340, feeders.length * feederH + 64);
    return { colW, feederH, padL, width, height };
  }, [feeders]);

  const handleDownloadSvg = () => {
    if (!svgRef.current) return;
    const serializer = new XMLSerializer();
    const src = serializer.serializeToString(svgRef.current);
    const blob = new Blob([src], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `SLD_WB06_${u_n_kv}kV.svg`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!feeders || feeders.length === 0) {
    return (
      <div className="border border-slate-200 rounded-lg bg-white p-6 text-center text-xs text-slate-500">
        Chưa có đoạn tuyến hợp lệ để vẽ Sơ đồ 1 sợi (SLD). Hãy thêm đoạn tuyến trong bảng biên tập WB06.
      </div>
    );
  }

  const renderSvg = () => (
    <svg
      ref={svgRef}
      viewBox={`0 0 ${layout.width} ${layout.height}`}
      className="w-full h-auto bg-white select-none"
      style={{ fontFamily: "Inter, Segoe UI, Arial, sans-serif" }}
    >
      {/* Subtle Excel-like engineering grid background */}
      <defs>
        <pattern id="excelGrid" width="24" height="24" patternUnits="userSpaceOnUse">
          <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#f1f5f9" strokeWidth="1" />
        </pattern>
      </defs>
      <rect width={layout.width} height={layout.height} fill="url(#excelGrid)" />

      {/* Top Header Bar */}
      <rect x="0" y="0" width={layout.width} height="36" fill="#0f172a" />
      <text x="16" y="23" fill="#ffffff" fontSize="12" fontWeight="700">
        WB06 — SƠ ĐỒ 1 SỢI MẠNG THU GOM {u_n_kv} kV ({feeders.length} TUYẾN / {summary.segment_count} ĐOẠN — TỰ ĐỘNG CẬP NHẬT)
      </text>
      <g transform={`translate(${layout.width - 340}, 10)`}>
        <line x1="0" y1="8" x2="22" y2="8" stroke="#38bdf8" strokeWidth="3" />
        <text x="27" y="12" fill="#e2e8f0" fontSize="10">Cáp ngầm đất</text>
        <line x1="108" y1="8" x2="130" y2="8" stroke="#60a5fa" strokeWidth="3" strokeDasharray="5,2" />
        <text x="135" y="12" fill="#e2e8f0" fontSize="10">Cáp biển</text>
        <line x1="196" y1="8" x2="218" y2="8" stroke="#fbbf24" strokeWidth="3" />
        <text x="223" y="12" fill="#e2e8f0" fontSize="10">ĐZ trên không</text>
      </g>

      {feeders.map((feeder, fIdx) => {
        const yBase = 48 + fIdx * layout.feederH;
        const yBus = yBase + 132;
        const yNodeBox = yBus + 42;
        const nCount = feeder.nodes.length;
        const xEnd = layout.padL + nCount * layout.colW + 24;

        return (
          <g key={feeder.feeder_id}>
            {/* Feeder Label */}
            <text x={16} y={yBase + 14} fill="#0f172a" fontSize="11" fontWeight="700">
              {feeder.name}
            </text>

            {/* Horizontal Main Trunk Bus & Per-Segment Callouts (Excel Style) */}
            {feeder.nodes.map((nc, nIdx) => {
              const seg = nc.outgoing_segment;
              const xNode = layout.padL + nIdx * layout.colW + 46;
              const xNext = nIdx < nCount - 1 ? layout.padL + (nIdx + 1) * layout.colW + 46 : xEnd;
              const rStyle = ROUTE_STYLE[seg.route_type] || ROUTE_STYLE.onshore_cable;

              return (
                <g key={`${feeder.feeder_id}-${nc.node}`}>
                  {/* Segment Line on Main Trunk */}
                  <line
                    x1={xNode}
                    y1={yBus}
                    x2={xNext}
                    y2={yBus}
                    stroke={rStyle.color}
                    strokeWidth="3"
                    strokeDasharray={rStyle.dash}
                  />
                  {/* Segment Junction Dot */}
                  <circle cx={xNode} cy={yBus} r="4" fill={rStyle.color} />

                  {/* Above-Trunk Segment Data Table (Matches Excel image_698479.png) */}
                  <g transform={`translate(${xNode + 8}, ${yBase + 22})`} fontSize="10.5">
                    <text x="0" y="12" fill="#334155">ΔQ (kVAr)</text>
                    <text x="84" y="12" fill="#0f172a" fontWeight="600">{seg.dq_kvar.toFixed(2)}</text>

                    <text x="0" y="27" fill="#334155">
                      {seg.code} ({nc.node}→{nc.parent}) ΔP
                    </text>
                    <text x="148" y="27" fill="#0f172a" fontWeight="600">{seg.dp_kw.toFixed(2)} kW</text>

                    <text x="0" y="42" fill="#334155">Loại dây =</text>
                    <text x="64" y="42" fill="#0369a1" fontWeight="600">
                      {seg.cable_name.length > 22 ? seg.cable_name.slice(0, 22) + "…" : seg.cable_name}
                    </text>

                    <text x="0" y="57" fill="#334155">L (km) =</text>
                    <text x="64" y="57" fill="#0f172a" fontWeight="600">
                      {seg.length_km.toFixed(3)} ({Math.round(seg.length_m)}m)
                    </text>

                    <text x="0" y="72" fill="#334155">ΔU (kV) =</text>
                    <text x="64" y="72" fill="#0f172a" fontWeight="600">{seg.du_kv.toFixed(4)}</text>

                    <text x="0" y="87" fill="#dc2626" fontWeight="700">ΔU% =</text>
                    <text x="64" y="87" fill="#dc2626" fontWeight="700">{seg.du_pct.toFixed(4)}%</text>

                    <text x="0" y="102" fill="#475569" fontSize="9.5">
                      I={seg.i_load_A.toFixed(1)}A ({seg.loading_pct.toFixed(1)}%) | Ic={seg.ic_A.toFixed(2)}A
                    </text>
                  </g>

                  {/* Vertical Tap from Trunk to Turbine/Node Box */}
                  <line x1={xNode} y1={yBus} x2={xNode} y2={yNodeBox} stroke="#16a34a" strokeWidth="2" />

                  {/* Blue Turbine / Node Box (Matches TS1..TS13 in Excel) */}
                  <rect x={xNode - 32} y={yNodeBox} width="84" height="24" rx="2" fill="#0284c7" />
                  <text
                    x={xNode + 10}
                    y={yNodeBox + 16}
                    textAnchor="middle"
                    fill="#ffffff"
                    fontSize="11.5"
                    fontWeight="700"
                  >
                    {nc.node}
                  </text>

                  {/* 5-Row Node Spec Block Below Blue Box */}
                  <g transform={`translate(${xNode - 32}, ${yNodeBox + 37})`} fontSize="10" fill="#1e293b">
                    <text x="0" y="0">Cosφ =</text>
                    <text x="82" y="0" textAnchor="end" fontWeight="600">{nc.cosphi.toFixed(2)}</text>

                    <text x="0" y="14">P (MW) =</text>
                    <text x="82" y="14" textAnchor="end" fontWeight="600">{nc.p_mw.toFixed(2)}</text>

                    <text x="0" y="28">Q (MVAr) =</text>
                    <text x="82" y="28" textAnchor="end" fontWeight="600">{nc.q_mvar.toFixed(2)}</text>

                    <text x="0" y="42">S (MVA) =</text>
                    <text x="82" y="42" textAnchor="end" fontWeight="600">{nc.s_mva.toFixed(2)}</text>

                    <text x="0" y="56">U_đm (kV) =</text>
                    <text x="82" y="56" textAnchor="end" fontWeight="600">{nc.u_dm_kv.toFixed(2)}</text>

                    <text x="0" y="70" fill="#0369a1" fontSize="9.5">U_nút =</text>
                    <text x="82" y="70" textAnchor="end" fill="#0369a1" fontSize="9.5" fontWeight="600">
                      {nc.u_pu.toFixed(4)} pu
                    </text>
                  </g>
                </g>
              );
            })}

            {/* Sink / POC Node Badge & Right-Hand Feeder Totals (Matches Excel ΣΔU%, ΣΔQ, ΣΔP) */}
            <circle cx={xEnd} cy={yBus} r="6" fill="#0f172a" />
            <text x={xEnd} y={yBus + 18} textAnchor="middle" fill="#0f172a" fontSize="10.5" fontWeight="700">
              {feeder.sink_node}
            </text>

            <g transform={`translate(${xEnd + 18}, ${yBase + 66})`}>
              <rect
                x="-6"
                y="-16"
                width="178"
                height="94"
                rx="4"
                fill="#f8fafc"
                stroke={feeder.totals.status === "PASS" ? "#cbd5e1" : "#ef4444"}
                strokeWidth="1.5"
              />
              <text x="4" y="4" fill="#dc2626" fontSize="13" fontWeight="800">
                ΣΔU% = {feeder.totals.sum_du_pct.toFixed(2)}%
              </text>
              <text x="4" y="24" fill="#0284c7" fontSize="11.5" fontWeight="700">
                ΣΔQ = {feeder.totals.sum_dq_kvar.toFixed(2)} kVAr
              </text>
              <text x="4" y="42" fill="#0284c7" fontSize="11.5" fontWeight="700">
                ΣΔP = {feeder.totals.sum_dp_kw.toFixed(2)} kW
              </text>
              <text x="4" y="60" fill="#475569" fontSize="10.5" fontWeight="600">
                ΣIc = {feeder.totals.sum_ic_A.toFixed(2)} A ({feeder.totals.status})
              </text>
            </g>
          </g>
        );
      })}
    </svg>
  );

  return (
    <div className="border border-slate-200 rounded-lg bg-white overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2 bg-slate-50 border-b border-slate-200">
        <span className="text-xs font-bold text-slate-700">
          SƠ ĐỒ 1 SỢI LIVE (SLD — CHUẨN EXCEL TUYẾN PHÂN NHÁNH)
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={handleDownloadSvg}
            className="px-2 py-1 text-xs font-medium bg-white border border-slate-300 rounded hover:bg-slate-100"
          >
            Tải SVG
          </button>
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="px-2 py-1 text-xs font-medium bg-sky-600 text-white rounded hover:bg-sky-700"
          >
            {expanded ? "Thu nhỏ" : "Phóng to toàn màn hình"}
          </button>
        </div>
      </div>

      {expanded ? (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl w-full max-w-[96vw] max-h-[92vh] flex flex-col overflow-hidden shadow-2xl">
            <div className="flex items-center justify-between px-4 py-3 bg-slate-900 text-white">
              <span className="font-bold text-sm">
                Sơ đồ 1 sợi WB06 ({u_n_kv} kV) — Toàn màn hình
              </span>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={handleDownloadSvg}
                  className="px-3 py-1 text-xs bg-slate-700 rounded hover:bg-slate-600"
                >
                  Tải SVG
                </button>
                <button
                  type="button"
                  onClick={() => setExpanded(false)}
                  className="px-3 py-1 text-xs bg-rose-600 rounded hover:bg-rose-700"
                >
                  Đóng
                </button>
              </div>
            </div>
            <div className="overflow-auto p-4 flex-1">{renderSvg()}</div>
          </div>
        </div>
      ) : (
        <div className="overflow-x-auto p-2">{renderSvg()}</div>
      )}
    </div>
  );
};
