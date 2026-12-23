import type { ProjectStateData } from "@/types/suite";

export type PdfProjectEnv = "ONSHORE" | "NEARSHORE" | "OFFSHORE";

/**
 * Extracts live calculated workbook state from WB01..WB10 into the exact
 * payload structure expected by PdfReportBuilderModal & backend PDF Report Engine v5.0.
 * Any section whose workbook has not been computed yet is left omitted so
 * backend `autofill_request()` populates compliant IEC/IEEE/QCVN defaults.
 */
export function buildPdfWorkbookState(state: ProjectStateData): Record<string, unknown> {
  const ctx = state.context;
  const mi = state.module_inputs || {};
  const mr = state.module_results || {};

  const wb1In = (mi.WB01 || {}) as Record<string, unknown>;
  const wb2In = (mi.WB02 || {}) as Record<string, unknown>;
  const wb2Out = (mr.WB02?.outputs || {}) as Record<string, unknown>;
  const wb3In = (mi.WB03 || {}) as Record<string, unknown>;
  const wb6In = (mi.WB06 || {}) as Record<string, unknown>;
  const wb6Out = (mr.WB06?.outputs || {}) as Record<string, unknown>;
  const wb8In = (mi.WB08 || {}) as Record<string, unknown>;
  const wb9In = (mi.WB09 || {}) as Record<string, unknown>;

  // Determine project environment from route_type / WB08 site mode
  let env: PdfProjectEnv = "ONSHORE";
  const routeType = String(ctx.route_type || wb2In.route_type || wb1In.route_type || "onshore_cable");
  const wb8Env = String(wb8In.environment_type || wb8In.site_mode || "").toLowerCase();
  if (wb8Env.includes("offshore")) {
    env = "OFFSHORE";
  } else if (wb8Env.includes("nearshore") || routeType === "submarine_cable") {
    env = "NEARSHORE";
  }

  const voltageKv = Number(wb6In.Un_kV ?? wb2In.Un_kV ?? wb1In.Un_kV ?? ctx.Un_kV ?? 35) || 35;

  const payload: Record<string, unknown> = {
    meta: {
      project_name: ctx.project_name || "NHÀ MÁY ĐIỆN GIÓ MẪU",
      owner_name: ctx.engineer ? `KS. ${ctx.engineer}` : "CHỦ ĐẦU TƯ DỰ ÁN",
      stage: "BCNCKT",
      environment: env,
      voltage_kv: voltageKv,
      doc_code: ctx.project_code || "PLTT-DIEN-01",
      include_cover: true,
      include_toc: true,
    },
  };

  // PL-01: Cable Selection (from WB02 live ampacity + WB01 geometry)
  if (mr.WB02 && Number(wb2In.section_mm2 || 0) > 0 && Number(wb2Out.I_amp_A || 0) > 0) {
    const uKv = Number(wb2In.Un_kV ?? voltageKv);
    const mat = String(wb2In.conductor_material || "Cu");
    const sec = Number(wb2In.section_mm2);
    const iRated = Number(wb2Out.I_amp_A);
    const iLoad = Number(wb2In.I_load_A || iRated * 0.75);
    const pTotalMw = Number(((Math.sqrt(3) * uKv * iLoad * 0.95) / 1000).toFixed(2));
    const jTubeGap = Number(wb2In.j_tube_air_gap_mm || 0);
    const isSub = String(wb2In.route_type || routeType) === "submarine_cable" || jTubeGap > 0;
    payload.cable_cases = [
      {
        title: `LỰA CHỌN CÁP ${isSub ? "NGẦM BIỂN" : "NGẦM ĐẤT"} ${Math.round(uKv)}kV — ${sec} mm² (${mat}) [ĐỒNG BỘ WB02]`,
        environment: isSub ? (env === "OFFSHORE" ? "OFFSHORE" : "NEARSHORE") : "ONSHORE",
        u_kv: uKv,
        i_sc_ka: Number(wb3In.Isc_3p_kA ?? ctx.Isc_3p_kA ?? 8.43),
        t_sc_s: Number(wb3In.t_fault_s ?? ctx.t_fault_s ?? 0.5),
        cos_phi: 0.95,
        n_turbines: 1,
        p_turbine_mw: Math.max(1, pTotalMw),
        conductor_mat: mat,
        cable_desc: `Cáp ${isSub ? "ngầm biển" : "ngầm đất"} ${mat}/XLPE ${Math.round(uKv)}kV tiết diện ${sec} mm²`,
        s_selected_mm2: sec,
        i_rated_a: Number(iRated.toFixed(1)),
        f1: 1.0,
        f1_desc: `Nhiệt độ môi trường thiết kế ${Number(wb2In.T_amb_C ?? ctx.T_amb_C ?? 25)}°C`,
        f2: 1.0,
        f2_desc: `${Number(wb2In.n_groups ?? 1)} mạch cáp`,
        f3: 0.99,
        f3_desc: `Độ sâu chôn ${Number(wb2In.burial_depth_m ?? 1.5)} m, ρ_T=${Number(wb2In.rho_T_K_m_W ?? 1.0)} K·m/W`,
        j_tube_check: isSub || jTubeGap > 0,
        j_tube_derating: 0.88,
      },
    ];
  }

  // PL-02: Cable Short-Circuit (from WB03 live inputs)
  if (mr.WB03 && Number(wb3In.S_cond_mm2 || 0) > 0) {
    const sCond = Number(wb3In.S_cond_mm2);
    const mat = String(wb3In.conductor_material || "Cu");
    const shMatRaw = String(wb3In.sheath_material || "Cu");
    const scrMat = shMatRaw === "Pb" ? "Pb_sheath" : "Cu_screen";
    payload.short_circuit_cases = [
      {
        label: `Cáp ${Math.round(voltageKv)}kV - ${sCond} mm² (${mat}) [WB03]`,
        s_mm2: sCond,
        material: mat,
        i_sc_req_ka: Number(wb3In.Isc_3p_kA ?? ctx.Isc_3p_kA ?? 8.43),
        t_check_s: Number(wb3In.t_fault_s ?? 1.0),
        screen_s_mm2: Number(wb3In.S_sheath_mm2 ?? 50),
        screen_mat: scrMat,
      },
    ];
  }

  // PL-03: Feeder Voltage Drop & Losses (from WB06 live multi-feeder BFS)
  const sldData = wb6Out.sld_data as {
    u_n_kv?: number;
    feeders?: Array<{
      name: string;
      nodes: Array<{
        node: string;
        parent: string;
        cosphi: number;
        outgoing_segment: {
          from_node: string;
          to_node: string;
          cable_name: string;
          length_m: number;
          i_load_A: number;
          i_cp_A: number;
          r_t_ohm_km?: number;
          r20_ohm_km?: number;
          x_ohm_km?: number;
          du_pct: number;
        };
      }>;
      totals?: { sum_du_pct?: number };
    }>;
  } | undefined;

  if (sldData?.feeders && sldData.feeders.length > 0) {
    const uKv = Number(sldData.u_n_kv ?? wb6In.Un_kV ?? voltageKv);
    const cosPhi = Number(wb6In.cosphi_default ?? 0.95);
    payload.feeders = sldData.feeders.map((f) => ({
      name: f.name,
      u_kv: uKv,
      cos_phi: cosPhi,
      segments: f.nodes.map((nc) => {
        const s = nc.outgoing_segment;
        const lRoute = Math.max(1, Math.round(Number(s.length_m || 100)));
        return {
          from: s.from_node || nc.node,
          to: s.to_node || nc.parent,
          L_route_m: lRoute,
          L_cable_m: Number((lRoute * 1.05).toFixed(1)),
          I_calc_a: Number(s.i_load_A || 0),
          I_cat_a: Number(s.i_cp_A || 400),
          desc: s.cable_name || "XLPE / ACSR",
          n_parallel: 1,
          area_mm2: 300,
          R_ohm_km: Number(s.r_t_ohm_km ?? s.r20_ohm_km ?? 0.12),
          X_ohm_km: Number(s.x_ohm_km ?? 0.12),
          cum_du_pct: Number(f.totals?.sum_du_pct ?? s.du_pct ?? 0),
        };
      }),
    }));
  }

  // PL-04: WTG Earthing Units (from WB08 live multi-site inputs)
  if (mr.WB08 && Object.keys(wb8In).length > 0) {
    const units: Array<Record<string, unknown>> = [
      {
        wtg_id: String(wb8In.wtg_name || "WTG 1.1"),
        site_type: "ONSHORE",
        I_sc_ka: Number(wb8In.I_fault_kA ?? ctx.Ik2E_kA ?? 8.47),
        tc_s: Number(wb8In.t_s_s ?? 1.0),
        material: "Cu_soft",
        s_selected_mm2: 70,
        rho_1: Number(wb8In.rho_1_ohm_m ?? 216),
        rho_2: Number(wb8In.rho_2_ohm_m ?? 673),
        H_m: Number(wb8In.h_layer1_m ?? 3.2),
        D_outer_m: Number(wb8In.D_ring_m ?? 26),
        n_rods_ring: Number(wb8In.n_rods ?? 16),
        L_rod_ring_m: Number(wb8In.L_rod_m ?? 2.4),
        n_wells: Number(wb8In.n_deep_wells ?? 2),
        L_well_m: Number(wb8In.L_well_m ?? 40),
        R_limit_ohm: 4.0,
      },
    ];
    if (Number(wb8In.ns_pile_count ?? 0) > 0) {
      units.push({
        wtg_id: "WTG-NS-01",
        site_type: "NEARSHORE",
        foundation_type: "Monopile / Đài cọc",
        I_sc_ka: Number(wb8In.ns_I_fault_kA ?? 12.5),
        tc_s: 1.0,
        material: "Cu_soft",
        s_selected_mm2: 95,
        rho_seawater: Number(wb8In.ns_rho_sea_ohm_m ?? 0.25),
        rho_seabed: Number(wb8In.ns_rho_seabed_ohm_m ?? 2.5),
        water_depth_m: Number(wb8In.ns_water_depth_m ?? 8.0),
        pile_diameter_m: Number(wb8In.ns_pile_d_m ?? 1.5),
        pile_embed_m: Number(wb8In.ns_pile_embed_m ?? 25.0),
        n_piles: Number(wb8In.ns_pile_count ?? 6),
        n_anodes: 24,
        R_limit_ohm: 1.0,
      });
    }
    if (Number(wb8In.os_pile_embed_m ?? 0) > 0) {
      units.push({
        wtg_id: "WTG-OS-01",
        site_type: "OFFSHORE",
        foundation_type: String(wb8In.os_foundation_type || "Monopile / Jacket"),
        I_sc_ka: Number(wb8In.os_I_fault_kA ?? 16.0),
        tc_s: 1.0,
        material: "Cu_soft",
        s_selected_mm2: 120,
        rho_seawater: Number(wb8In.os_rho_sea_ohm_m ?? 0.25),
        rho_seabed: Number(wb8In.os_rho_seabed_ohm_m ?? 1.8),
        water_depth_m: Number(wb8In.os_water_depth_m ?? 28.0),
        pile_diameter_m: Number(wb8In.os_pile_d_m ?? 6.5),
        pile_embed_m: Number(wb8In.os_pile_embed_m ?? 35.0),
        n_piles: Number(wb8In.os_pile_count ?? 1),
        n_anodes: 48,
        R_limit_ohm: 1.0,
      });
    }
    payload.wtg_earthing_units = units;
  }

  // PL-05..PL-09: OHL Ampacity, GSW, Sag-Tension, Insulator, Tower Earthing (from WB09 live inputs)
  if (mr.WB09 && Object.keys(wb9In).length > 0) {
    const rawCond = String(wb9In.conductor_id || "ACSR_120_19").replace("_", "-").replace("_", "/");
    const cond = ["ACSR-120/19", "ACSR-185/29", "ACSR-240/32", "ACSR-300/39", "ACSR-400/51"].includes(rawCond)
      ? rawCond
      : "ACSR-120/19";
    const uOjl = Number(wb9In.Un_kV ?? voltageKv);
    payload.ohl_ampacity_cases = [
      {
        conductor: cond,
        u_kv: uOjl,
        n_bundle: Number(wb9In.n_bundle ?? 1),
        k_pp: 1.0,
        v_wind: Number(wb9In.wind_speed_m_s ?? 0.5),
        Si: 900.0,
        gamma: 0.5,
        Ke: 0.6,
        T1: Number(wb9In.T_ambient_C ?? 40.0),
        T2: Number(wb9In.T_max_C ?? 90.0),
      },
    ];
    payload.gsw_cases = [
      {
        wire_type: String(wb9In.opgw_id || "OPGW-57"),
        material_desc: "Dây chống sét kết hợp cáp quang OPGW",
        S_mm2: 57.0,
        K_factor: 91.0,
        t_s: Number(wb9In.t_opgw_s ?? 0.35),
        I_sc_req_ka: Number(wb9In.Isc_1p_kA ?? ctx.Isc_1p_kA ?? 8.43),
      },
    ];
    payload.sag_tension_cases = [
      {
        title_code: "3.1",
        conductor: cond,
        pole_type: "BTLT",
        H_qd_m: Number(wb9In.H_attach_m ?? 16.0),
        Q0_daN_m2: Number(wb9In.Q_tc_wind_daN_m2 ?? 65.0),
        terrain: "B",
        Tmax: 55.0,
        Tmin: 6.4,
        Ttb: 22.1,
        spans_m: [50, 75, 100, 125, 150, 175, 200],
      },
    ];
    payload.insulator_hardware = {
      u_kv: uOjl,
      creepage_mm_kv: 20.0,
      suspension_insulator: { code: "U70BS", H_mm: 127, d_mm: 255, D_creep_mm: 295, load_daN: 7000, Uu_kV: 40, weight_kg: 4 },
      tension_insulator: { code: "U160BS", H_mm: 160, d_mm: 280, D_creep_mm: 315, load_daN: 16000, Uu_kV: 45, weight_kg: 6 },
      hardware_cases: [
        { conductor: cond, pole_type: "BTLT", span_wind_m: Number(wb9In.span_L_m ?? 80), span_weight_m: 100, Q0: Number(wb9In.Q_tc_wind_daN_m2 ?? 66.41), k_break_susp: 0.5 },
        { conductor: cond, pole_type: "STEEL", span_wind_m: Number(wb9In.span_L_m ?? 80), span_weight_m: 100, Q0: Number(wb9In.Q_tc_wind_daN_m2 ?? 66.41), k_break_susp: 0.5 },
      ],
    };
    payload.ohl_earthing_cases = [
      {
        code: `TĐ${Number(wb9In.n_rays ?? 4)}x${Number(wb9In.L_ray_m ?? 30)}HC`,
        rho_ohm_m: Number(wb9In.rho_soil_ohm_m ?? ctx.rho_soil_ohm_m ?? 500.0),
        b_strip_m: 0.04,
        t0_m: 1.0,
        L_strip_m: Number(wb9In.L_ray_m ?? 30.0),
        d_rod_m: 0.06,
        b_rod_m: 0.063,
        L_rod_m: 2.5,
        k_m: 2.0,
        n_c: 1,
        mu_t: 0.97,
        mu_c: 0.97,
        n_rays: Number(wb9In.n_rays ?? 4),
        mu_sys: 0.6,
        chem_factor: wb9In.use_san_earth ? 0.575 : 1.0,
        R_limit_ohm: 10.0,
      },
    ];
  }

  return payload;
}
