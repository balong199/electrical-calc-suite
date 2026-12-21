"""
Multi-User Home Center Database (SQLite):
Supports multiple engineers signing in / registering / switching team profiles,
creating / cloning / sharing / persisting 10-Workbook Engineering Projects,
and viewing live Team Activity feed just like a Home Center Portal.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DB_PATH = DATA_DIR / "home_center.db"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash_password(password: str, salt: Optional[str] = None) -> str:
    s = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), s.encode("utf-8"), 120_000)
    return f"{s}${dk.hex()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        salt, expected_hex = stored.split("$", 1)
        cand = _hash_password(password, salt)
        return hmac.compare_digest(cand, stored)
    except Exception:
        return False


def _conn() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(DB_PATH))
    con.row_factory = sqlite3.Row
    return con


def init_home_center_db() -> None:
    con = _conn()
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'Kỹ sư Thiết kế',
            department TEXT NOT NULL DEFAULT 'Phòng Hệ thống Điện',
            avatar_color TEXT NOT NULL DEFAULT '#2563eb',
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            code TEXT NOT NULL,
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            voltage_level TEXT NOT NULL DEFAULT '500/220/35 kV',
            category TEXT NOT NULL DEFAULT 'Điện gió & TBA',
            visibility TEXT NOT NULL DEFAULT 'team',
            owner_id TEXT NOT NULL,
            owner_name TEXT NOT NULL,
            state_json TEXT NOT NULL,
            pass_count INTEGER NOT NULL DEFAULT 0,
            warn_count INTEGER NOT NULL DEFAULT 0,
            fail_count INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (owner_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS activity_logs (
            id TEXT PRIMARY KEY,
            user_name TEXT NOT NULL,
            action TEXT NOT NULL,
            target_name TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )
    con.commit()

    # Seed default team users & 3 real Vietnamese reference projects if empty
    user_count = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count == 0:
        now = _now_iso()
        seed_users = [
            ("u_admin", "admin@ecs.vn", "KS. Nguyễn Minh Đức", "Kỹ sư trưởng HTĐ", "Ban Kỹ thuật & Thẩm tra", "#1d4ed8", _hash_password("admin123")),
            ("u_eng1", "kysu1@ecs.vn", "KS. Trần Thị Lan Anh", "Kỹ sư Cáp ngầm & TBA", "Phòng Thiết kế Lưới", "#059669", _hash_password("kysu123")),
            ("u_eng2", "thamtra@ecs.vn", "ThS. Lê Hoàng Nam", "Chuyên gia NLTT & DPPA", "Phòng Kinh tế Năng lượng", "#7c3aed", _hash_password("thamtra123")),
        ]
        cur.executemany(
            "INSERT INTO users (id, email, full_name, role, department, avatar_color, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [(u[0], u[1], u[2], u[3], u[4], u[5], u[6], now) for u in seed_users],
        )

        seed_projects = [
            (
                "proj_sample_500kv", "PRJ-500KV-01", "Dự án Mẫu 500 kV — TBA & Cáp ngầm Siêu cao áp",
                "Tính toán thông số cáp ngầm 10.07km x 2 mạch, dòng tải IEC 60287, SVL 500kV, quá độ TRV/RRRV & vầng quang ACSR 400/51.",
                "500/220 kV", "TBA & Cáp Siêu cao áp", "team", "u_admin", "KS. Nguyễn Minh Đức",
                json.dumps({
                    "schema_version": "3.2.0",
                    "context": {
                        "project_name": "Dự án Mẫu 500 kV — TBA & Cáp ngầm Siêu cao áp",
                        "project_code": "PRJ-500KV-01",
                        "engineer": "KS. Nguyễn Minh Đức",
                        "route_type": "onshore_cable",
                        "Un_kV": 500, "Um_kV": 550, "f_Hz": 50,
                        "Isc_3p_kA": 40, "Isc_1p_kA": 35, "Ik2E_kA": 8.47,
                        "X_R_ratio": 14.1, "T_amb_C": 25, "rho_soil_ohm_m": 100,
                        "rho_T_K_m_W": 1.0, "t_fault_s": 0.5, "neutral_mode": "solid",
                    },
                    "module_inputs": {}, "module_results": {}, "stale_modules": {}, "overrides": {},
                }, ensure_ascii=False),
            ),
            (
                "proj_sample_35kv", "PRJ-35KV-01", "Dự án Mẫu 35 kV — Điện gió Trên bờ, Mạng thu gom & Tiếp địa",
                "Kiểm tra tổn thất BFS, dòng điện dung trung tính cách ly 35kV (QCVN 26:2025), ngắn mạch IEC 60949, tiếp địa Tuabin 2 lớp đất & ĐZ 110kV.",
                "110/35 kV", "Điện gió Trên bờ", "team", "u_eng1", "KS. Trần Thị Lan Anh",
                json.dumps({
                    "schema_version": "3.2.0",
                    "context": {
                        "project_name": "Dự án Mẫu 35 kV — Điện gió Trên bờ, Mạng thu gom & Tiếp địa",
                        "project_code": "PRJ-35KV-01",
                        "engineer": "KS. Trần Thị Lan Anh",
                        "route_type": "onshore_cable",
                        "Un_kV": 35, "Um_kV": 40.5, "f_Hz": 50,
                        "Isc_3p_kA": 25, "Isc_1p_kA": 8.5, "Ik2E_kA": 8.47,
                        "X_R_ratio": 12.0, "T_amb_C": 28, "rho_soil_ohm_m": 147,
                        "rho_T_K_m_W": 1.2, "t_fault_s": 1.0, "neutral_mode": "isolated",
                    },
                    "module_inputs": {}, "module_results": {}, "stale_modules": {}, "overrides": {},
                }, ensure_ascii=False),
            ),
            (
                "proj_sample_66kv_sea", "PRJ-66KV-SEA", "Dự án Mẫu 66 kV Biển — Cáp ngầm biển, CSPK/SVG & DPPA",
                "Cáp ngầm biển DNV-RP-F401, kiểm toán cân bằng CSPK & tối ưu SVG ±25 MVAr tại POC (TT 05/2025) & phân tích IRR/FIRR/EIRR 6 cấu hình DPPA.",
                "220/66/35 kV", "Điện gió Biển & DPPA", "team", "u_eng2", "ThS. Lê Hoàng Nam",
                json.dumps({
                    "schema_version": "3.2.0",
                    "context": {
                        "project_name": "Dự án Mẫu 66 kV Biển — Cáp ngầm biển, CSPK/SVG & DPPA",
                        "project_code": "PRJ-66KV-SEA",
                        "engineer": "ThS. Lê Hoàng Nam",
                        "route_type": "submarine_cable",
                        "Un_kV": 66, "Um_kV": 72.5, "f_Hz": 50,
                        "Isc_3p_kA": 31.5, "Isc_1p_kA": 25.0, "Ik2E_kA": 8.47,
                        "X_R_ratio": 14.1, "T_amb_C": 25, "rho_soil_ohm_m": 100,
                        "rho_T_K_m_W": 0.75, "t_fault_s": 0.5, "neutral_mode": "ngr",
                    },
                    "module_inputs": {}, "module_results": {}, "stale_modules": {}, "overrides": {},
                }, ensure_ascii=False),
            ),
        ]
        cur.executemany(
            """INSERT INTO projects
               (id, code, name, description, voltage_level, category, visibility, owner_id, owner_name, state_json, pass_count, warn_count, fail_count, updated_at, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, ?, ?)""",
            [(p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9], now, now) for p in seed_projects],
        )

        cur.executemany(
            "INSERT INTO activity_logs (id, user_name, action, target_name, created_at) VALUES (?, ?, ?, ?, ?)",
            [
                (str(uuid.uuid4()), "KS. Nguyễn Minh Đức", "khởi tạo dự án mẫu", "Dự án Mẫu 500 kV — TBA & Cáp ngầm Siêu cao áp", now),
                (str(uuid.uuid4()), "KS. Trần Thị Lan Anh", "chia sẻ dự án nhóm", "Dự án Mẫu 35 kV — Điện gió Trên bờ, Mạng thu gom & Tiếp địa", now),
                (str(uuid.uuid4()), "ThS. Lê Hoàng Nam", "cập nhật mô hình DPPA", "Dự án Mẫu 66 kV Biển — Cáp ngầm biển, CSPK/SVG & DPPA", now),
            ],
        )
        con.commit()
    con.close()


def _user_dict(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "email": row["email"],
        "full_name": row["full_name"],
        "role": row["role"],
        "department": row["department"],
        "avatar_color": row["avatar_color"],
    }


def list_team_users() -> List[Dict[str, Any]]:
    con = _conn()
    rows = con.execute("SELECT id, email, full_name, role, department, avatar_color FROM users ORDER BY created_at ASC").fetchall()
    con.close()
    return [_user_dict(r) for r in rows]


def register_user(email: str, password: str, full_name: str, role: str, department: str) -> Dict[str, Any]:
    con = _conn()
    existing = con.execute("SELECT id FROM users WHERE LOWER(email) = LOWER(?)", (email.strip(),)).fetchone()
    if existing:
        con.close()
        raise ValueError("Email này đã được đăng ký trong Home Center.")
    uid = f"u_{uuid.uuid4().hex[:10]}"
    palette = ["#2563eb", "#059669", "#7c3aed", "#d97706", "#db2777", "#0891b2"]
    color = palette[hash(email) % len(palette)]
    now = _now_iso()
    con.execute(
        "INSERT INTO users (id, email, full_name, role, department, avatar_color, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (uid, email.strip().lower(), full_name.strip(), role.strip() or "Kỹ sư Thiết kế", department.strip() or "Phòng Hệ thống Điện", color, _hash_password(password), now),
    )
    token = secrets.token_urlsafe(32)
    con.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, uid, now))
    con.execute(
        "INSERT INTO activity_logs (id, user_name, action, target_name, created_at) VALUES (?, ?, ?, ?, ?)",
        (str(uuid.uuid4()), full_name.strip(), "gia nhập Home Center", department.strip() or "Phòng Hệ thống Điện", now),
    )
    con.commit()
    user_row = con.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    con.close()
    return {"token": token, "user": _user_dict(user_row)}


def login_user(email: str, password: str) -> Dict[str, Any]:
    con = _conn()
    row = con.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (email.strip(),)).fetchone()
    if not row or not _verify_password(password, row["password_hash"]):
        con.close()
        raise ValueError("Email hoặc mật khẩu không đúng.")
    token = secrets.token_urlsafe(32)
    con.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, row["id"], _now_iso()))
    con.commit()
    user = _user_dict(row)
    con.close()
    return {"token": token, "user": user}


def demo_switch_user(user_id: str) -> Dict[str, Any]:
    """Quick profile switch for local multi-user Home Center experience."""
    con = _conn()
    row = con.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row:
        con.close()
        raise ValueError("Không tìm thấy tài khoản người dùng.")
    token = secrets.token_urlsafe(32)
    con.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, row["id"], _now_iso()))
    con.commit()
    user = _user_dict(row)
    con.close()
    return {"token": token, "user": user}


def get_user_by_token(token: Optional[str]) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    con = _conn()
    row = con.execute(
        """SELECT u.* FROM users u
           JOIN sessions s ON s.user_id = u.id
           WHERE s.token = ?""",
        (token,),
    ).fetchone()
    con.close()
    return _user_dict(row) if row else None


def list_projects(user_id: Optional[str]) -> List[Dict[str, Any]]:
    con = _conn()
    if user_id:
        rows = con.execute(
            """SELECT id, code, name, description, voltage_level, category, visibility,
                      owner_id, owner_name, pass_count, warn_count, fail_count, updated_at, created_at
               FROM projects
               WHERE visibility = 'team' OR owner_id = ?
               ORDER BY updated_at DESC""",
            (user_id,),
        ).fetchall()
    else:
        rows = con.execute(
            """SELECT id, code, name, description, voltage_level, category, visibility,
                      owner_id, owner_name, pass_count, warn_count, fail_count, updated_at, created_at
               FROM projects
               WHERE visibility = 'team'
               ORDER BY updated_at DESC"""
        ).fetchall()
    con.close()
    return [dict(r) for r in rows]


def get_project_detail(project_id: str) -> Optional[Dict[str, Any]]:
    con = _conn()
    row = con.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    con.close()
    if not row:
        return None
    d = dict(row)
    state = json.loads(d.pop("state_json"))
    # Auto-invalidate legacy cached WB08 (pre-v3.1) and WB03 (pre-v3.2) sheets so new tabs always load fresh
    mr = state.get("module_results")
    if isinstance(mr, dict):
        if isinstance(mr.get("WB08"), dict):
            wb8_sheets = mr["WB08"].get("sheets") or []
            names8 = [s.get("name") for s in wb8_sheets if isinstance(s, dict)]
            if "1_Do_Wenner_2Lop" not in names8:
                mr.pop("WB08", None)
        if isinstance(mr.get("WB03"), dict):
            wb3_sheets = mr["WB03"].get("sheets") or []
            names3 = [s.get("name") for s in wb3_sheets if isinstance(s, dict)]
            if "PL5_NganMach_LoiCap" not in names3:
                mr.pop("WB03", None)
    d["state"] = state
    return d


def create_project(
    user: Dict[str, Any],
    name: str,
    code: str,
    description: str,
    voltage_level: str,
    category: str,
    visibility: str,
    initial_state: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    pid = f"proj_{uuid.uuid4().hex[:10]}"
    now = _now_iso()
    state = initial_state or {
        "schema_version": "3.0.0",
        "context": {
            "project_name": name,
            "project_code": code,
            "engineer": user["full_name"],
            "Un_kV": 220 if "220" in voltage_level else (35 if "35" in voltage_level else 500),
            "Um_kV": 245 if "220" in voltage_level else (40.5 if "35" in voltage_level else 550),
            "f_Hz": 50, "Isc_3p_kA": 40, "Isc_1p_kA": 35, "Ik2E_kA": 8.47,
            "X_R_ratio": 14.1, "T_amb_C": 25, "rho_soil_ohm_m": 100,
            "rho_T_K_m_W": 1.0, "t_fault_s": 0.5, "neutral_mode": "solid",
        },
        "module_inputs": {}, "module_results": {}, "stale_modules": {}, "overrides": {},
    }
    con = _conn()
    con.execute(
        """INSERT INTO projects
           (id, code, name, description, voltage_level, category, visibility, owner_id, owner_name, state_json, pass_count, warn_count, fail_count, updated_at, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, ?, ?)""",
        (pid, code, name, description, voltage_level, category, visibility, user["id"], user["full_name"], json.dumps(state, ensure_ascii=False), now, now),
    )
    con.execute(
        "INSERT INTO activity_logs (id, user_name, action, target_name, created_at) VALUES (?, ?, ?, ?, ?)",
        (str(uuid.uuid4()), user["full_name"], "tạo mới không gian dự án", name, now),
    )
    con.commit()
    con.close()
    return get_project_detail(pid)  # type: ignore


def save_project_state(project_id: str, user: Dict[str, Any], state: Dict[str, Any], visibility: Optional[str] = None) -> Dict[str, Any]:
    con = _conn()
    existing = con.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not existing:
        con.close()
        raise ValueError("Không tìm thấy dự án.")
    results = state.get("module_results", {}) or {}
    p_cnt = sum(1 for r in results.values() if isinstance(r, dict) and r.get("overall_status") == "PASS")
    w_cnt = sum(1 for r in results.values() if isinstance(r, dict) and r.get("overall_status") == "WARN")
    f_cnt = sum(1 for r in results.values() if isinstance(r, dict) and r.get("overall_status") == "FAIL")
    ctx = state.get("context", {}) or {}
    new_name = ctx.get("project_name") or existing["name"]
    new_code = ctx.get("project_code") or existing["code"]
    new_vis = visibility or existing["visibility"]
    now = _now_iso()

    con.execute(
        """UPDATE projects
           SET name = ?, code = ?, visibility = ?, state_json = ?,
               pass_count = ?, warn_count = ?, fail_count = ?, updated_at = ?
           WHERE id = ?""",
        (new_name, new_code, new_vis, json.dumps(state, ensure_ascii=False), p_cnt, w_cnt, f_cnt, now, project_id),
    )
    con.execute(
        "INSERT INTO activity_logs (id, user_name, action, target_name, created_at) VALUES (?, ?, ?, ?, ?)",
        (str(uuid.uuid4()), user["full_name"], f"lưu bảng tính ({p_cnt} PASS / {f_cnt} FAIL)", new_name, now),
    )
    con.commit()
    con.close()
    return get_project_detail(project_id)  # type: ignore


def clone_project(project_id: str, user: Dict[str, Any]) -> Dict[str, Any]:
    orig = get_project_detail(project_id)
    if not orig:
        raise ValueError("Không tìm thấy dự án gốc để nhân bản.")
    cloned_state = orig["state"]
    if "context" in cloned_state:
        cloned_state["context"]["project_name"] = f"{orig['name']} (Bản sao)"
        cloned_state["context"]["engineer"] = user["full_name"]
    return create_project(
        user=user,
        name=f"{orig['name']} (Bản sao)",
        code=f"{orig['code']}-COPY",
        description=orig["description"],
        voltage_level=orig["voltage_level"],
        category=orig["category"],
        visibility="private",
        initial_state=cloned_state,
    )


def delete_project(project_id: str, user: Dict[str, Any]) -> None:
    con = _conn()
    row = con.execute("SELECT name FROM projects WHERE id = ?", (project_id,)).fetchone()
    if row:
        con.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        con.execute(
            "INSERT INTO activity_logs (id, user_name, action, target_name, created_at) VALUES (?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), user["full_name"], "xóa dự án", row["name"], _now_iso()),
        )
        con.commit()
    con.close()


def list_activity_logs(limit: int = 12) -> List[Dict[str, Any]]:
    con = _conn()
    rows = con.execute("SELECT * FROM activity_logs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    con.close()
    return [dict(r) for r in rows]
