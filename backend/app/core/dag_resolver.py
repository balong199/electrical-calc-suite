"""
DAG Dependency Resolver v3.0 — Supports both WB01..WB10 and M01..M10 IDs.
Guarantees acyclic graph, deterministic topological order, and accurate stale propagation.
"""
from __future__ import annotations

from collections import deque
from typing import Dict, List, Set, Tuple

MODULE_IDS: List[str] = ["M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08", "M09", "M10"]
WB_IDS: List[str] = ["WB01", "WB02", "WB03", "WB04", "WB05", "WB06", "WB07", "WB08", "WB09", "WB10"]

WB_TO_MOD: Dict[str, str] = {f"WB{i:02d}": f"M{i:02d}" for i in range(1, 11)}
MOD_TO_WB: Dict[str, str] = {f"M{i:02d}": f"WB{i:02d}" for i in range(1, 11)}


def normalize_module_id(raw_id: str) -> str:
    up = raw_id.strip().upper()
    if up in WB_TO_MOD:
        return WB_TO_MOD[up]
    return up


MODULE_META: Dict[str, Dict[str, str]] = {
    "M01": {"wb_id": "WB01", "name": "Thông số Cáp ngầm & Đường dây", "short": "Thông số Cáp & ĐZ", "standards": "IEC 60287-1-1:2023, Carson–Pollaczek"},
    "M02": {"wb_id": "WB02", "name": "Dòng mang tải & Nhiệt Cáp ngầm / J-Tube", "short": "Dòng tải & J-Tube", "standards": "IEC 60287-1-1/2-1, IEC 60502-2"},
    "M03": {"wb_id": "WB03", "name": "Ngắn mạch Nhiệt & Lực kẹp Cáp / Cáp biển", "short": "Ngắn mạch & Kẹp cáp", "standards": "IEC 60949, DNV-RP-F401, IEC 61914"},
    "M04": {"wb_id": "WB04", "name": "Điện áp Cảm ứng Vỏ cáp & SVL", "short": "Vỏ cáp & SVL", "standards": "IEEE Std 575-2014, IEC 60099-4, QCVN 26:2025"},
    "M05": {"wb_id": "WB05", "name": "Quá độ Đóng cắt 500/220/35kV (TRV, CSV, CLR)", "short": "Quá độ TBA & ĐZ", "standards": "IEC 62271-100/110, IEC 60071, QĐ 789/QĐ-EVN"},
    "M06": {"wb_id": "WB06", "name": "Tổn thất Điện áp, Công suất & Trung tính 35 kV", "short": "Tổn thất & Trung tính", "standards": "TT 05/2025/TT-BCT, QCVN 26:2025/BCT"},
    "M07": {"wb_id": "WB07", "name": "Cân bằng CSPK & Tối ưu SVG tại POC", "short": "CSPK & SVG tại POC", "standards": "TT 05/2025/TT-BCT (±0.33, cosφ=0.95)"},
    "M08": {"wb_id": "WB08", "name": "Tiếp địa Trạm biến áp & Móng Tuabin Gió", "short": "Tiếp địa TBA & WTG", "standards": "IEEE Std 80-2013, IEC 61400-24:2019"},
    "M09": {"wb_id": "WB09", "name": "Đường dây Tải điện Trên không 22–500 kV (5 Hạng mục)", "short": "ĐZ Trên không 5 HM", "standards": "QCVN 26:2025, IEEE 738, TCVN 2737, IEC 60815"},
    "M10": {"wb_id": "WB10", "name": "Kinh tế – Tài chính NLTT & DPPA 6 Cấu hình", "short": "Tài chính DPPA 6 CH", "standards": "Luật ĐL 61/2024, NĐ 57/2025, TT 12/2025"},
}

