"use client";

import React from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Plus,
  Trash2,
  XCircle,
} from "lucide-react";
import type { CatalogData, CustomSheetRow, ExcelCellModel, ExcelSheetModel, WorkbookId } from "@/types/suite";
import CableCatalogPicker from "@/components/CableCatalogPicker";

const COL_LETTERS = ["A", "B", "C", "D", "E", "F", "G", "H"];

/** Safely evaluates simple arithmetic formulas starting with "=" like "=1.15*420 + 10" */
function evalSimpleFormula(raw: string): string {
  const trimmed = raw.trim();
  if (!trimmed.startsWith("=")) return trimmed;
  const expr = trimmed.slice(1).trim();
  if (!/^[0-9+\-*/().\s]+$/.test(expr)) return trimmed;
  try {
    // eslint-disable-next-line no-new-func
    const val = Function(`"use strict"; return (${expr});`)();
    if (typeof val === "number" && Number.isFinite(val)) {
      return Number(val.toFixed(4)).toString();
    }
  } catch {
    // fallback to raw text
  }
  return trimmed;
}

interface ExcelGridSheetProps {
  wbId?: WorkbookId;
  sheet: ExcelSheetModel;
  selectedCellRef: string | null;
  onSelectCell: (cell: ExcelCellModel) => void;
  onEditInput: (fieldKey: string, value: unknown) => void;
  catalog?: CatalogData | null;
  onApplyCatalogCable?: (cable: Record<string, unknown>) => void;
  onAddCustomCable?: (cable: Record<string, unknown>, applyNow: boolean) => Promise<void>;
  onDeleteCustomCable?: (cableId: string) => Promise<void>;
  customRows?: CustomSheetRow[];
  onChangeCustomRows?: (rows: CustomSheetRow[]) => void;
}

