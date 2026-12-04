"""매칭 결과(casting_results) 저장 및 조회."""
from __future__ import annotations

from database.db import get_connection, rows_to_dicts

_RESULT_SELECT = """
    SELECT r.*, a.name AS actor_name, a.age AS actor_age, a.gender AS actor_gender,
           a.profile_image AS actor_image, a.genres AS actor_genres,
           p.title AS project_title, p.role_name AS role_name, p.genre AS project_genre
    FROM casting_results r
    JOIN actors   a ON a.actor_id   = r.actor_id
    JOIN projects p ON p.project_id = r.project_id
"""


def save_results(run_id: str, project_id: int, results: list[dict], db_path=None) -> int:
    """매칭 결과 목록을 저장하고 저장된 행 수를 돌려준다.

    results 항목 형식: {"actor_id", "rank", "total", "scores": {age, genre, style, experience, skill},
                        "reason", "reason_source"}
    """
    rows = [
        (run_id, project_id, r["actor_id"], r["rank"], r["total"],
         r["scores"]["age"], r["scores"]["genre"], r["scores"]["style"],
         r["scores"]["experience"], r["scores"]["skill"],
         r.get("reason", ""), r.get("reason_source", "template"))
        for r in results
    ]
    with get_connection(db_path) as conn:
        conn.executemany(
            """INSERT INTO casting_results
               (run_id, project_id, actor_id, rank, total_score, age_score, genre_score,
                style_score, experience_score, skill_score, reason, reason_source)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )
    return len(rows)


def get_run(run_id: str, db_path=None) -> list[dict]:
    with get_connection(db_path) as conn:
        return rows_to_dicts(conn.execute(
            _RESULT_SELECT + " WHERE r.run_id = ? ORDER BY r.rank", (run_id,)).fetchall())


def list_runs(project_id: int | None = None, limit: int | None = None, db_path=None) -> list[dict]:
    """매칭 실행 단위 요약 (최신순)."""
    sql = """
        SELECT r.run_id, r.project_id, p.title AS project_title, p.role_name,
               MIN(r.matched_at) AS matched_at, COUNT(*) AS result_count,
               MAX(r.total_score) AS best_score,
               (SELECT a.name FROM casting_results r2 JOIN actors a ON a.actor_id = r2.actor_id
                 WHERE r2.run_id = r.run_id ORDER BY r2.rank LIMIT 1) AS top_actor,
               MAX(r.reason_source) AS reason_source
        FROM casting_results r JOIN projects p ON p.project_id = r.project_id
    """
    params: list = []
    if project_id is not None:
        sql += " WHERE r.project_id = ?"
        params.append(project_id)
    sql += " GROUP BY r.run_id ORDER BY MAX(r.match_id) DESC"
    if limit:
        sql += " LIMIT ?"
        params.append(limit)
    with get_connection(db_path) as conn:
        return rows_to_dicts(conn.execute(sql, params).fetchall())


def get_results_by_project(project_id: int, latest_only: bool = True, db_path=None) -> list[dict]:
    """작품별 추천 배우. latest_only면 가장 최근 실행 결과만."""
    if latest_only:
        runs = list_runs(project_id=project_id, limit=1, db_path=db_path)
        return get_run(runs[0]["run_id"], db_path) if runs else []
    with get_connection(db_path) as conn:
        return rows_to_dicts(conn.execute(
            _RESULT_SELECT + " WHERE r.project_id = ? ORDER BY r.match_id DESC",
            (project_id,)).fetchall())


def get_history_by_actor(actor_id: int, db_path=None) -> list[dict]:
    with get_connection(db_path) as conn:
        return rows_to_dicts(conn.execute(
            _RESULT_SELECT + " WHERE r.actor_id = ? ORDER BY r.match_id DESC", (actor_id,)).fetchall())


def recent_results(limit: int = 10, db_path=None) -> list[dict]:
    with get_connection(db_path) as conn:
        return rows_to_dicts(conn.execute(
            _RESULT_SELECT + " ORDER BY r.match_id DESC LIMIT ?", (limit,)).fetchall())


def count_runs(db_path=None) -> int:
    with get_connection(db_path) as conn:
        return conn.execute("SELECT COUNT(DISTINCT run_id) FROM casting_results").fetchone()[0]


def delete_run(run_id: str, db_path=None) -> int:
    with get_connection(db_path) as conn:
        return conn.execute("DELETE FROM casting_results WHERE run_id = ?", (run_id,)).rowcount
