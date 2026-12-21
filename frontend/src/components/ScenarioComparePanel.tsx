"use client";

import React, { useState } from "react";
import { GitCompare, Plus, RotateCcw, Trash2 } from "lucide-react";
import type { ModuleCalcResponse, WorkbookId } from "@/types/suite";

export interface SavedScenarioItem {
  id: string;
  label: string;
  inputs: Record<string, unknown>;
  result: ModuleCalcResponse;
  createdAt: string;
}

interface ScenarioComparePanelProps {
  wbId: WorkbookId;
  scenarios: SavedScenarioItem[];
  onSaveCurrent: (label: string) => void;
  onLoadScenario: (item: SavedScenarioItem) => void;
  onDeleteScenario: (id: string) => void;
  onClose: () => void;
}

export default function ScenarioComparePanel({
  wbId,
  scenarios,
  onSaveCurrent,
  onLoadScenario,
  onDeleteScenario,
  onClose,
}: ScenarioComparePanelProps) {
  const [nameInput, setNameInput] = useState("");

  const handleAdd = () => {
    const label = nameInput.trim() || `Phương án ${scenarios.length + 1} (${wbId})`;
    onSaveCurrent(label);
    setNameInput("");
  };

  // Collect union of check codes across saved scenarios
  const checkCols =
    scenarios.length > 0
      ? scenarios[0].result.checks.map((c) => ({ code: c.code, name: c.name, unit: c.unit }))
      : [];

  return (
    <div className="border-b-2 border-purple-500 bg-purple-50/50 px-4 py-3 text-xs">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 font-bold text-purple-950">
          <GitCompare className="w-4 h-4 text-purple-700" />
          <span>So sánh Phương án Thiết kế ({wbId} — Thêm/Bớt &amp; Tối ưu Hóa)</span>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <input
            type="text"
            value={nameInput}
            onChange={(e) => setNameInput(e.target.value)}
            placeholder={`Tên phương án (vd: PA${scenarios.length + 1} - Cáp 630mm²)...`}
            className="w-56 rounded border border-purple-300 bg-white px-2 py-1 text-[11px] focus:outline-none focus:border-purple-600"
            onKeyDown={(e) => {
              if (e.key === "Enter") handleAdd();
            }}
          />
          <button
            type="button"
            onClick={handleAdd}
            className="inline-flex items-center gap-1 rounded bg-purple-700 px-2.5 py-1 font-semibold text-white hover:bg-purple-800"
          >
            <Plus className="w-3.5 h-3.5" />
            Lưu Phương án hiện tại
          </button>
          <button
            type="button"
            onClick={onClose}
            className="rounded border border-slate-300 bg-white px-2 py-1 text-slate-600 hover:bg-slate-100"
          >
            Thu gọn ✕
          </button>
        </div>
      </div>

      {scenarios.length === 0 ? (
        <div className="rounded border border-dashed border-purple-300 bg-white/80 p-3 text-center text-[11px] text-slate-600">
          Chưa có phương án nào được lưu cho <strong>{wbId}</strong>. Nhấn <strong>&quot;+ Lưu Phương án hiện tại&quot;</strong>, sau đó thay đổi tiết diện cáp / cấp điện áp / cấu hình rồi lưu thêm Phương án 2, 3 để so sánh trực quan tại đây!
        </div>
      ) : (
        <div className="overflow-x-auto rounded border border-purple-200 bg-white">
          <table className="w-full border-collapse text-[11px]">
            <thead>
              <tr className="bg-purple-100/70 text-left text-purple-950">
                <th className="border px-2 py-1">Phương án</th>
                <th className="border px-2 py-1 text-center">Kết luận</th>
                {checkCols.map((col) => (
                  <th key={col.code} className="border px-2 py-1 text-right max-w-[140px]" title={col.name}>
                    <div className="font-mono text-[9.5px] text-purple-700">{col.code} ({col.unit})</div>
                    <div className="truncate font-semibold text-slate-700">{col.name}</div>
                  </th>
                ))}
                <th className="border px-2 py-1 text-center">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {scenarios.map((sc) => (
                <tr key={sc.id} className="hover:bg-purple-50/40">
                  <td className="border px-2 py-1 font-bold text-slate-900">
                    {sc.label}
                    <div className="text-[9px] font-normal text-slate-400">{sc.createdAt}</div>
                  </td>
                  <td className="border px-2 py-1 text-center">
                    <span
                      className={`inline-block rounded px-1.5 py-0.5 text-[10px] font-bold ${
                        sc.result.overall_status === "PASS"
                          ? "bg-emerald-100 text-emerald-800"
                          : sc.result.overall_status === "WARN"
                          ? "bg-amber-100 text-amber-800"
                          : "bg-rose-100 text-rose-800"
                      }`}
                    >
                      {sc.result.overall_status}
                    </span>
                  </td>
                  {checkCols.map((col) => {
                    const chk = sc.result.checks.find((x) => x.code === col.code);
                    return (
                      <td key={col.code} className="border px-2 py-1 text-right font-mono">
                        <span
                          className={
                            chk?.status === "FAIL"
                              ? "font-bold text-rose-700"
                              : chk?.status === "WARN"
                              ? "font-bold text-amber-700"
                              : "text-slate-800"
                          }
                        >
                          {chk?.value ?? "-"}
                        </span>
                        {chk?.utilization_pct !== null && chk?.utilization_pct !== undefined && (
                          <span className="ml-1 text-[9px] text-slate-400">({chk.utilization_pct}%)</span>
                        )}
                      </td>
                    );
                  })}
                  <td className="border px-2 py-1 text-center whitespace-nowrap">
                    <button
                      type="button"
                      onClick={() => onLoadScenario(sc)}
                      className="inline-flex items-center gap-0.5 rounded bg-blue-600 px-1.5 py-0.5 text-[10px] font-semibold text-white hover:bg-blue-700 mr-1"
                      title="Nạp lại bộ thông số của phương án này vào Sheet Excel"
                    >
                      <RotateCcw className="w-2.5 h-2.5" />
                      Áp dụng
                    </button>
                    <button
                      type="button"
                      onClick={() => onDeleteScenario(sc.id)}
                      className="rounded p-1 text-rose-600 hover:bg-rose-50"
                      title="Xóa phương án"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
