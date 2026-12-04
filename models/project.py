"""작품/모집 배역(projects) 테이블 CRUD."""
from __future__ import annotations

from database.db import get_connection, rows_to_dicts
from utils.helpers import PROJECT_GENDERS, PROJECT_STATUSES, join_tags

FIELDS = ["title", "genre", "production_company", "role_name", "age_min", "age_max", "gender",
          "required_style", "character_description", "required_skills", "min_experience", "status"]


def validate_project(data: dict) -> dict:
    clean = {k: data.get(k) for k in FIELDS if k in data}
    for key in ("title", "genre", "role_name"):
        clean[key] = (clean.get(key) or "").strip()
    if not clean["title"]:
        raise ValueError("작품명을 입력하세요.")
    if not clean["genre"]:
        raise ValueError("작품 장르를 선택하세요.")
    if not clean["role_name"]:
        raise ValueError("모집 배역명을 입력하세요.")
    try:
        clean["age_min"] = int(clean.get("age_min"))
        clean["age_max"] = int(clean.get("age_max"))
    except (TypeError, ValueError):
        raise ValueError("희망 연령대를 숫자로 입력하세요.") from None
    if not (1 <= clean["age_min"] <= clean["age_max"] <= 120):
        raise ValueError("희망 연령대가 올바르지 않습니다 (최소 ≤ 최대, 1~120).")
    clean["gender"] = clean.get("gender") or "무관"
    if clean["gender"] not in PROJECT_GENDERS:
        raise ValueError("희망 성별이 올바르지 않습니다.")
    clean["status"] = clean.get("status") or "모집중"
    if clean["status"] not in PROJECT_STATUSES:
        raise ValueError("모집 상태가 올바르지 않습니다.")
    clean["min_experience"] = int(clean.get("min_experience") or 0)
    if clean["min_experience"] < 0:
        raise ValueError("요구 경력은 0년 이상이어야 합니다.")
    for key in ("required_style", "required_skills"):
        clean[key] = join_tags(clean.get(key) or "")
    if not clean["required_style"]:
        raise ValueError("요구하는 연기 스타일을 하나 이상 입력하세요.")
    for key in ("production_company", "character_description"):
        clean[key] = (clean.get(key) or "").strip()
    return clean


def create_project(data: dict, db_path=None) -> int:
    clean = validate_project(data)
    cols = ", ".join(clean)
    marks = ", ".join("?" for _ in clean)
    with get_connection(db_path) as conn:
        cur = conn.execute(f"INSERT INTO projects ({cols}) VALUES ({marks})", list(clean.values()))
        return cur.lastrowid


def get_project(project_id: int, db_path=None) -> dict | None:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
    return dict(row) if row else None


def list_projects(keyword: str | None = None, status: str | None = None,
                  genre: str | None = None, db_path=None) -> list[dict]:
    sql = """SELECT p.*,
                    (SELECT COUNT(DISTINCT run_id) FROM casting_results r
                      WHERE r.project_id = p.project_id) AS match_runs
             FROM projects p WHERE 1 = 1"""
    params: list = []
    if keyword and keyword.strip():
        sql += " AND (p.title LIKE ? OR p.role_name LIKE ?)"
        params += [f"%{keyword.strip()}%"] * 2
    if status and status in PROJECT_STATUSES:
        sql += " AND p.status = ?"
        params.append(status)
    if genre:
        sql += " AND p.genre = ?"
        params.append(genre)
    sql += " ORDER BY CASE p.status WHEN '모집중' THEN 0 WHEN '보류' THEN 1 ELSE 2 END, p.project_id DESC"
    with get_connection(db_path) as conn:
        return rows_to_dicts(conn.execute(sql, params).fetchall())


def update_project(project_id: int, data: dict, db_path=None) -> bool:
    current = get_project(project_id, db_path)
    if current is None:
        return False
    merged = {k: current[k] for k in FIELDS}
    merged.update({k: v for k, v in data.items() if k in FIELDS})
    clean = validate_project(merged)
    sets = ", ".join(f"{k} = ?" for k in clean)
    with get_connection(db_path) as conn:
        cur = conn.execute(
            f"UPDATE projects SET {sets}, updated_at = datetime('now','localtime') WHERE project_id = ?",
            [*clean.values(), project_id],
        )
        return cur.rowcount > 0


def delete_project(project_id: int, db_path=None) -> bool:
    """작품 삭제. 관련 매칭 결과는 FK ON DELETE CASCADE로 함께 삭제된다."""
    with get_connection(db_path) as conn:
        cur = conn.execute("DELETE FROM projects WHERE project_id = ?", (project_id,))
        return cur.rowcount > 0


def count_projects(status: str | None = None, db_path=None) -> int:
    with get_connection(db_path) as conn:
        if status:
            return conn.execute("SELECT COUNT(*) FROM projects WHERE status = ?", (status,)).fetchone()[0]
        return conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
