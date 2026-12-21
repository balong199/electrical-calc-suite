"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  ALL_WORKBOOK_IDS,
  DEFAULT_PROJECT_CONTEXT,
  type ActivityLogItem,
  type CatalogData,
  type CustomSheetRow,
  type HomeProjectSummary,
  type LibraryIndexData,
  type MasterCableSpec,
  type ModuleCalcResponse,
  type ProjectContextData,
  type ProjectStateData,
  type RouteType,
  type UserProfile,
  type WorkbookId,
} from "@/types/suite";
import { getVoltagePreset, type VoltageLevelKey } from "@/lib/voltagePresets";
import {
  addCustomCableApi,
  calcWb,
  cloneProjectApi,
  createProjectApi,
  deleteCustomCableApi,
  deleteProjectApi,
  demoSwitchApi,
  fetchActivity,
  fetchCatalog,
  fetchDagImpact,
  fetchLibraryIndex,
  fetchMe,
  fetchProjectDetail,
  fetchProjects,
  fetchTeamUsers,
  fetchWbDefaults,
  loginApi,
  registerApi,
  rescanLibraryApi,
  saveProjectApi,
} from "@/lib/api";

const TOKEN_KEY = "ecs_v3_auth_token";
const ACTIVE_PROJ_KEY = "ecs_v3_active_project_id";

const EMPTY_STATE: ProjectStateData = {
  schema_version: "3.0.0",
  context: DEFAULT_PROJECT_CONTEXT,
  module_inputs: {},
  module_results: {},
  stale_modules: {},
  overrides: {},
};

interface HomeCenterContextValue {
  // Multi-user Auth
  token: string | null;
  currentUser: UserProfile | null;
  teamUsers: UserProfile[];
  login: (email: string, password: string) => Promise<void>;
  register: (payload: { email: string; password: string; full_name: string; role: string; department: string }) => Promise<void>;
  switchDemoUser: (userId: string) => Promise<void>;
  logout: () => void;

  // Home Center Projects
  projects: HomeProjectSummary[];
  activeProjectId: string | null;
  activeProjectMeta: HomeProjectSummary | null;
  activity: ActivityLogItem[];
  refreshHomeCenter: () => Promise<void>;
  openProject: (projectId: string) => Promise<void>;
  createNewProject: (payload: { name: string; code: string; description: string; voltage_level: string; category: string; visibility: "team" | "private" }) => Promise<string>;
  cloneExistingProject: (projectId: string) => Promise<void>;
  deleteExistingProject: (projectId: string) => Promise<void>;
  saveActiveProjectToServer: (customState?: ProjectStateData, visibility?: "team" | "private") => Promise<void>;

  // Reference Library & Catalog
  catalog: CatalogData | null;
  libraryIndex: LibraryIndexData | null;
  isRescanningLibrary: boolean;
  rescanLibrary: () => Promise<void>;
  addCustomCable: (cable: Record<string, unknown>) => Promise<Record<string, unknown>>;
  deleteCustomCable: (cableId: string) => Promise<void>;
  setCustomRows: (wbId: WorkbookId, rows: CustomSheetRow[]) => void;

  // Active Workbook State & DAG
  state: ProjectStateData;
  isRecalculatingDag: boolean;
  activeVoltageLevel: VoltageLevelKey;
  applyVoltageLevel: (levelKey: VoltageLevelKey, activeWbId?: WorkbookId) => Promise<void>;
  activeRouteType: RouteType;
  applyRouteType: (routeType: RouteType, activeWbId?: WorkbookId) => Promise<void>;
  updateContext: (partial: Partial<ProjectContextData>) => Promise<void>;
  getWbInput: (wbId: WorkbookId) => Promise<Record<string, unknown>>;
  setWbInput: (wbId: WorkbookId, nextInput: Record<string, unknown>) => void;
  runWbCalc: (wbId: WorkbookId, customInput?: Record<string, unknown>) => Promise<ModuleCalcResponse>;
  applyMasterCable: (spec: MasterCableSpec) => Promise<void>;
  recalculateEntireDag: () => Promise<void>;
  exportProjectJson: () => void;
  importProjectJson: (jsonText: string) => void;
}

const HomeCenterCtx = createContext<HomeCenterContextValue | null>(null);

