"use client";

import React from "react";
import { AlertTriangle, CheckCircle2, XCircle } from "lucide-react";
import type { ModuleCalcResponse } from "@/types/suite";

interface ExecutiveKpiStripProps {
  result: ModuleCalcResponse;
}

function formatKpiVal(val: number | null | undefined): string {
  if (val === null || val === undefined || !Number.isFinite(val)) return "N/A";
  const abs = Math.abs(val);
  if (abs === 0) return "0";
  if (abs >= 1000) return val.toLocaleString("en-US", { maximumFractionDigits: 2 });
  if (abs >= 10) return Number(val.toFixed(2)).toString();
  if (abs >= 0.1) return Number(val.toFixed(3)).toString();
  return Number(val.toFixed(4)).toString();
}

export default function ExecutiveKpiStrip({ result }: ExecutiveKpiStripProps) {
  const checks = result.checks.slice(0, 5);
  if (checks.length === 0) return null;

  return (
    <div className="bg-slate-50 border-b border-slate-200 px-3 py-2 print:hidden">
      <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-5 gap-2">
        {checks.map((c) => {
          const isPass = c.status === "PASS";
          const isWarn = c.status === "WARN";
          const util = c.utilization_pct !== null && c.utilization_pct !== undefined ? Math.min(100, Math.max(0, c.utilization_pct)) : null;
          return (
            <div
              key={c.code}
              className={`rounded-lg border px-2.5 py-1.5 bg-white shadow-2xs flex flex-col justify-between gap-1 ${
                isPass ? "border-emerald-200" : isWarn ? "border-amber-300" : "border-rose-300 bg-rose-50/30"
              }`}
              title={`${c.name} (${c.standard}) — ${c.message}`}
            >
              <div className="flex items-center justify-between gap-1">
                <span className="text-[10px] font-bold text-slate-600 truncate">{c.name}</span>
                <span
                  className={`inline-flex items-center gap-0.5 px-1.5 py-0.2 rounded text-[9px] font-extrabold shrink-0 ${
                    isPass
                      ? "bg-emerald-100 text-emerald-800"
                      : isWarn
                      ? "bg-amber-100 text-amber-800"
                      : "bg-rose-100 text-rose-800"
                  }`}
                >
                  {isPass && <CheckCircle2 className="w-2.5 h-2.5" />}
                  {isWarn && <AlertTriangle className="w-2.5 h-2.5" />}
                  {!isPass && !isWarn && <XCircle className="w-2.5 h-2.5" />}
                  {c.status}
                </span>
              </div>
              <div className="flex items-baseline justify-between gap-1 font-mono">
                <span className={`text-xs font-extrabold ${isPass ? "text-slate-900" : isWarn ? "text-amber-900" : "text-rose-800"}`}>
                  {formatKpiVal(c.value)} {c.unit}
                </span>
                <span className="text-[10px] text-slate-400 truncate">
                  / {c.limit !== null && c.limit !== undefined ? `${formatKpiVal(c.limit)} ${c.unit}` : "-"}
                </span>
              </div>
              {util !== null && (
                <div className="h-1 w-full rounded-full bg-slate-200 overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all ${
                      isPass ? "bg-emerald-500" : isWarn ? "bg-amber-500" : "bg-rose-600"
                    }`}
                    style={{ width: `${util}%` }}
                  />
                </div>
              )}
              <div className="text-[9px] text-slate-400 truncate">{c.standard}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
