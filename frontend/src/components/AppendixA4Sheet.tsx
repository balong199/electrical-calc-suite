"use client";

import React from "react";
import { CheckCircle2, Printer, AlertTriangle, XCircle } from "lucide-react";
import type { CustomSheetRow, ExcelSheetModel, ModuleCalcResponse, ProjectContextData, WorkbookId } from "@/types/suite";
import KatexFormula from "@/components/KatexFormula";
import SingleLineDiagramSvg from "@/components/SingleLineDiagramSvg";

interface AppendixA4SheetProps {
  wbId: WorkbookId;
  inputs: Record<string, unknown>;
  sheet: ExcelSheetModel;
  result: ModuleCalcResponse;
  context: ProjectContextData;
  onEditInput: (fieldKey: string, value: unknown) => void;
  customRows?: CustomSheetRow[];
}

function evalAppendixFormula(raw: string): string {
  const t = raw.trim();
  if (!t.startsWith("=")) return t;
  const expr = t.slice(1).trim();
  if (!/^[0-9+\-*/().\s]+$/.test(expr)) return t;
  try {
    // eslint-disable-next-line no-new-func
    const v = Function(`"use strict"; return (${expr});`)();
    if (typeof v === "number" && Number.isFinite(v)) return Number(v.toFixed(4)).toString();
  } catch {
    // fallback
  }
  return t;
}

