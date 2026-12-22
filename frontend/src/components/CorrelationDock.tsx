"use client";

import React from "react";
import { LineChart, Network, Sliders } from "lucide-react";
import type { ModuleCalcResponse, SweepResponse, WorkbookId } from "@/types/suite";
import { WORKBOOK_META } from "@/lib/wbConfigs";
import EChartBox from "@/components/EChartBox";
import SingleLineDiagramSvg from "@/components/SingleLineDiagramSvg";
import { Wb06FeederSLD, type SldFeeder } from "@/components/wb06/Wb06FeederSLD";

interface CorrelationDockProps {
  wbId: WorkbookId;
  inputs: Record<string, unknown>;
  result?: ModuleCalcResponse;
  sweepData: SweepResponse | null;
  sweepParam: string;
  onChangeSweepParam: (param: string) => void;
  onSliderChange: (param: string, value: number) => void;
  loading: boolean;
}

export default function CorrelationDock({
  wbId,
  inputs,
  result,
  sweepData,
  sweepParam,
  onChangeSweepParam,
  onSliderChange,
  loading,
}: CorrelationDockProps) {
  const meta = WORKBOOK_META[wbId];

  return (
    <div className="h-full flex flex-col bg-slate-50 border-l border-slate-300 overflow-y-auto">
      <div className="px-3.5 py-2.5 bg-slate-100 border-b border-slate-300 flex items-center justify-between sticky top-0 z-10">
        <span className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
          <LineChart className="w-4 h-4 text-blue-600" />
          <span>Khung Biểu đồ Tương quan (Live ECharts)</span>
        </span>
        {meta.sliders.length > 1 && (
          <select
            value={sweepParam}
            onChange={(e) => onChangeSweepParam(e.target.value)}
            className="text-[11px] rounded border border-slate-300 bg-white px-2 py-0.5 text-slate-700"
          >
            {meta.sliders.map((sl) => (
              <option key={sl.param} value={sl.param}>
                Trục X: {sl.label}
              </option>
            ))}
          </select>
        )}
      </div>

      {/* Interactive Sliders synced directly with Excel cells */}
      <div className="p-3 bg-white border-b border-slate-200 space-y-2.5">
        <div className="text-[11px] font-bold text-slate-600 uppercase flex items-center gap-1">
          <Sliders className="w-3.5 h-3.5 text-blue-600" />
          <span>Thanh trượt tương tác (Đồng bộ trực tiếp ô Excel)</span>
        </div>
        {meta.sliders.map((sl) => {
          const val = Number(inputs[sl.param] ?? sl.min);
          return (
            <div key={sl.param} className="space-y-0.5">
              <div className="flex justify-between text-[11px]">
                <span className="font-medium text-slate-700">{sl.label}</span>
                <span className="font-mono font-bold text-blue-700">
                  {val} {sl.unit}
                </span>
              </div>
              <input
                type="range"
                min={sl.min}
                max={sl.max}
                step={sl.step}
                value={Math.min(sl.max, Math.max(sl.min, val))}
                onChange={(e) => onSliderChange(sl.param, parseFloat(e.target.value))}
                className="w-full accent-blue-600 cursor-pointer h-1.5"
              />
            </div>
          );
        })}
      </div>

      {/* Live Single-Line Diagram (SLD) synced with Excel & Custom Topology */}
      {result && (
        <div className="p-3 bg-white border-b border-slate-200 space-y-1.5">
          {wbId === "WB06" && result.outputs?.sld_data ? (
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
          ) : (
            <>
              <div className="text-[11px] font-bold text-slate-700 uppercase flex items-center gap-1.5">
                <Network className="w-3.5 h-3.5 text-emerald-600" />
                <span>
                  {wbId === "WB07" || wbId === "WB08" || wbId === "WB09"
                    ? "Sơ đồ 1 sợi Live (SLD — Tự động cập nhật)"
                    : "Sơ đồ Kỹ thuật Chuẩn IEC / IEEE (Cập nhật Live)"}
                </span>
              </div>
              <SingleLineDiagramSvg wbId={wbId} inputs={inputs} result={result} compact />
            </>
          )}
        </div>
      )}

      {/* ECharts Stack */}
      <div className="p-3 space-y-3 flex-1">
        {loading && !sweepData ? (
          <div className="text-center py-12 text-xs text-slate-500">
            Đang vẽ biểu đồ tương quan...
          </div>
        ) : sweepData ? (
          <>
            <EChartBox
              title={sweepData.chart_title}
              xLabel={sweepData.x_label}
              yLabel={sweepData.y_label}
              xValues={sweepData.x_values}
              series={sweepData.series.map((s) => ({
                name: s.name,
                data: s.data,
                color: s.color || undefined,
                series_type: s.series_type,
                unit: s.unit,
              }))}
              thresholds={sweepData.thresholds}
              height={265}
            />
            {sweepData.extra_charts?.map((ch, idx) => {
              const c = ch as {
                title: string;
                x_label: string;
                y_label: string;
                x_values: Array<number | string>;
                series: Array<{ name: string; data: Array<number | null>; color?: string; series_type?: "line" | "bar" }>;
                thresholds?: Array<{ name: string; value: number; unit?: string; color?: string }>;
              };
              return (
                <EChartBox
                  key={idx}
                  title={c.title}
                  xLabel={c.x_label}
                  yLabel={c.y_label}
                  xValues={c.x_values}
                  series={c.series}
                  thresholds={c.thresholds || []}
                  height={240}
                />
              );
            })}
          </>
        ) : null}
      </div>
    </div>
  );
}
