import type {
  ActivityLogItem,
  CatalogData,
  HomeProjectDetail,
  HomeProjectSummary,
  LibraryIndexData,
  ModuleCalcResponse,
  ProjectStateData,
  SweepRequest,
  SweepResponse,
  UserProfile,
  WorkbookId,
} from "@/types/suite";

export function getApiBaseUrl(): string {
  const rawEnv = process.env.NEXT_PUBLIC_API_URL?.trim();
  if (rawEnv) {
    let normalized = rawEnv.replace(/\/+$/, "");
    if (!/^https?:\/\//i.test(normalized)) {
      const isLocal = /^(localhost|127\.0\.0\.1|0\.0\.0\.0)(:\d+)?$/i.test(normalized);
      normalized = `${isLocal ? "http" : "https"}://${normalized}`;
    }
    // Handle Render internal host/hostport (e.g. https://electrical-calc-backend or :10000) -> public .onrender.com
    try {
      const u = new URL(normalized);
      const isLocalHost = /^(localhost|127\.0\.0\.1|0\.0\.0\.0)$/i.test(u.hostname);
      if (!isLocalHost && !u.hostname.includes(".")) {
        u.hostname = `${u.hostname}.onrender.com`;
        u.port = "";
        normalized = u.toString().replace(/\/+$/, "");
      } else if (u.protocol === "https:" && u.port === "443") {
        u.port = "";
        normalized = u.toString().replace(/\/+$/, "");
      }
    } catch {
      normalized = normalized.replace(/^(https:\/\/[^/]+):443$/i, "$1");
    }
    return normalized;
  }
  if (typeof window !== "undefined" && window.location?.hostname) {
    return `${window.location.protocol}//${window.location.hostname}:8000`;
  }
  return "http://127.0.0.1:8000";
}

export const getApiBase = getApiBaseUrl;
export const API_BASE = getApiBaseUrl();

function authHeaders(token?: string | null): Record<string, string> {
  const h: Record<string, string> = { "Content-Type": "application/json" };
  if (token) h["Authorization"] = `Bearer ${token}`;
  return h;
}

async function handleJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let body: { error?: string; detail?: string; details?: Array<{ message: string }> } = {};
    try {
      body = await res.json();
    } catch {
      // ignore
    }
    throw new Error(body.details?.[0]?.message || body.error || body.detail || `Lỗi HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

// --- Auth & Multi-User Home Center ---
export async function fetchTeamUsers(): Promise<UserProfile[]> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/auth/team`, { cache: "no-store" }));
}

export async function fetchMe(token?: string | null): Promise<{ authenticated: boolean; user: UserProfile | null }> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/auth/me`, { headers: authHeaders(token), cache: "no-store" }));
}

export async function loginApi(email: string, password: string): Promise<{ token: string; user: UserProfile }> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/auth/login`, { method: "POST", headers: authHeaders(), body: JSON.stringify({ email, password }) }));
}

export async function registerApi(payload: { email: string; password: string; full_name: string; role: string; department: string }): Promise<{ token: string; user: UserProfile }> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/auth/register`, { method: "POST", headers: authHeaders(), body: JSON.stringify(payload) }));
}

export async function demoSwitchApi(userId: string): Promise<{ token: string; user: UserProfile }> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/auth/demo-switch`, { method: "POST", headers: authHeaders(), body: JSON.stringify({ user_id: userId }) }));
}

export async function fetchProjects(token?: string | null): Promise<HomeProjectSummary[]> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/projects`, { headers: authHeaders(token), cache: "no-store" }));
}

export async function fetchProjectDetail(projectId: string): Promise<HomeProjectDetail> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/projects/${projectId}`, { cache: "no-store" }));
}

export async function createProjectApi(
  token: string | null,
  payload: { name: string; code: string; description: string; voltage_level: string; category: string; visibility: "team" | "private" }
): Promise<HomeProjectDetail> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/projects`, { method: "POST", headers: authHeaders(token), body: JSON.stringify(payload) }));
}

export async function saveProjectApi(
  token: string | null,
  projectId: string,
  state: ProjectStateData,
  visibility?: "team" | "private"
): Promise<HomeProjectDetail> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/projects/${projectId}`, { method: "PUT", headers: authHeaders(token), body: JSON.stringify({ state, visibility }) }));
}

export async function cloneProjectApi(token: string | null, projectId: string): Promise<HomeProjectDetail> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/projects/${projectId}/clone`, { method: "POST", headers: authHeaders(token) }));
}

export async function deleteProjectApi(token: string | null, projectId: string): Promise<void> {
  await handleJson(await fetch(`${getApiBase()}/api/v1/projects/${projectId}`, { method: "DELETE", headers: authHeaders(token) }));
}

export async function fetchActivity(): Promise<ActivityLogItem[]> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/activity`, { cache: "no-store" }));
}