export default function AppendixA4Sheet({
  wbId,
  inputs,
  sheet,
  result,
  context,
  onEditInput,
  customRows = [],
}: AppendixA4SheetProps) {
  return (
    <div className="p-6 bg-slate-200/70 min-h-full overflow-y-auto print:p-0 print:bg-white">
      {/* Framed A4 Page Break Preview Container */}
      <div className="max-w-[820px] mx-auto bg-white border-2 border-blue-300 shadow-lg rounded-sm p-8 space-y-5 print:border-0 print:shadow-none print:max-w-none">
        {/* A4 Official Header */}
        <div className="border-b-2 border-slate-800 pb-3 flex items-start justify-between gap-4">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              {context.project_name} · Mã dự án: {context.project_code}
            </div>
            <h2 className="text-base font-extrabold text-slate-900 mt-1 uppercase leading-snug">
              {sheet.appendix_title || `PHỤ LỤC TÍNH TOÁN ${result.wb_id}: ${result.module_name}`}
            </h2>
            <div className="text-[11px] text-slate-600 mt-1">
              Kỹ sư thực hiện: <span className="font-semibold">{context.engineer}</span> · Đơn vị chuẩn SI · Tiêu chuẩn IEC / IEEE / QCVN 26:2025/BCT
            </div>
          </div>

          <div className="flex flex-col items-end gap-2 shrink-0 print:hidden">
            <span
              className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-bold border ${
                result.overall_status === "PASS"
                  ? "bg-emerald-100 text-emerald-800 border-emerald-300"
                  : result.overall_status === "WARN"
                  ? "bg-amber-100 text-amber-800 border-amber-300"
                  : "bg-rose-100 text-rose-800 border-rose-300"
              }`}
            >
              {result.overall_status === "PASS" && <CheckCircle2 className="w-4 h-4" />}
              {result.overall_status === "WARN" && <AlertTriangle className="w-4 h-4" />}
              {result.overall_status === "FAIL" && <XCircle className="w-4 h-4" />}
              {result.overall_status === "PASS" ? "ĐẠT CHUẨN" : result.overall_status === "WARN" ? "CẢNH BÁO" : "KHÔNG ĐẠT"}
            </span>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded border border-slate-300 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              <Printer className="w-3.5 h-3.5" />
              In trang A4
            </button>
          </div>
        </div>

        {/* Section 1: Embedded KaTeX Mathematical Equations */}
        <div className="space-y-2.5">
          <h3 className="text-xs font-bold uppercase text-blue-900 border-l-4 border-blue-600 pl-2">
            1. Cơ sở Công thức Toán học & Thế số Kiểm chứng
          </h3>
          <div className="grid grid-cols-1 gap-2.5">
            {result.formula_trace.map((step, i) => (
              <div key={i} className="rounded border border-slate-200 bg-slate-50/70 p-3">
                <div className="flex justify-between text-[11px] font-semibold text-slate-700 mb-1">
                  <span>{step.step}</span>
                  <span className="text-slate-400">{step.standard}</span>
                </div>
                <div className="text-center py-1 overflow-x-auto">
                  <KatexFormula latex={step.latex} displayMode />
                </div>
                <div className="text-[11px] text-slate-600 mt-1 overflow-x-auto">
                  <KatexFormula latex={step.substituted} />
                </div>
                <div className="text-xs font-mono font-bold text-blue-800 mt-1">
                  ⇒ {step.result}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Section 2: Inline-Editable Parameters */}
        <div className="space-y-2">
          <h3 className="text-xs font-bold uppercase text-blue-900 border-l-4 border-blue-600 pl-2">
            2. Bảng Thông số Đầu vào (Sửa trực tiếp)
          </h3>
          <table className="w-full text-[11px] border-collapse border border-slate-300">
            <thead>
              <tr className="bg-slate-100 text-slate-700">
                <th className="border border-slate-300 px-2 py-1 text-left">Ký hiệu</th>
                <th className="border border-slate-300 px-2 py-1 text-left">Diễn giải</th>
                <th className="border border-slate-300 px-2 py-1 text-right">Giá trị</th>
                <th className="border border-slate-300 px-2 py-1 text-center">Đơn vị</th>
              </tr>
            </thead>
            <tbody>
              {sheet.rows.map((r) => {
                const c0 = r.cells[0];
                const c1 = r.cells[1];
                const c2 = r.cells[2];
                const c3 = r.cells[3];
                return (
                  <tr key={r.row_id}>
                    <td className="border border-slate-300 px-2 py-1 font-mono font-semibold">{String(c0?.value ?? "")}</td>
                    <td className="border border-slate-300 px-2 py-1 text-slate-700">{String(c1?.value ?? "")}</td>
                    <td className={`border border-slate-300 p-0 ${c2?.cell_type === "input" ? "bg-yellow-100" : "bg-white px-2 py-1 text-right font-mono"}`}>
                      {c2?.cell_type === "input" && c2.field_key ? (
                        c2.input_kind === "select" && c2.options ? (
                          <select
                            value={String(c2.value ?? "")}
                            onChange={(e) => onEditInput(c2.field_key!, e.target.value)}
                            className="w-full px-2 py-1 bg-transparent text-left font-sans text-[11px] font-semibold text-blue-900 focus:outline-none"
                          >
                            {c2.options.map((opt) => (
                              <option key={String(opt.value)} value={String(opt.value)}>
                                {opt.label}
                              </option>
                            ))}
                          </select>
                        ) : (
                          <input
                            type="number"
                            step="any"
                            value={c2.value !== undefined && c2.value !== null ? String(c2.value) : ""}
                            onChange={(e) => {
                              const n = parseFloat(e.target.value);
                              if (!Number.isNaN(n)) onEditInput(c2.field_key!, n);
                            }}
                            className="w-full px-2 py-1 bg-transparent text-right font-mono font-bold text-blue-900 focus:outline-none"
                          />
                        )
                      ) : (
                        String(c2?.value ?? "-")
                      )}
                    </td>
                    <td className="border border-slate-300 px-2 py-1 text-center text-slate-500">{String(c3?.value ?? c2?.unit ?? "")}</td>
                  </tr>
                );
              })}
              {customRows.map((cr) => {
                const evaluated = evalAppendixFormula(cr.value);
                return (
                  <tr key={cr.id} className="bg-emerald-50/40">
                    <td className="border border-slate-300 px-2 py-1 font-mono font-semibold text-emerald-900">{cr.symbol}</td>
                    <td className="border border-slate-300 px-2 py-1 text-slate-700">
                      {cr.label} ({cr.note}{cr.value.trim().startsWith("=") ? ` · ${cr.value}` : ""})
                    </td>
                    <td className="border border-slate-300 px-2 py-1 text-right font-mono font-bold text-blue-900">{evaluated}</td>
                    <td className="border border-slate-300 px-2 py-1 text-center text-slate-500">{cr.unit}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Special WB03 PL5 Multi-Duration Table (0.2s / 0.5s / 1.0s / 3.0s) */}
        {wbId === "WB03" && Array.isArray(result.outputs.pl5_time_table) && (
          <div className="space-y-2">
            <h3 className="text-xs font-bold uppercase text-blue-900 border-l-4 border-emerald-600 pl-2">
              2B. Bảng Kiểm tra Ngắn mạch Lõi dẫn PL5 theo Thời gian (0.2s / 0.5s / 1.0s / 3.0s — IEC 60949)
            </h3>
            <table className="w-full text-[11px] border-collapse border border-slate-300">
              <thead>
                <tr className="bg-blue-900 text-white">
                  <th className="border border-blue-700 px-2 py-1.5 text-center">Thời gian t (s)</th>
                  <th className="border border-blue-700 px-2 py-1.5 text-right">I_AD cho phép (kA)</th>
                  <th className="border border-blue-700 px-2 py-1.5 text-right">θ_actual (°C)</th>
                  <th className="border border-blue-700 px-2 py-1.5 text-right">S_min (mm²)</th>
                  <th className="border border-blue-700 px-2 py-1.5 text-right">t / S (s/mm²)</th>
                  <th className="border border-blue-700 px-2 py-1.5 text-center">Đáp ứng</th>
                </tr>
              </thead>
              <tbody>
                {(result.outputs.pl5_time_table as Array<Record<string, unknown>>).map((row, idx) => (
                  <tr key={idx} className={idx % 2 === 0 ? "bg-white" : "bg-slate-50"}>
                    <td className="border border-slate-300 px-2 py-1 text-center font-mono font-bold">{String(row.t_s)} s</td>
                    <td className="border border-slate-300 px-2 py-1 text-right font-mono font-bold text-blue-900">{String(row.I_AD_kA)} kA</td>
                    <td className="border border-slate-300 px-2 py-1 text-right font-mono">{String(row.theta_actual_C)} °C</td>
                    <td className="border border-slate-300 px-2 py-1 text-right font-mono">{String(row.S_min_mm2)} mm²</td>
                    <td className="border border-slate-300 px-2 py-1 text-right font-mono">{String(row.t_over_S)}</td>
                    <td className="border border-slate-300 px-2 py-1 text-center font-bold">
                      <span className={row.status === "PASS" ? "text-emerald-700" : "text-rose-700"}>
                        {String(row.status)}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Section 3: Full-Width Standards-Based Technical Diagram */}
        <div className="space-y-2">
          <h3 className="text-xs font-bold uppercase text-blue-900 border-l-4 border-blue-600 pl-2">
            3. Sơ đồ &amp; Hình vẽ Kỹ thuật Chuẩn Ngành Điện (Tự động cập nhật theo thông số)
          </h3>
          <SingleLineDiagramSvg wbId={wbId} inputs={inputs} result={result} compact />
        </div>

        {/* Section 3: Summary Check Results */}
        <div className="space-y-2">
          <h3 className="text-xs font-bold uppercase text-blue-900 border-l-4 border-blue-600 pl-2">
            4. Bảng Tóm tắt Kết quả Kiểm tra Tiêu chuẩn
          </h3>
          <table className="w-full text-[11px] border-collapse border border-slate-300">
            <thead>
              <tr className="bg-slate-800 text-white">
                <th className="border border-slate-600 px-2 py-1.5 text-left">Hạng mục</th>
                <th className="border border-slate-600 px-2 py-1.5 text-right">Tính toán</th>
                <th className="border border-slate-600 px-2 py-1.5 text-right">Giới hạn</th>
                <th className="border border-slate-600 px-2 py-1.5 text-center">Kết quả</th>
              </tr>
            </thead>
            <tbody>
              {result.checks.map((c) => (
                <tr key={c.code} className="border-b border-slate-200">
                  <td className="border border-slate-300 px-2 py-1.5 font-medium text-slate-800">{c.name}</td>
                  <td className="border border-slate-300 px-2 py-1.5 text-right font-mono font-bold">
                    {c.value ?? "N/A"} {c.unit}
                  </td>
                  <td className="border border-slate-300 px-2 py-1.5 text-right font-mono">
                    {c.limit ?? "-"} {c.unit}
                  </td>
                  <td className="border border-slate-300 px-2 py-1.5 text-center font-bold">
                    <span className={c.status === "PASS" ? "text-emerald-700" : c.status === "WARN" ? "text-amber-700" : "text-rose-700"}>
                      {c.status}
                    </span>
                  </td>
                </tr>
              ))}
              {customRows.map((cr) => {
                const evaluated = evalAppendixFormula(cr.value);
                return (
                  <tr key={cr.id} className="bg-emerald-50/40">
                    <td className="border border-slate-300 px-2 py-1 font-mono font-semibold text-emerald-900">{cr.symbol}</td>
                    <td className="border border-slate-300 px-2 py-1 text-slate-700">
                      {cr.label} ({cr.note}{cr.value.trim().startsWith("=") ? ` · ${cr.value}` : ""})
                    </td>
                    <td className="border border-slate-300 px-2 py-1 text-right font-mono font-bold text-blue-900">{evaluated}</td>
                    <td className="border border-slate-300 px-2 py-1 text-center text-slate-500">{cr.unit}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Section 4: Auto-updating Vietnamese Conclusion */}
        <div
          className={`rounded-lg border-2 p-4 text-xs leading-relaxed ${
            result.overall_status === "PASS"
              ? "bg-emerald-50 border-emerald-400 text-emerald-950"
              : result.overall_status === "WARN"
              ? "bg-amber-50 border-amber-400 text-amber-950"
              : "bg-rose-50 border-rose-400 text-rose-950"
          }`}
        >
          <div className="font-extrabold uppercase tracking-wide mb-1">
            5. Kết luận Tự động (Kỹ sư Thẩm tra)
          </div>
          <p className="font-medium">{sheet.conclusion_vi || result.conclusion_vi}</p>
        </div>
      </div>
    </div>
  );
}
