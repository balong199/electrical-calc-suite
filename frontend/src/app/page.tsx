"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Activity,
  BookOpen,
  Building2,
  CheckCircle2,
  Copy,
  FileSpreadsheet,
  FolderKanban,
  Globe,
  Lock,
  LogIn,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Trash2,
  UserPlus,
  Users,
  X,
  Zap,
} from "lucide-react";
import { WORKBOOK_META } from "@/lib/wbConfigs";
import { VOLTAGE_PRESETS, WORKBOOK_VOLTAGE_GROUPS } from "@/lib/voltagePresets";
import { useHomeCenter } from "@/context/HomeCenterContext";

export default function HomeCenterPage() {
  const router = useRouter();
  const {
    currentUser,
    teamUsers,
    projects,
    activeProjectId,
    activity,
    libraryIndex,
    isRescanningLibrary,
    activeVoltageLevel,
    applyVoltageLevel,
    rescanLibrary,
    openProject,
    createNewProject,
    cloneExistingProject,
    deleteExistingProject,
    login,
    register,
    switchDemoUser,
  } = useHomeCenter();

  const [search, setSearch] = useState("");
  const [filterScope, setFilterScope] = useState<"all" | "team" | "mine">("all");
  const [showNewModal, setShowNewModal] = useState(false);
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [authMode, setAuthMode] = useState<"switch" | "login" | "register">("switch");
  const [authError, setAuthError] = useState<string | null>(null);

  // New Project Form
  const [pName, setPName] = useState("");
  const [pCode, setPCode] = useState("ECS-2026-NEW");
  const [pDesc, setPDesc] = useState("");
  const [pVolt, setPVolt] = useState("220/35 kV");
  const [pCat, setPCat] = useState("Điện gió & TBA");
  const [pVis, setPVis] = useState<"team" | "private">("team");

  // Auth Form
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("Kỹ sư Hệ thống Điện");
  const [dept, setDept] = useState("Phòng Thiết kế Lưới");

  const filteredProjects = projects.filter((p) => {
    const matchText =
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.code.toLowerCase().includes(search.toLowerCase()) ||
      p.owner_name.toLowerCase().includes(search.toLowerCase());
    if (!matchText) return false;
    if (filterScope === "team") return p.visibility === "team";
    if (filterScope === "mine") return currentUser ? p.owner_id === currentUser.id : true;
    return true;
  });

  const handleOpenWorkbench = async (projectId: string, wbId = "WB01") => {
    await openProject(projectId);
    router.push(`/workbench/${wbId}`);
  };

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pName.trim()) return;
    await createNewProject({
      name: pName.trim(),
      code: pCode.trim() || "ECS-NEW",
      description: pDesc.trim() || "Không gian tính toán 10 Workbooks IEC / IEEE / QCVN.",
      voltage_level: pVolt,
      category: pCat,
      visibility: pVis,
    });
    setShowNewModal(false);
    setPName("");
    setPDesc("");
    router.push("/workbench/WB01");
  };

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    try {
      if (authMode === "login") {
        await login(email, password);
      } else {
        await register({ email, password, full_name: fullName, role, department: dept });
      }
      setShowAuthModal(false);
      setEmail("");
      setPassword("");
      setFullName("");
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Lỗi xác thực");
    }
  };

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col">
      {/* HOME CENTER TOP NAVIGATION BAR */}
      <header className="sticky top-0 z-30 bg-slate-900 text-white border-b border-slate-800 px-6 py-3 flex flex-wrap items-center justify-between gap-4 shadow-md">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-500 to-blue-600 flex items-center justify-center shadow">
            <Zap className="w-6 h-6 text-white" />
          </div>
          <div>
            <div className="font-extrabold text-base tracking-tight flex items-center gap-2">
              <span>Electrical Engineering Home Center</span>
              <span className="px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-400/30 text-[10px] font-bold">
                v3.0 Excel Workbench
              </span>
            </div>
            <div className="text-[11px] text-slate-400">
              Cổng Không gian Dự án Đa người dùng · 10 Workbooks Chuẩn IEC / IEEE / QCVN 26:2025 / DNV
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={rescanLibrary}
            disabled={isRescanningLibrary}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-amber-600 hover:bg-amber-500 text-white transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRescanningLibrary ? "animate-spin" : ""}`} />
            <span>Quét lại reference_library/</span>
          </button>

          <button
            type="button"
            onClick={() => setShowNewModal(true)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white shadow"
          >
            <Plus className="w-4 h-4" />
            <span>Tạo dự án mới</span>
          </button>

          {/* Active Engineer Account Button */}
          <button
            type="button"
            onClick={() => {
              setAuthMode("switch");
              setShowAuthModal(true);
            }}
            className="inline-flex items-center gap-2 pl-2 pr-3 py-1 rounded-full bg-slate-800 hover:bg-slate-700 border border-slate-700 transition"
          >
            <span
              className="w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold text-white"
              style={{ backgroundColor: currentUser?.avatar_color || "#2563eb" }}
            >
              {(currentUser?.full_name || "KS").slice(-2).toUpperCase()}
            </span>
            <div className="text-left leading-tight">
              <div className="text-xs font-bold text-white">{currentUser?.full_name || "Đang tải..."}</div>
              <div className="text-[10px] text-slate-400">{currentUser?.role || "Kỹ sư"} · Đổi tài khoản</div>
            </div>
          </button>
        </div>
      </header>

      <main className="flex-1 max-w-[1440px] w-full mx-auto p-6 space-y-6">
        {/* TOP KPI & LIBRARY OVERVIEW CARDS */}
        <section className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex items-center justify-between">
            <div>
              <div className="text-xs text-slate-500 font-medium">Không gian Dự án</div>
              <div className="text-2xl font-extrabold font-mono text-slate-900 mt-1">{projects.length}</div>
              <div className="text-[11px] text-emerald-700 mt-0.5">Đồng bộ SQLite nhiều người dùng</div>
            </div>
            <FolderKanban className="w-9 h-9 text-blue-600/80" />
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex items-center justify-between">
            <div>
              <div className="text-xs text-slate-500 font-medium">Kỹ sư trong Home Center</div>
              <div className="text-2xl font-extrabold font-mono text-slate-900 mt-1">{teamUsers.length}</div>
              <div className="text-[11px] text-blue-700 mt-0.5">Đăng nhập / Đổi hồ sơ 1-click</div>
            </div>
            <Users className="w-9 h-9 text-indigo-600/80" />
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm flex items-center justify-between">
            <div>
              <div className="text-xs text-slate-500 font-medium">Thư viện reference_library/</div>
              <div className="text-lg font-extrabold font-mono text-slate-900 mt-1">
                {libraryIndex ? `${libraryIndex.counts.excel_templates} Excel · ${libraryIndex.counts.catalog_pdfs} PDF` : "Đang quét..."}
              </div>
              <div className="text-[11px] text-amber-700 mt-0.5">
                {libraryIndex ? `${libraryIndex.counts.excel_total_sheets} sheets · ${libraryIndex.counts.standards} tiêu chuẩn` : ""}
              </div>
            </div>
            <BookOpen className="w-9 h-9 text-amber-600/80" />
          </div>

          <div className="bg-white rounded-xl border border-emerald-200 bg-gradient-to-br from-emerald-50 to-white p-4 shadow-sm flex items-center justify-between">
            <div>
              <div className="text-xs text-emerald-800 font-semibold">Chuẩn Kiểm chứng Số học</div>
              <div className="text-2xl font-extrabold font-mono text-emerald-700 mt-1">10 / 10 WB</div>
              <div className="text-[11px] text-emerald-700 mt-0.5">14/14 BUG đã chặn · Zero-NaN</div>
            </div>
            <ShieldCheck className="w-9 h-9 text-emerald-600" />
          </div>
        </section>

        {/* MAIN 2-COLUMN HOME CENTER GRID */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          {/* LEFT 8 COLS: TEAM WORKSPACES & QUICK-LAUNCH 10 WORKBOOKS */}
          <div className="lg:col-span-8 space-y-6">
            {/* Project Workspaces Card */}
            <section className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
              <div className="px-5 py-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3 bg-slate-50/70">
                <div>
                  <h2 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                    <Building2 className="w-4 h-4 text-blue-600" />
                    <span>Không gian Dự án Kỹ thuật Điện (Multi-User Workspaces)</span>
                  </h2>
                  <p className="text-[11px] text-slate-500">
                    Chọn bất kỳ dự án nhóm hoặc dự án cá nhân nào để mở trực tiếp 10 Workbooks giao diện Excel Sheet.
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <div className="relative">
                    <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2" />
                    <input
                      type="text"
                      placeholder="Tìm dự án, mã, kỹ sư..."
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                      className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-300 text-xs bg-white w-48 focus:outline-none focus:border-blue-500"
                    />
                  </div>
                  <div className="inline-flex rounded-lg border border-slate-300 bg-white p-0.5 text-[11px]">
                    {(
                      [
                        ["all", "Tất cả"],
                        ["team", "Nhóm"],
                        ["mine", "Của tôi"],
                      ] as const
                    ).map(([k, lbl]) => (
                      <button
                        key={k}
                        type="button"
                        onClick={() => setFilterScope(k)}
                        className={`px-2.5 py-1 rounded-md font-semibold transition ${
                          filterScope === k ? "bg-slate-900 text-white" : "text-slate-600 hover:bg-slate-100"
                        }`}
                      >
                        {lbl}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div className="p-5 grid grid-cols-1 md:grid-cols-2 gap-4">
                {filteredProjects.map((p) => {
                  const isActive = p.id === activeProjectId;
                  return (
                    <div
                      key={p.id}
                      className={`rounded-xl border p-4 flex flex-col justify-between gap-3 transition ${
                        isActive
                          ? "border-emerald-500 bg-emerald-50/30 ring-1 ring-emerald-400"
                          : "border-slate-200 bg-white hover:border-blue-400 hover:shadow-sm"
                      }`}
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2">
                          <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-mono text-[10px] font-bold">
                            {p.code}
                          </span>
                          <div className="flex items-center gap-1.5">
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-blue-50 text-blue-700 border border-blue-200">
                              {p.voltage_level}
                            </span>
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-100 text-slate-600">
                              {p.visibility === "team" ? <Globe className="w-2.5 h-2.5" /> : <Lock className="w-2.5 h-2.5" />}
                              {p.visibility === "team" ? "Nhóm" : "Riêng tư"}
                            </span>
                          </div>
                        </div>

                        <h3 className="font-bold text-sm text-slate-900 mt-2 leading-snug">{p.name}</h3>
                        <p className="text-[11px] text-slate-600 mt-1 line-clamp-2">{p.description}</p>

                        <div className="mt-2.5 flex items-center justify-between text-[11px] text-slate-500">
                          <span>Phụ trách: <strong className="text-slate-700">{p.owner_name}</strong></span>
                          <span className="font-mono">
                            <span className="text-emerald-700 font-bold">{p.pass_count}P</span> /{" "}
                            <span className="text-amber-600 font-bold">{p.warn_count}W</span> /{" "}
                            <span className="text-rose-600 font-bold">{p.fail_count}F</span>
                          </span>
                        </div>
                      </div>

                      <div className="pt-2.5 border-t border-slate-100 flex items-center justify-between gap-2">
                        <button
                          type="button"
                          onClick={() => handleOpenWorkbench(p.id, "WB01")}
                          className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-bold shadow-sm"
                        >
                          <FileSpreadsheet className="w-3.5 h-3.5" />
                          <span>Mở Excel Workbench</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => cloneExistingProject(p.id)}
                          title="Nhân bản dự án cho riêng tôi"
                          className="p-1.5 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-100"
                        >
                          <Copy className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => deleteExistingProject(p.id)}
                          title="Xóa dự án"
                          className="p-1.5 rounded-lg border border-slate-200 text-rose-600 hover:bg-rose-50"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>

            {/* Quick-Launch 10 Workbooks Matrix */}
            <section className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-extrabold text-slate-900">
                  Truy cập nhanh 10 Workbooks Excel theo Cấp điện áp (22 – 500 kV)
                </h2>
                <div className="flex flex-wrap items-center gap-1">
                  {VOLTAGE_PRESETS.map((vp) => (
                    <button
                      key={vp.key}
                      type="button"
                      onClick={() => applyVoltageLevel(vp.key)}
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold border transition ${
                        activeVoltageLevel === vp.key
                          ? "bg-slate-900 text-white border-slate-900"
                          : "bg-slate-50 text-slate-700 border-slate-300 hover:bg-slate-100"
                      }`}
                    >
                      {vp.shortLabel}
                    </button>
                  ))}
                </div>
              </div>
              <div className="space-y-4">
                {WORKBOOK_VOLTAGE_GROUPS.map((grp) => (
                  <div key={grp.groupId} className="space-y-2">
                    <div className="flex items-center gap-2">
                      <span
                        className="px-2 py-0.5 rounded text-[10px] font-bold text-white"
                        style={{ backgroundColor: grp.accentColor }}
                      >
                        {grp.voltageBadge}
                      </span>
                      <span className="text-xs font-extrabold text-slate-700">{grp.title}</span>
                    </div>
                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                      {grp.workbooks.map((wb) => {
                        const m = WORKBOOK_META[wb];
                        return (
                          <Link
                            key={wb}
                            href={`/workbench/${wb}`}
                            className="rounded-xl border border-slate-200 hover:border-emerald-500 hover:bg-emerald-50/40 p-3 transition flex flex-col justify-between gap-1.5"
                          >
                            <span className="inline-block w-fit px-1.5 py-0.5 rounded bg-emerald-100 text-emerald-800 font-mono text-[10px] font-bold">
                              {wb}
                            </span>
                            <div className="text-xs font-bold text-slate-800 leading-tight">{m.shortName}</div>
                            <div className="text-[10px] text-slate-400 truncate">{m.standards}</div>
                          </Link>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          </div>

          {/* RIGHT 4 COLS: TEAM ACTIVITY FEED & REFERENCE LIBRARY EXPLORER */}
          <div className="lg:col-span-4 space-y-6">
            {/* Live Team Activity */}
            <section className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm space-y-3">
              <h3 className="text-xs font-extrabold uppercase tracking-wide text-slate-700 flex items-center gap-1.5">
                <Activity className="w-4 h-4 text-emerald-600" />
                <span>Hoạt động Nhóm Kỹ sư (Home Center)</span>
              </h3>
              <div className="space-y-2.5 max-h-60 overflow-y-auto pr-1">
                {activity.map((act) => (
                  <div key={act.id} className="text-xs border-l-2 border-blue-500 pl-2.5 py-0.5">
                    <span className="font-bold text-slate-800">{act.user_name}</span>{" "}
                    <span className="text-slate-600">{act.action}</span>{" "}
                    <span className="font-semibold text-blue-700">{act.target_name}</span>
                  </div>
                ))}
              </div>
            </section>

            {/* Scanned reference_library/ Explorer */}
            <section className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-extrabold uppercase tracking-wide text-slate-700 flex items-center gap-1.5">
                  <BookOpen className="w-4 h-4 text-amber-600" />
                  <span>Thư viện reference_library/ Đã nạp</span>
                </h3>
                <span className="inline-flex items-center gap-1 text-[10px] font-bold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full">
                  <CheckCircle2 className="w-3 h-3" /> Đã đồng bộ
                </span>
              </div>

              {libraryIndex ? (
                <div className="space-y-3 text-[11px]">
                  <div>
                    <div className="font-bold text-slate-700 mb-1">
                      01_excel_templates ({libraryIndex.excel_templates.length} file · {libraryIndex.counts.excel_total_sheets} sheets)
                    </div>
                    <div className="max-h-36 overflow-y-auto space-y-1 pr-1">
                      {libraryIndex.excel_templates.map((ex) => (
                        <div key={ex.filename} className="flex items-center justify-between gap-2 bg-slate-50 px-2 py-1 rounded border border-slate-100">
                          <span className="truncate text-slate-700">{ex.filename}</span>
                          <span className="font-mono text-[10px] text-blue-700 shrink-0">
                            {ex.mapped_workbooks.join(",")} ({ex.sheets.length}sh)
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <div className="font-bold text-slate-700 mb-1">
                      02_catalogs ({libraryIndex.catalog_files.length} PDF Catalog NSX)
                    </div>
                    <div className="max-h-28 overflow-y-auto space-y-1 pr-1">
                      {libraryIndex.catalog_files.slice(0, 10).map((cf) => (
                        <div key={cf.filename} className="flex items-center justify-between gap-2 bg-slate-50 px-2 py-1 rounded border border-slate-100">
                          <span className="truncate text-slate-700">{cf.filename}</span>
                          <span className="text-[10px] font-semibold text-emerald-700 shrink-0">{cf.manufacturer}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <div className="font-bold text-slate-700 mb-1">
                      03_standards ({libraryIndex.standards.length} Quy chuẩn / Thông tư)
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {libraryIndex.standards.map((st) => (
                        <span key={st.filename} className="px-2 py-0.5 rounded bg-blue-50 text-blue-800 border border-blue-200 text-[10px] font-semibold">
                          {st.code}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="text-xs text-slate-500">Đang nạp chỉ mục thư viện...</div>
              )}
            </section>
          </div>
        </div>
      </main>

      {/* MODAL 1: CREATE NEW PROJECT */}
      {showNewModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 flex items-center justify-center p-4">
          <form onSubmit={handleCreateProject} className="bg-white rounded-2xl max-w-md w-full p-5 shadow-xl space-y-3">
            <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
              <h3 className="font-bold text-sm text-slate-900">Tạo Không gian Dự án Mới</h3>
              <button type="button" onClick={() => setShowNewModal(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-4 h-4" />
              </button>
            </div>
            <label className="block text-xs">
              <span className="font-semibold text-slate-700">Tên dự án *</span>
              <input required value={pName} onChange={(e) => setPName(e.target.value)} placeholder="VD: ĐG Ngoài khơi Bình Thuận 200MW" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5" />
            </label>
            <div className="grid grid-cols-2 gap-3">
              <label className="block text-xs">
                <span className="font-semibold text-slate-700">Mã dự án</span>
                <input value={pCode} onChange={(e) => setPCode(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 font-mono" />
              </label>
              <label className="block text-xs">
                <span className="font-semibold text-slate-700">Cấp điện áp</span>
                <select value={pVolt} onChange={(e) => setPVolt(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 bg-white">
                  <option>500/220 kV</option>
                  <option>220/35 kV</option>
                  <option>110/35 kV</option>
                  <option>66/35 kV Submarine</option>
                </select>
              </label>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <label className="block text-xs">
                <span className="font-semibold text-slate-700">Loại hình</span>
                <input value={pCat} onChange={(e) => setPCat(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5" />
              </label>
              <label className="block text-xs">
                <span className="font-semibold text-slate-700">Quyền chia sẻ</span>
                <select value={pVis} onChange={(e) => setPVis(e.target.value as "team" | "private")} className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 bg-white">
                  <option value="team">Chia sẻ toàn Nhóm</option>
                  <option value="private">Chỉ mình tôi (Riêng tư)</option>
                </select>
              </label>
            </div>
            <label className="block text-xs">
              <span className="font-semibold text-slate-700">Mô tả ngắn</span>
              <textarea rows={2} value={pDesc} onChange={(e) => setPDesc(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5" />
            </label>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowNewModal(false)} className="px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold text-slate-700">
                Hủy
              </button>
              <button type="submit" className="px-4 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold">
                Tạo & Mở Workbench
              </button>
            </div>
          </form>
        </div>
      )}

      {/* MODAL 2: MULTI-USER ACCOUNT SWITCHER / LOGIN / REGISTER */}
      {showAuthModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-5 shadow-xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
              <h3 className="font-bold text-sm text-slate-900">Tài khoản Đa người dùng — Home Center</h3>
              <button type="button" onClick={() => setShowAuthModal(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-3 gap-1 bg-slate-100 p-1 rounded-lg text-xs">
              <button type="button" onClick={() => setAuthMode("switch")} className={`py-1.5 rounded-md font-semibold ${authMode === "switch" ? "bg-white shadow text-slate-900" : "text-slate-600"}`}>
                Chuyển nhanh
              </button>
              <button type="button" onClick={() => setAuthMode("login")} className={`py-1.5 rounded-md font-semibold ${authMode === "login" ? "bg-white shadow text-slate-900" : "text-slate-600"}`}>
                Đăng nhập
              </button>
              <button type="button" onClick={() => setAuthMode("register")} className={`py-1.5 rounded-md font-semibold ${authMode === "register" ? "bg-white shadow text-slate-900" : "text-slate-600"}`}>
                Đăng ký mới
              </button>
            </div>

            {authError && <div className="p-2.5 rounded-lg bg-rose-50 text-rose-700 text-xs">{authError}</div>}

            {authMode === "switch" ? (
              <div className="space-y-2">
                <div className="text-[11px] text-slate-500">Chọn 1 kỹ sư trong đội ngũ để chuyển ngay không gian làm việc:</div>
                {teamUsers.map((u) => (
                  <button
                    key={u.id}
                    type="button"
                    onClick={async () => {
                      await switchDemoUser(u.id);
                      setShowAuthModal(false);
                    }}
                    className={`w-full flex items-center justify-between p-2.5 rounded-xl border text-left transition ${
                      currentUser?.id === u.id ? "border-emerald-500 bg-emerald-50" : "border-slate-200 hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-center gap-2.5">
                      <span className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold text-white" style={{ backgroundColor: u.avatar_color }}>
                        {u.full_name.slice(-2).toUpperCase()}
                      </span>
                      <div>
                        <div className="text-xs font-bold text-slate-900">{u.full_name}</div>
                        <div className="text-[10px] text-slate-500">{u.role} · {u.department}</div>
                      </div>
                    </div>
                    <span className="text-[10px] font-mono text-slate-400">{u.email}</span>
                  </button>
                ))}
              </div>
            ) : (
              <form onSubmit={handleAuthSubmit} className="space-y-2.5">
                {authMode === "register" && (
                  <>
                    <input required placeholder="Họ và tên (VD: KS. Phạm Văn An)" value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs" />
                    <div className="grid grid-cols-2 gap-2">
                      <input placeholder="Chức danh" value={role} onChange={(e) => setRole(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs" />
                      <input placeholder="Phòng ban" value={dept} onChange={(e) => setDept(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs" />
                    </div>
                  </>
                )}
                <input required type="email" placeholder="Email (VD: admin@ecs.vn)" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs" />
                <input required type="password" placeholder="Mật khẩu" value={password} onChange={(e) => setPassword(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs" />
                <button type="submit" className="w-full py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold flex items-center justify-center gap-1.5">
                  {authMode === "login" ? <LogIn className="w-3.5 h-3.5" /> : <UserPlus className="w-3.5 h-3.5" />}
                  <span>{authMode === "login" ? "Đăng nhập Home Center" : "Tạo tài khoản kỹ sư mới"}</span>
                </button>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
