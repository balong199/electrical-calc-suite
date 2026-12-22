"use client";

import React, { useEffect, useRef } from "react";
import * as echarts from "echarts";

export interface ChartSeriesItem {
  name: string;
  data: Array<number | null>;
  color?: string;
  series_type?: "line" | "bar";
  unit?: string;
}

export interface ChartThresholdItem {
  name: string;
  value: number;
  unit?: string;
  color?: string;
}

export default function EChartBox({
  title,
  xLabel,
  yLabel,
  xValues,
  series,
  thresholds = [],
  height = 270,
}: {
  title: string;
  xLabel: string;
  yLabel: string;
  xValues: Array<number | string>;
  series: ChartSeriesItem[];
  thresholds?: ChartThresholdItem[];
  height?: number;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    const chart = echarts.init(containerRef.current);
    chartRef.current = chart;
    const ro = new ResizeObserver(() => chart.resize());
    ro.observe(containerRef.current);
    return () => {
      ro.disconnect();
      chart.dispose();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;

    const markLines = thresholds.map((th, idx) => ({
      name: th.name,
      yAxis: th.value,
      lineStyle: { color: th.color || "#ef4444", type: "dashed" as const, width: 1.8 },
      label: {
        show: true,
        formatter: `${th.name}: ${th.value}`,
        color: th.color || "#ef4444",
        position: idx % 2 === 0 ? ("insideEndTop" as const) : ("insideStartTop" as const),
        fontSize: 9.5,
        fontWeight: 600,
        backgroundColor: "rgba(255,255,255,0.85)",
        padding: [1, 3],
      },
    }));

    chart.setOption(
      {
        title: { text: title, left: "left", top: 0, textStyle: { fontSize: 11.5, fontWeight: 700, color: "#0f172a" } },
        tooltip: { trigger: "axis", backgroundColor: "rgba(15,23,42,0.92)", textStyle: { color: "#f8fafc", fontSize: 11 } },
        legend: { type: "scroll", bottom: 0, textStyle: { fontSize: 10, color: "#334155" } },
        grid: { top: 52, left: 52, right: 20, bottom: 62 },
        xAxis: {
          type: "category", name: xLabel, nameLocation: "middle", nameGap: 24,
          data: xValues.map(String), axisLabel: { fontSize: 10, color: "#475569" },
        },
        yAxis: {
          type: "value", name: yLabel, nameGap: 10, nameTextStyle: { fontSize: 10, color: "#475569" },
          axisLabel: {
            fontSize: 10,
            color: "#475569",
            formatter: (v: number) => (Number.isFinite(v) ? Number(v.toFixed(3)).toString() : "0"),
          },
          splitLine: { lineStyle: { color: "#e2e8f0", type: "dashed" } },
        },
        series: series.map((s, idx) => ({
          name: s.name,
          type: s.series_type || "line",
          smooth: (s.series_type || "line") === "line",
          data: s.data,
          itemStyle: s.color ? { color: s.color } : undefined,
          lineStyle: s.color ? { color: s.color, width: 2.2 } : { width: 2.2 },
          symbolSize: 4,
          markLine: idx === 0 && markLines.length > 0 ? { silent: true, symbol: "none", data: markLines } : undefined,
        })),
      },
      true
    );
  }, [title, xLabel, yLabel, xValues, series, thresholds]);

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3 shadow-sm">
      <div ref={containerRef} style={{ width: "100%", height }} />
    </div>
  );
}