DAG_EDGES: Dict[str, List[str]] = {
    "M01": ["M02", "M03", "M04", "M05", "M06"],
    "M02": ["M03", "M04", "M06"],
    "M03": ["M08"],
    "M04": ["M05"],
    "M05": [],
    "M06": ["M07", "M10"],
    "M07": ["M10"],
    "M08": [],
    "M09": [],
    "M10": [],
}

CONTEXT_FIELD_MODULES: Dict[str, List[str]] = {
    "route_type": ["M01", "M02", "M03", "M04", "M05", "M06", "M07", "M09"],
    "S_cond_mm2": ["M01", "M02", "M03", "M04", "M05", "M06", "M07", "M10"],
    "conductor_material": ["M01", "M02", "M03", "M06"],
    "Un_kV": ["M01", "M02", "M04", "M05", "M06", "M07", "M09"],
    "Um_kV": ["M05", "M09"],
    "f_Hz": ["M01", "M02", "M04", "M05", "M06", "M07"],
    "Isc_3p_kA": ["M03", "M05"],
    "Isc_1p_kA": ["M03", "M04", "M05", "M08", "M09"],
    "Ik2E_kA": ["M03", "M06", "M08"],
    "X_R_ratio": ["M03", "M05", "M08"],
    "T_amb_C": ["M02", "M06", "M09"],
    "rho_soil_ohm_m": ["M01", "M04", "M08", "M09"],
    "rho_T_K_m_W": ["M02"],
    "t_fault_s": ["M03", "M08", "M09"],
    "neutral_mode": ["M05", "M06", "M08"],
}


def validate_acyclic() -> Tuple[bool, List[str]]:
    in_degree: Dict[str, int] = {m: 0 for m in MODULE_IDS}
    for src, targets in DAG_EDGES.items():
        for dst in targets:
            in_degree[dst] += 1
    queue = deque(sorted([m for m, deg in in_degree.items() if deg == 0]))
    order: List[str] = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for nxt in sorted(DAG_EDGES[node]):
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)
    return len(order) == len(MODULE_IDS), order


def get_topological_order() -> List[str]:
    ok, order = validate_acyclic()
    if not ok:
        raise RuntimeError("Phát hiện vòng lặp trong đồ thị phụ thuộc DAG!")
    return order


def get_downstream_modules(source_module: str) -> List[str]:
    src = normalize_module_id(source_module)
    if src not in DAG_EDGES:
        return []
    visited: Set[str] = set()
    queue = deque(DAG_EDGES[src])
    while queue:
        curr = queue.popleft()
        if curr in visited:
            continue
        visited.add(curr)
        for nxt in DAG_EDGES[curr]:
            if nxt not in visited:
                queue.append(nxt)
    topo = get_topological_order()
    return [m for m in topo if m in visited]


def get_impacted_by_context_fields(changed_fields: List[str]) -> Dict[str, List[str]]:
    direct: Set[str] = set()
    for field in changed_fields:
        direct.update(CONTEXT_FIELD_MODULES.get(field, []))
    all_impacted: Set[str] = set(direct)
    for m in list(direct):
        all_impacted.update(get_downstream_modules(m))
    topo = get_topological_order()
    return {
        "direct": [m for m in topo if m in direct],
        "recalc_order": [m for m in topo if m in all_impacted],
        "recalc_wb_order": [MOD_TO_WB[m] for m in topo if m in all_impacted],
    }


def get_dag_graph() -> Dict[str, object]:
    ok, topo = validate_acyclic()
    edges = []
    for src, dsts in DAG_EDGES.items():
        for dst in dsts:
            edges.append({"source": src, "target": dst, "source_wb": MOD_TO_WB[src], "target_wb": MOD_TO_WB[dst]})
    return {
        "is_acyclic": ok,
        "topological_order": topo,
        "wb_topological_order": [MOD_TO_WB[m] for m in topo],
        "nodes": [{"id": m, **MODULE_META[m]} for m in MODULE_IDS],
        "edges": edges,
        "context_dependencies": CONTEXT_FIELD_MODULES,
    }