// --- Reference Library & Catalog ---
export async function fetchLibraryIndex(): Promise<LibraryIndexData> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/library/index`, { cache: "no-store" }));
}

export async function rescanLibraryApi(): Promise<LibraryIndexData> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/library/rescan`, { method: "POST" }));
}

export async function fetchCatalog(): Promise<CatalogData> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/catalog`, { cache: "no-store" }));
}

export async function fetchFilteredCables(params: {
  environment?: string;
  application?: string;
  voltage_class?: string;
  u_n_kV?: number;
  sheath_code?: string;
  manufacturer?: string;
  screen_type?: string;
  area_mm2?: number;
  q?: string;
  search?: string;
}): Promise<{
  schema_version?: string;
  total: number;
  filtered: number;
  facets: Record<string, unknown>;
  cables: Array<Record<string, unknown>>;
}> {
  const qs = new URLSearchParams();
  if (params.environment) qs.set("environment", params.environment);
  if (params.application) qs.set("application", params.application);
  if (params.voltage_class) qs.set("voltage_class", params.voltage_class);
  if (params.u_n_kV !== undefined) qs.set("u_n_kV", String(params.u_n_kV));
  if (params.sheath_code) qs.set("sheath_code", params.sheath_code);
  if (params.manufacturer) qs.set("manufacturer", params.manufacturer);
  if (params.screen_type) qs.set("screen_type", params.screen_type);
  if (params.area_mm2 !== undefined) qs.set("area_mm2", String(params.area_mm2));
  if (params.q) qs.set("q", params.q);
  if (params.search) qs.set("search", params.search);
  return handleJson(await fetch(`${getApiBase()}/api/catalog/cables?${qs.toString()}`, { cache: "no-store" }));
}

export async function fetchDeratingFactors(): Promise<Record<string, unknown>> {
  return handleJson(await fetch(`${getApiBase()}/api/catalog/derating-factors`, { cache: "no-store" }));
}

export async function addCustomCableApi(
  cable: Record<string, unknown>
): Promise<{ cable: Record<string, unknown>; catalog: CatalogData }> {
  return handleJson(
    await fetch(`${getApiBase()}/api/v1/catalog/cables`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cable),
    })
  );
}

export async function deleteCustomCableApi(
  cableId: string
): Promise<{ deleted: boolean; catalog: CatalogData }> {
  return handleJson(
    await fetch(`${getApiBase()}/api/v1/catalog/cables/${encodeURIComponent(cableId)}`, {
      method: "DELETE",
    })
  );
}

// --- 10 Workbooks Calc, Sweep, DAG & Export ---
export async function fetchWbDefaults(wbId: WorkbookId): Promise<{ module_id: string; wb_id: string; defaults: Record<string, unknown> }> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/defaults/${wbId}`, { cache: "no-store" }));
}

export async function calcWb(wbId: WorkbookId, payload: Record<string, unknown>): Promise<ModuleCalcResponse> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/calc/${wbId}`, { method: "POST", headers: authHeaders(), body: JSON.stringify(payload) }));
}

export async function sweepWb(wbId: WorkbookId, req: SweepRequest): Promise<SweepResponse> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/sweep/${wbId}`, { method: "POST", headers: authHeaders(), body: JSON.stringify(req) }));
}

export async function fetchDagImpact(changedFields: string[]): Promise<{ recalc_wb_order: WorkbookId[] }> {
  return handleJson(await fetch(`${getApiBase()}/api/v1/dag/impact`, { method: "POST", headers: authHeaders(), body: JSON.stringify({ changed_fields: changedFields }) }));
}

export async function downloadReport(
  format: "docx" | "xlsx",
  projectName: string,
  context: Record<string, unknown>,
  modulesResults: Record<string, unknown>
): Promise<void> {
  const res = await fetch(`${getApiBase()}/api/v1/reports/${format}`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ project_name: projectName, context, modules_results: modulesResults }),
  });
  if (!res.ok) throw new Error(`Lỗi xuất file .${format} (HTTP ${res.status})`);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = format === "docx" ? "PhuLuc_KyThuatDien_V3.docx" : "BangTinh_ExcelWorkbench_V3.xlsx";
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export async function downloadZnOData(Ur_kV: number, Upl_kV: number, Ups_kV: number): Promise<void> {
  const res = await fetch(`${getApiBase()}/api/v1/reports/zno`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ Ur_kV, Upl_kV, Ups_kV }),
  });
  if (!res.ok) throw new Error(`Lỗi xuất ZnOdata (HTTP ${res.status})`);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "ZnOdata_EMTP.txt";
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