export default function ExcelGridSheet({
  wbId,
  sheet,
  selectedCellRef,
  onSelectCell,
  onEditInput,
  catalog,
  onApplyCatalogCable,
  onAddCustomCable,
  onDeleteCustomCable,
  customRows = [],
  onChangeCustomRows,
}: ExcelGridSheetProps) {
  if (sheet.sheet_kind === "catalog") {
    return (
      <CableCatalogPicker
        wbId={wbId}
        catalog={catalog}
        onApplyCable={onApplyCatalogCable}
        onAddCustomCable={onAddCustomCable}
        onDeleteCustomCable={onDeleteCustomCable}
      />
    );
  }

  const colCount = Math.max(sheet.columns.length, 6);

  const handleAddCustomRow = () => {
    if (!onChangeCustomRows) return;
    const next: CustomSheetRow = {
      id: `crow_${Date.now()}`,
      symbol: `K_${customRows.length + 1}`,
      label: "Thông số / Hạng mục kiểm tra bổ sung",
      value: "=1.0 * 100",
      unit: "-",
      note: "Kỹ sư tự bổ sung",
      status: "PASS",
    };
    onChangeCustomRows([...customRows, next]);
  };

  const handleEditCustomRow = (id: string, key: keyof CustomSheetRow, val: string) => {
    if (!onChangeCustomRows) return;
    onChangeCustomRows(customRows.map((r) => (r.id === id ? { ...r, [key]: val } : r)));
  };

  const handleDeleteCustomRow = (id: string) => {
    if (!onChangeCustomRows) return;
    onChangeCustomRows(customRows.filter((r) => r.id !== id));
  };

  return (
    <div className="overflow-x-auto bg-white select-none">
      {sheet.subtitle && (
        <div className="px-3 py-1.5 bg-slate-100 border-b border-slate-300 text-[11px] text-slate-600 flex flex-wrap items-center justify-between gap-2">
          <span>{sheet.subtitle}</span>
          <span className="flex items-center gap-3 text-[10px]">
            <span className="inline-flex items-center gap-1">
              <span className="w-3 h-3 rounded-sm bg-yellow-100 border border-yellow-400 inline-block" /> Ô nhập trực tiếp
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-3 h-3 rounded-sm bg-white border border-slate-300 inline-block" /> Ô công thức tự tính (Click xem fx)
            </span>
            {onChangeCustomRows && (
              <button
                type="button"
                onClick={handleAddCustomRow}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-700 hover:bg-emerald-800 text-white font-bold text-[10px]"
                title="Thêm dòng thông số hoặc công thức tùy chỉnh (=a*b+c) vào bảng tính"
              >
                <Plus className="w-3 h-3" />
                Thêm thông số tùy chỉnh
              </button>
            )}
          </span>
        </div>
      )}

      <table className="w-full text-xs border-collapse font-sans">
        <thead>
          <tr className="bg-slate-200/90 text-slate-600 border-b border-slate-300">
            <th className="w-9 border-r border-slate-300 bg-slate-300/70 text-center text-[10px] font-mono py-1">
              ◢
            </th>
            {Array.from({ length: colCount }).map((_, idx) => (
              <th
                key={idx}
                className="border-r border-slate-300 text-center text-[10px] font-mono font-bold py-1 tracking-wider"
              >
                {COL_LETTERS[idx] || idx + 1}
              </th>
            ))}
          </tr>
          <tr className="bg-slate-800 text-white border-b border-slate-400">
            <th className="border-r border-slate-600 bg-slate-700 text-center text-[10px] font-mono py-1.5">
              1
            </th>
            {sheet.columns.map((col, idx) => (
              <th
                key={idx}
                className="border-r border-slate-600 px-2.5 py-1.5 text-left font-semibold text-[11px] whitespace-nowrap"
              >
                {col}
              </th>
            ))}
          </tr>
        </thead>

        <tbody>
          {sheet.rows.map((row, rIdx) => (
            <tr
              key={row.row_id}
              className={`border-b border-slate-200 ${
                row.is_group
                  ? "bg-blue-950/90 text-white font-bold"
                  : row.is_total
                  ? "bg-emerald-50/70 font-semibold"
                  : rIdx % 2 === 0
                  ? "bg-white"
                  : "bg-slate-50/40"
              }`}
            >
              <td className="border-r border-slate-300 bg-slate-100 text-slate-500 text-center font-mono text-[10px] py-1">
                {row.row_num + 1}
              </td>

              {row.cells.map((cell) => {
                const isSelected = selectedCellRef === cell.ref;

                if (cell.cell_type === "group_header") {
                  return (
                    <td
                      key={cell.ref}
                      colSpan={cell.col_span || colCount}
                      className="px-3 py-1.5 text-[11px] font-bold tracking-wide uppercase text-blue-100"
                    >
                      {String(cell.value ?? "")}
                    </td>
                  );
                }

                if (cell.cell_type === "input" && cell.field_key) {
                  return (
                    <td
                      key={cell.ref}
                      onClick={() => onSelectCell(cell)}
                      className={`border-r border-slate-300 p-0 bg-yellow-100/90 ${
                        isSelected ? "ring-2 ring-inset ring-emerald-600 z-10" : ""
                      }`}
                    >
                      {cell.input_kind === "select" && cell.options ? (
                        <select
                          aria-label={cell.field_key}
                          value={String(cell.value ?? "")}
                          onChange={(e) => onEditInput(cell.field_key!, e.target.value)}
                          className="w-full h-full px-2 py-1.5 bg-transparent text-blue-900 font-semibold text-xs focus:outline-none cursor-pointer"
                        >
                          {cell.options.map((opt) => (
                            <option key={String(opt.value)} value={String(opt.value)}>
                              {opt.label}
                            </option>
                          ))}
                        </select>
                      ) : (
                        <input
                          aria-label={cell.field_key}
                          type={cell.input_kind === "text" ? "text" : "number"}
                          step="any"
                          value={cell.value !== undefined && cell.value !== null ? String(cell.value) : ""}
                          onFocus={() => onSelectCell(cell)}
                          onChange={(e) => {
                            if (cell.input_kind === "text") {
                              onEditInput(cell.field_key!, e.target.value);
                            } else {
                              const parsed = parseFloat(e.target.value);
                              if (!Number.isNaN(parsed)) {
                                onEditInput(cell.field_key!, parsed);
                              }
                            }
                          }}
                          className="w-full px-2.5 py-1.5 bg-transparent text-blue-900 font-mono font-bold text-right text-xs focus:outline-none focus:bg-yellow-50"
                        />
                      )}
                    </td>
                  );
                }

                if (cell.cell_type === "status") {
                  const st = cell.status || "PASS";
                  return (
                    <td
                      key={cell.ref}
                      onClick={() => onSelectCell(cell)}
                      className={`border-r border-slate-200 px-2 py-1 text-center cursor-pointer ${
                        isSelected ? "ring-2 ring-inset ring-emerald-600" : ""
                      }`}
                    >
                      <span
                        className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold ${
                          st === "PASS"
                            ? "bg-emerald-100 text-emerald-800 border border-emerald-300"
                            : st === "WARN"
                            ? "bg-amber-100 text-amber-800 border border-amber-300"
                            : "bg-rose-100 text-rose-800 border border-rose-300"
                        }`}
                      >
                        {st === "PASS" && <CheckCircle2 className="w-3 h-3" />}
                        {st === "WARN" && <AlertTriangle className="w-3 h-3" />}
                        {st === "FAIL" && <XCircle className="w-3 h-3" />}
                        {st}
                      </span>
                    </td>
                  );
                }

                if (cell.cell_type === "formula") {
                  return (
                    <td
                      key={cell.ref}
                      onClick={() => onSelectCell(cell)}
                      className={`border-r border-slate-200 px-2.5 py-1.5 text-right font-mono cursor-pointer ${
                        cell.formula_latex ? "text-blue-900 font-semibold" : "text-slate-800"
                      } ${isSelected ? "ring-2 ring-inset ring-emerald-600 bg-emerald-50/40" : ""}`}
                      title={cell.formula_latex ? "Nhấn để xem công thức trên thanh fx" : undefined}
                    >
                      {String(cell.value ?? "-")}
                    </td>
                  );
                }

                return (
                  <td
                    key={cell.ref}
                    onClick={() => onSelectCell(cell)}
                    className={`border-r border-slate-200 px-2.5 py-1.5 text-slate-800 cursor-pointer ${
                      isSelected ? "ring-2 ring-inset ring-emerald-600 bg-emerald-50/40" : ""
                    }`}
                  >
                    {String(cell.value ?? "")}
                  </td>
                );
              })}
            </tr>
          ))}

          {/* User-Added Custom Engineering Rows (Persisted per Workbook) */}
          {customRows.length > 0 && (
            <>
              <tr className="bg-emerald-900 text-emerald-50 font-bold border-b border-emerald-800">
                <td className="border-r border-emerald-700 bg-emerald-950 text-center font-mono text-[10px] py-1">★</td>
                <td colSpan={colCount} className="px-3 py-1 text-[11px] uppercase tracking-wide">
                  THÔNG SỐ &amp; HẠNG MỤC KIỂM TRA BỔ SUNG (KỸ SƯ TỰ NHẬP — HỖ TRỢ CÔNG THỨC =a*b+c)
                </td>
              </tr>
              {customRows.map((cr, idx) => {
                const rowNo = sheet.rows.length + idx + 2;
                const evaluated = evalSimpleFormula(cr.value);
                return (
                  <tr key={cr.id} className="border-b border-emerald-200 bg-emerald-50/30">
                    <td className="border-r border-slate-300 bg-emerald-100/70 text-emerald-800 text-center font-mono text-[10px] py-1">
                      {rowNo}
                    </td>
                    <td className="border-r border-slate-300 p-0 bg-yellow-50">
                      <input
                        type="text"
                        value={cr.symbol}
                        onChange={(e) => handleEditCustomRow(cr.id, "symbol", e.target.value)}
                        className="w-full px-2 py-1 bg-transparent font-mono font-bold text-slate-800 text-xs focus:outline-none"
                      />
                    </td>
                    <td className="border-r border-slate-300 p-0 bg-yellow-50">
                      <input
                        type="text"
                        value={cr.label}
                        onChange={(e) => handleEditCustomRow(cr.id, "label", e.target.value)}
                        className="w-full px-2 py-1 bg-transparent text-slate-800 text-xs focus:outline-none"
                      />
                    </td>
                    <td className="border-r border-slate-300 p-0 bg-yellow-100/80">
                      <div className="flex items-center">
                        <input
                          type="text"
                          value={cr.value}
                          onFocus={() =>
                            onSelectCell({
                              ref: `C${rowNo}`,
                              value: evaluated,
                              unit: cr.unit,
                              cell_type: "formula",
                              col_span: 1,
                              substituted_latex: cr.value.startsWith("=") ? `Công thức: ${cr.value} ⇒ ${evaluated}` : cr.note,
                            })
                          }
                          onChange={(e) => handleEditCustomRow(cr.id, "value", e.target.value)}
                          className="w-full px-2 py-1 bg-transparent font-mono font-bold text-right text-blue-900 text-xs focus:outline-none"
                          title="Nhập số hoặc công thức bắt đầu bằng = (vd: =1.15*420)"
                        />
                        {cr.value.trim().startsWith("=") && (
                          <span className="pr-1.5 font-mono text-[10px] font-bold text-emerald-700 shrink-0">
                            ={evaluated}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="border-r border-slate-300 p-0 bg-yellow-50">
                      <input
                        type="text"
                        value={cr.unit}
                        onChange={(e) => handleEditCustomRow(cr.id, "unit", e.target.value)}
                        className="w-full px-2 py-1 bg-transparent text-center font-mono text-xs text-slate-700 focus:outline-none"
                      />
                    </td>
                    <td className="border-r border-slate-300 p-0 bg-yellow-50">
                      <input
                        type="text"
                        value={cr.note}
                        onChange={(e) => handleEditCustomRow(cr.id, "note", e.target.value)}
                        className="w-full px-2 py-1 bg-transparent text-xs text-slate-700 focus:outline-none"
                      />
                    </td>
                    <td className="border-r border-slate-200 px-1 py-0.5 text-center whitespace-nowrap">
                      <select
                        value={cr.status}
                        onChange={(e) => handleEditCustomRow(cr.id, "status", e.target.value)}
                        className={`rounded px-1 py-0.5 text-[10px] font-bold border ${
                          cr.status === "PASS"
                            ? "bg-emerald-100 text-emerald-800 border-emerald-300"
                            : cr.status === "WARN"
                            ? "bg-amber-100 text-amber-800 border-amber-300"
                            : "bg-rose-100 text-rose-800 border-rose-300"
                        }`}
                      >
                        <option value="PASS">PASS</option>
                        <option value="WARN">WARN</option>
                        <option value="FAIL">FAIL</option>
                      </select>
                      <button
                        type="button"
                        onClick={() => handleDeleteCustomRow(cr.id)}
                        className="ml-1 text-rose-600 hover:bg-rose-50 rounded p-0.5"
                        title="Xóa dòng bổ sung"
                      >
                        <Trash2 className="w-3 h-3 inline" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </>
          )}
        </tbody>
      </table>
    </div>
  );
}