export function HomeCenterProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [currentUser, setCurrentUser] = useState<UserProfile | null>(null);
  const [teamUsers, setTeamUsers] = useState<UserProfile[]>([]);
  const [projects, setProjects] = useState<HomeProjectSummary[]>([]);
  const [activeProjectId, setActiveProjectId] = useState<string | null>(null);
  const [activity, setActivity] = useState<ActivityLogItem[]>([]);
  const [state, setState] = useState<ProjectStateData>(EMPTY_STATE);
  const [catalog, setCatalog] = useState<CatalogData | null>(null);
  const [libraryIndex, setLibraryIndex] = useState<LibraryIndexData | null>(null);
  const [isRescanningLibrary, setIsRescanningLibrary] = useState(false);
  const [isRecalculatingDag, setIsRecalculatingDag] = useState(false);
  const [activeVoltageLevel, setActiveVoltageLevel] = useState<VoltageLevelKey>("35kV");
  const [activeRouteType, setActiveRouteType] = useState<RouteType>("onshore_cable");

  const refreshHomeCenter = useCallback(async (overrideToken?: string | null) => {
    const tk = overrideToken !== undefined ? overrideToken : token;
    try {
      const [meRes, teamRes, projRes, actRes] = await Promise.all([
        fetchMe(tk),
        fetchTeamUsers(),
        fetchProjects(tk),
        fetchActivity(),
      ]);
      setCurrentUser(meRes.user);
      setTeamUsers(teamRes);
      setProjects(projRes);
      setActivity(actRes);
    } catch {
      // backend might be warming up
    }
  }, [token]);

  // Initial hydration
  useEffect(() => {
    const savedToken = window.localStorage.getItem(TOKEN_KEY);
    const savedProjId = window.localStorage.getItem(ACTIVE_PROJ_KEY);
    if (savedToken) setToken(savedToken);

    refreshHomeCenter(savedToken).then(async () => {
      try {
        const list = await fetchProjects(savedToken);
        const targetId = savedProjId && list.some((p) => p.id === savedProjId) ? savedProjId : list[0]?.id;
        if (targetId) {
          const detail = await fetchProjectDetail(targetId);
          setActiveProjectId(detail.id);
          setState({
            ...EMPTY_STATE,
            ...detail.state,
            context: { ...DEFAULT_PROJECT_CONTEXT, ...(detail.state?.context || {}) },
          });
        }
      } catch {
        // ignore
      }
    });

    fetchCatalog().then(setCatalog).catch(() => {});
    fetchLibraryIndex().then(setLibraryIndex).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const res = await loginApi(email, password);
    setToken(res.token);
    setCurrentUser(res.user);
    window.localStorage.setItem(TOKEN_KEY, res.token);
    await refreshHomeCenter(res.token);
  }, [refreshHomeCenter]);

  const register = useCallback(async (payload: { email: string; password: string; full_name: string; role: string; department: string }) => {
    const res = await registerApi(payload);
    setToken(res.token);
    setCurrentUser(res.user);
    window.localStorage.setItem(TOKEN_KEY, res.token);
    await refreshHomeCenter(res.token);
  }, [refreshHomeCenter]);

  const switchDemoUser = useCallback(async (userId: string) => {
    const res = await demoSwitchApi(userId);
    setToken(res.token);
    setCurrentUser(res.user);
    window.localStorage.setItem(TOKEN_KEY, res.token);
    await refreshHomeCenter(res.token);
  }, [refreshHomeCenter]);

  const logout = useCallback(() => {
    setToken(null);
    window.localStorage.removeItem(TOKEN_KEY);
    refreshHomeCenter(null);
  }, [refreshHomeCenter]);

  const openProject = useCallback(async (projectId: string) => {
    const detail = await fetchProjectDetail(projectId);
    setActiveProjectId(detail.id);
    window.localStorage.setItem(ACTIVE_PROJ_KEY, detail.id);
    setState({
      ...EMPTY_STATE,
      ...detail.state,
      context: { ...DEFAULT_PROJECT_CONTEXT, ...(detail.state?.context || {}) },
    });
  }, []);

  const createNewProject = useCallback(async (payload: { name: string; code: string; description: string; voltage_level: string; category: string; visibility: "team" | "private" }) => {
    const detail = await createProjectApi(token, payload);
    setActiveProjectId(detail.id);
    window.localStorage.setItem(ACTIVE_PROJ_KEY, detail.id);
    setState({
      ...EMPTY_STATE,
      ...detail.state,
      context: { ...DEFAULT_PROJECT_CONTEXT, ...(detail.state?.context || {}) },
    });
    await refreshHomeCenter();
    return detail.id;
  }, [token, refreshHomeCenter]);

  const cloneExistingProject = useCallback(async (projectId: string) => {
    await cloneProjectApi(token, projectId);
    await refreshHomeCenter();
  }, [token, refreshHomeCenter]);

  const deleteExistingProject = useCallback(async (projectId: string) => {
    await deleteProjectApi(token, projectId);
    if (activeProjectId === projectId) {
      setActiveProjectId(null);
      setState(EMPTY_STATE);
    }
    await refreshHomeCenter();
  }, [token, activeProjectId, refreshHomeCenter]);

  const saveActiveProjectToServer = useCallback(async (customState?: ProjectStateData, visibility?: "team" | "private") => {
    if (!activeProjectId) return;
    const toSave = customState || state;
    await saveProjectApi(token, activeProjectId, toSave, visibility);
    await refreshHomeCenter();
  }, [activeProjectId, state, token, refreshHomeCenter]);

  const rescanLibrary = useCallback(async () => {
    setIsRescanningLibrary(true);
    try {
      const idx = await rescanLibraryApi();
      setLibraryIndex(idx);
      const cat = await fetchCatalog();
      setCatalog(cat);
    } finally {
      setIsRescanningLibrary(false);
    }
  }, []);

  const updateContext = useCallback(async (partial: Partial<ProjectContextData>) => {
    const changed = Object.keys(partial);
    setState((prev) => ({ ...prev, context: { ...prev.context, ...partial } }));
    if (changed.length === 0) return;
    try {
      const impact = await fetchDagImpact(changed);
      setState((prev) => {
        const nextStale = { ...prev.stale_modules };
        for (const wb of impact.recalc_wb_order) nextStale[wb] = true;
        return { ...prev, stale_modules: nextStale };
      });
    } catch {
      // ignore
    }
  }, []);

  const getWbInput = useCallback(async (wbId: WorkbookId): Promise<Record<string, unknown>> => {
    const existing = state.module_inputs[wbId];
    if (existing && Object.keys(existing).length > 0) return existing;
    const res = await fetchWbDefaults(wbId);
    setState((prev) => ({
      ...prev,
      module_inputs: { ...prev.module_inputs, [wbId]: prev.module_inputs[wbId] || res.defaults },
    }));
    return res.defaults;
  }, [state.module_inputs]);

  const setWbInput = useCallback((wbId: WorkbookId, nextInput: Record<string, unknown>) => {
    setState((prev) => ({ ...prev, module_inputs: { ...prev.module_inputs, [wbId]: nextInput } }));
  }, []);

  const runWbCalc = useCallback(async (wbId: WorkbookId, customInput?: Record<string, unknown>) => {
    const payload = customInput || (await getWbInput(wbId));
    const result = await calcWb(wbId, payload);
    setState((prev) => ({
      ...prev,
      module_inputs: { ...prev.module_inputs, [wbId]: payload },
      module_results: { ...prev.module_results, [wbId]: result },
      stale_modules: { ...prev.stale_modules, [wbId]: false },
    }));
    return result;
  }, [getWbInput]);

  const applyMasterCable = useCallback(async (spec: MasterCableSpec) => {
    const nextInputs = { ...state.module_inputs };
    const nextResults = { ...state.module_results };
    const nextStale = { ...state.stale_modules };

    // Ensure defaults exist for WB01..WB06 before patching
    const targetWbs: WorkbookId[] = ["WB01", "WB02", "WB03", "WB04", "WB05", "WB06"];
    for (const wb of targetWbs) {
      if (!nextInputs[wb] || Object.keys(nextInputs[wb] || {}).length === 0) {
        nextInputs[wb] = { ...(await fetchWbDefaults(wb)).defaults };
      } else {
        nextInputs[wb] = { ...nextInputs[wb] };
      }
    }

    // Map ALL 28 Master Cable parameters into WB01..WB06
    nextInputs.WB01 = {
      ...nextInputs.WB01,
      mode: "cable",
      Un_kV: spec.Un_kV, f_Hz: spec.f_Hz, L_km: spec.L_km, n_circuits: spec.n_circuits,
      conductor_material: spec.conductor_material, section_mm2: spec.section_mm2,
      r_c_mm: spec.r_c_mm, r_i_mm: spec.r_i_mm, r_screen_mm: spec.r_screen_mm,
      eps_r: spec.eps_r, S_phase_mm: spec.S_phase_mm, R20_ohm_km: spec.R20_ohm_km,
      T_op_C: spec.T_op_C, rho_soil_ohm_m: spec.rho_soil_ohm_m,
      C_override_uF_km: spec.C_uF_km > 0 ? spec.C_uF_km : null,
    };
    nextInputs.WB02 = {
      ...nextInputs.WB02,
      Un_kV: spec.Un_kV, f_Hz: spec.f_Hz, conductor_material: spec.conductor_material,
      R20_ohm_km: spec.R20_ohm_km, C_uF_km: spec.C_uF_km, tan_d: spec.tan_d,
      r_c_mm: spec.r_c_mm, r_i_mm: spec.r_i_mm, d_outer_mm: spec.d_outer_mm,
      burial_depth_m: spec.burial_depth_m, T_amb_C: spec.T_amb_C, T_max_C: spec.T_op_C,
      rho_T_K_m_W: spec.rho_T_K_m_W, rho_ins_K_m_W: spec.rho_ins_K_m_W,
      n_groups: spec.n_groups, lambda_1: spec.lambda_1, lambda_2: spec.lambda_2,
      I_load_A: spec.I_load_A, j_tube_air_gap_mm: spec.j_tube_air_gap_mm,
    };
    nextInputs.WB03 = {
      ...nextInputs.WB03,
      conductor_material: spec.conductor_material, S_cond_mm2: spec.section_mm2,
      theta_i_cond_C: spec.T_op_C, Isc_3p_kA: spec.Isc_3p_kA, t_fault_s: spec.t_fault_s,
      sheath_type: spec.sheath_type, sheath_material: spec.sheath_material,
      S_sheath_mm2: spec.S_sheath_mm2, delta_sheath_mm: spec.delta_sheath_mm,
      S_1wire_mm2: spec.S_1wire_mm2, Isc_earth_kA: spec.Isc_1p_kA,
      armour_material: spec.armour_material, S_armour_mm2: spec.S_armour_mm2,
      share_mode: spec.S_armour_mm2 > 0 ? "resistive_G" : "none",
      i_peak_kA: spec.i_peak_kA, S_phase_m: Math.max(0.01, spec.S_phase_mm / 1000.0),
      formation: spec.formation, cleat_spacing_m: spec.cleat_spacing_m, cleat_rating_kN: spec.cleat_rating_kN,
    };
    nextInputs.WB04 = {
      ...nextInputs.WB04,
      Un_kV: spec.Un_kV, f_Hz: spec.f_Hz, bonding_scheme: spec.bonding_scheme,
      formation: spec.formation, L_sec_km: spec.L_sec_km,
      S_phase_mm: Math.max(spec.S_phase_mm, spec.r_screen_mm * 2.1),
      r_sheath_mean_mm: spec.r_screen_mm, I_load_A: spec.I_load_A,
      Isc_1p_kA: spec.Isc_1p_kA, rho_soil_ohm_m: spec.rho_soil_ohm_m,
      jacket_BIL_kV: spec.jacket_BIL_kV,
    };
    nextInputs.WB05 = {
      ...nextInputs.WB05,
      Un_kV: spec.Un_kV, Um_kV: Math.max(spec.Un_kV * 1.1, Number(nextInputs.WB05?.Um_kV || spec.Un_kV * 1.1)),
      f_Hz: spec.f_Hz, Isc_3p_kA: spec.Isc_3p_kA, L_line_km: spec.L_km,
    };
    nextInputs.WB06 = {
      ...nextInputs.WB06,
      f_Hz: spec.f_Hz, T_op_cable_C: spec.T_op_C,
    };

    // Recalculate WB01..WB06 sequentially so Zc / theta_i flow cleanly
    const r1 = await calcWb("WB01", nextInputs.WB01!);
    nextResults.WB01 = r1;
    nextStale.WB01 = false;
    if (r1.outputs.Zc_ohm) {
      nextInputs.WB05 = { ...nextInputs.WB05, Zc_eff_ohm: r1.outputs.Zc_ohm };
    }

    const r2 = await calcWb("WB02", nextInputs.WB02!);
    nextResults.WB02 = r2;
    nextStale.WB02 = false;
    if (r2.downstream_exports?.theta_i_C) {
      nextInputs.WB03 = { ...nextInputs.WB03, theta_i_cond_C: r2.downstream_exports.theta_i_C };
    }

    const [r3, r4, r5, r6] = await Promise.all([
      calcWb("WB03", nextInputs.WB03!),
      calcWb("WB04", nextInputs.WB04!),
      calcWb("WB05", nextInputs.WB05!),
      calcWb("WB06", nextInputs.WB06!),
    ]);
    nextResults.WB03 = r3; nextStale.WB03 = false;
    nextResults.WB04 = r4; nextStale.WB04 = false;
    nextResults.WB05 = r5; nextStale.WB05 = false;
    nextResults.WB06 = r6; nextStale.WB06 = false;

    const updatedState: ProjectStateData = {
      ...state,
      master_cable: spec,
      module_inputs: nextInputs,
      module_results: nextResults,
      stale_modules: nextStale,
    };
    setState(updatedState);
    if (activeProjectId) {
      await saveProjectApi(token, activeProjectId, updatedState).catch(() => {});
    }
  }, [state, activeProjectId, token]);

  const applyVoltageLevel = useCallback(async (levelKey: VoltageLevelKey, activeWbId?: WorkbookId) => {
    const preset = getVoltagePreset(levelKey);
    setActiveVoltageLevel(preset.key);
    const nextInputs = { ...state.module_inputs };
    const nextResults = { ...state.module_results };
    const nextStale = { ...state.stale_modules };

    // Apply preset overrides to loaded modules (and active module)
    const targets: WorkbookId[] = activeWbId
      ? Array.from(new Set([activeWbId, ...(Object.keys(nextInputs) as WorkbookId[])]))
      : (Object.keys(preset.wbOverrides) as WorkbookId[]);

    for (const wb of targets) {
      const ov = preset.wbOverrides[wb];
      if (!ov) continue;
      let cur = nextInputs[wb];
      if (!cur || Object.keys(cur).length === 0) {
        if (wb !== activeWbId) continue;
        cur = { ...(await fetchWbDefaults(wb)).defaults };
      }
      const merged = { ...cur, ...ov };
      // For WB06 when switching to 66kV Biển, tag first branch as submarine if none exists
      if (wb === "WB06" && preset.isSubmarine && Array.isArray(merged.branches)) {
        const brs = (merged.branches as Record<string, unknown>[]).map((b, idx) =>
          idx === 0 ? { ...b, line_type: "submarine" } : b
        );
        merged.branches = brs;
      }
      nextInputs[wb] = merged;
      if (wb === activeWbId) {
        const res = await calcWb(wb, merged);
        nextResults[wb] = res;
        nextStale[wb] = false;
      } else {
        nextStale[wb] = true;
      }
    }

    const updatedState: ProjectStateData = {
      ...state,
      context: { ...state.context, Un_kV: preset.Un_kV },
      module_inputs: nextInputs,
      module_results: nextResults,
      stale_modules: nextStale,
    };
    setState(updatedState);
    if (activeProjectId) {
      await saveProjectApi(token, activeProjectId, updatedState).catch(() => {});
    }
  }, [state, activeProjectId, token]);

  const applyRouteType = useCallback(async (routeType: RouteType, activeWbId?: WorkbookId) => {
    setActiveRouteType(routeType);
    const nextInputs = { ...state.module_inputs };
    const nextResults = { ...state.module_results };
    const nextStale = { ...state.stale_modules };

    const routeOverrides: Partial<Record<WorkbookId, Record<string, unknown>>> =
      routeType === "submarine_cable"
        ? {
            WB01: { route_type: "submarine_cable", mode: "cable", Un_kV: 35, section_mm2: 300, r_c_mm: 10.2, r_i_mm: 20.7, r_screen_mm: 22.8, S_phase_mm: 95, R20_ohm_km: 0.0601 },
            WB02: { route_type: "submarine_cable", Un_kV: 35, section_mm2: 300, r_c_mm: 10.2, r_i_mm: 20.7, d_outer_mm: 108, R20_ohm_km: 0.0601, C_uF_km: 0.245, rho_T_K_m_W: 0.75, j_tube_air_gap_mm: 40, I_load_A: 450 },
            WB03: { route_type: "submarine_cable", wb_link_source: "WB02 (Cáp ngầm biển DNV-RP-F401)", conductor_material: "Cu", S_cond_mm2: 300, theta_i_cond_C: 90, theta_f_cond_C: 250, sheath_type: "tube_6_1", sheath_material: "Pb", S_sheath_mm2: 384, delta_sheath_mm: 2.1, share_mode: "resistive_G", armour_material: "Steel", S_armour_mm2: 1050 },
            WB06: { route_type: "submarine_cable" },
            WB07: { route_type: "submarine_cable" },
          }
        : routeType === "overhead_line"
        ? {
            WB01: { route_type: "overhead_line", mode: "ohl", Un_kV: 110, conductor_material: "Al", section_mm2: 240, r_c_mm: 10.8, S_phase_mm: 4000, R20_ohm_km: 0.120 },
            WB02: { route_type: "overhead_line", j_tube_air_gap_mm: 0 },
            WB03: { route_type: "overhead_line", wb_link_source: "WB09 (ĐZ trên không ACSR / OPGW)", conductor_material: "Al", S_cond_mm2: 240, theta_i_cond_C: 70, theta_f_cond_C: 200, sheath_type: "wire_5_3", sheath_material: "Steel", S_sheath_mm2: 65, share_mode: "none", S_armour_mm2: 0 },
            WB06: { route_type: "overhead_line" },
            WB07: { route_type: "overhead_line" },
          }
        : {
            WB01: { route_type: "onshore_cable", mode: "cable", Un_kV: 35, conductor_material: "Cu", section_mm2: 300, r_c_mm: 10.2, r_i_mm: 20.7, r_screen_mm: 22.0, S_phase_mm: 100, R20_ohm_km: 0.0601 },
            WB02: { route_type: "onshore_cable", Un_kV: 35, section_mm2: 300, r_c_mm: 10.2, r_i_mm: 20.7, d_outer_mm: 65, R20_ohm_km: 0.0601, C_uF_km: 0.25, rho_T_K_m_W: 1.0, j_tube_air_gap_mm: 0, I_load_A: 480 },
            WB03: { route_type: "onshore_cable", wb_link_source: "WB02 (Cáp ngầm bờ XLPE)", conductor_material: "Cu", S_cond_mm2: 300, theta_i_cond_C: 90, theta_f_cond_C: 250, sheath_type: "wire_5_3", sheath_material: "Cu", S_sheath_mm2: 50, S_1wire_mm2: 1.0, share_mode: "none", S_armour_mm2: 0 },
            WB06: { route_type: "onshore_cable" },
            WB07: { route_type: "onshore_cable" },
          };

    const targets: WorkbookId[] = activeWbId
      ? Array.from(new Set([activeWbId, ...(Object.keys(nextInputs) as WorkbookId[])]))
      : (Object.keys(routeOverrides) as WorkbookId[]);

    for (const wb of targets) {
      const ov = routeOverrides[wb];
      if (!ov) continue;
      let cur = nextInputs[wb];
      if (!cur || Object.keys(cur).length === 0) {
        if (wb !== activeWbId) continue;
        cur = { ...(await fetchWbDefaults(wb)).defaults };
      }
      const merged = { ...cur, ...ov };
      if (wb === "WB06" && Array.isArray(merged.branches)) {
        const lt = routeType === "submarine_cable" ? "submarine" : routeType === "overhead_line" ? "ohl" : "cable";
        merged.branches = (merged.branches as Record<string, unknown>[]).map((b, idx) =>
          idx === 0 ? { ...b, line_type: lt } : b
        );
      }
      if (wb === "WB07" && Array.isArray(merged.segments)) {
        const st = routeType === "submarine_cable" ? "submarine" : routeType === "overhead_line" ? "ohl" : "cable";
        merged.segments = (merged.segments as Record<string, unknown>[]).map((s, idx) =>
          idx === 0 ? { ...s, segment_type: st } : s
        );
      }
      nextInputs[wb] = merged;
      if (wb === activeWbId) {
        const res = await calcWb(wb, merged);
        nextResults[wb] = res;
        nextStale[wb] = false;
      } else {
        nextStale[wb] = true;
      }
    }

    const updatedState: ProjectStateData = {
      ...state,
      context: { ...state.context, route_type: routeType },
      module_inputs: nextInputs,
      module_results: nextResults,
      stale_modules: nextStale,
    };
    setState(updatedState);
    if (activeProjectId) {
      await saveProjectApi(token, activeProjectId, updatedState).catch(() => {});
    }
  }, [state, activeProjectId, token]);

  const recalculateEntireDag = useCallback(async () => {
    setIsRecalculatingDag(true);
    try {
      const nextInputs = { ...state.module_inputs };
      const nextResults = { ...state.module_results };
      const nextStale: Partial<Record<WorkbookId, boolean>> = {};
      const bag: Record<string, unknown> = {};

      for (const wbId of ALL_WORKBOOK_IDS) {
        let inp = nextInputs[wbId];
        if (!inp || Object.keys(inp).length === 0) {
          inp = { ...(await fetchWbDefaults(wbId)).defaults };
        } else {
          inp = { ...inp };
        }
        if (wbId === "WB03") {
          if (bag.theta_i_C !== undefined) inp.theta_i_cond_C = bag.theta_i_C;
          if (bag.S_cond_mm2 !== undefined) inp.S_cond_mm2 = bag.S_cond_mm2;
          if (bag.conductor_material !== undefined) inp.conductor_material = bag.conductor_material;
          if (bag.route_type !== undefined) inp.route_type = bag.route_type;
        }
        if (wbId === "WB05" && bag.Zc_ohm !== undefined) {
          inp.Zc_eff_ohm = bag.Zc_ohm;
        }
        if (wbId === "WB10") {
          if (bag.k_loss_pct !== undefined) inp.k_loss_pct = bag.k_loss_pct;
          if (bag.svg_capex_MUSD !== undefined) inp.svg_capex_MUSD = bag.svg_capex_MUSD;
        }
        const res = await calcWb(wbId, inp);
        nextInputs[wbId] = inp;
        nextResults[wbId] = res;
        nextStale[wbId] = false;
        if (res.downstream_exports) Object.assign(bag, res.downstream_exports);
      }

      const finalState: ProjectStateData = {
        ...state,
        module_inputs: nextInputs,
        module_results: nextResults,
        stale_modules: nextStale,
      };
      setState(finalState);
      if (activeProjectId) {
        await saveProjectApi(token, activeProjectId, finalState).catch(() => {});
        await refreshHomeCenter();
      }
    } finally {
      setIsRecalculatingDag(false);
    }
  }, [state, activeProjectId, token, refreshHomeCenter]);

  const addCustomCable = useCallback(async (cable: Record<string, unknown>) => {
    const res = await addCustomCableApi(cable);
    setCatalog(res.catalog);
    return res.cable;
  }, []);

  const deleteCustomCable = useCallback(async (cableId: string) => {
    const res = await deleteCustomCableApi(cableId);
    setCatalog(res.catalog);
  }, []);

  const setCustomRows = useCallback((wbId: WorkbookId, rows: CustomSheetRow[]) => {
    setState((prev) => ({
      ...prev,
      custom_rows: { ...(prev.custom_rows || {}), [wbId]: rows },
    }));
  }, []);

  const exportProjectJson = useCallback(() => {
    const blob = new Blob([JSON.stringify(state, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${state.context.project_code || "project"}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }, [state]);

  const importProjectJson = useCallback((jsonText: string) => {
    const parsed = JSON.parse(jsonText) as ProjectStateData;
    if (!parsed || !parsed.context) throw new Error("Tệp project.json không hợp lệ.");
    setState({ ...EMPTY_STATE, ...parsed, context: { ...DEFAULT_PROJECT_CONTEXT, ...parsed.context } });
  }, []);

  const activeProjectMeta = projects.find((p) => p.id === activeProjectId) || null;

  return (
    <HomeCenterCtx.Provider
      value={{
        token, currentUser, teamUsers, login, register, switchDemoUser, logout,
        projects, activeProjectId, activeProjectMeta, activity, refreshHomeCenter,
        openProject, createNewProject, cloneExistingProject, deleteExistingProject, saveActiveProjectToServer,
        catalog, libraryIndex, isRescanningLibrary, rescanLibrary, addCustomCable, deleteCustomCable, setCustomRows,
        state, isRecalculatingDag, activeVoltageLevel, applyVoltageLevel, activeRouteType, applyRouteType, updateContext, getWbInput, setWbInput, runWbCalc,
        applyMasterCable, recalculateEntireDag, exportProjectJson, importProjectJson,
      }}
    >
      {children}
    </HomeCenterCtx.Provider>
  );
}

export function useHomeCenter() {
  const ctx = useContext(HomeCenterCtx);
  if (!ctx) throw new Error("useHomeCenter must be used inside HomeCenterProvider");
  return ctx;
}
