"""배우(actors) 테이블 CRUD."""
from __future__ import annotations

from database.db import get_connection, rows_to_dicts
from utils.helpers import ACTOR_GENDERS, join_tags

FIELDS = ["name", "age", "gender", "height", "experience_years", "filmography",
          "genres", "acting_style", "skills", "introduction", "profile_image", "is_virtual"]


def validate_actor(data: dict) -> dict:
    """입력값을 검증·정리해 DB에 넣을 dict를 돌려준다. 잘못된 값이면 ValueError."""
    clean = {k: data.get(k) for k in FIELDS if k in data}
    name = (clean.get("name") or "").strip()
    if not name:
        raise ValueError("이름을 입력하세요.")
    clean["name"] = name
    try:
        clean["age"] = int(clean.get("age"))
    except (TypeError, ValueError):
        raise ValueError("나이는 숫자로 입력하세요.") from None
    if not 1 <= clean["age"] <= 120:
        raise ValueError("나이는 1~120 사이여야 합니다.")
    if clean.get("gender") not in ACTOR_GENDERS:
        raise ValueError("성별을 선택하세요.")
    if clean.get("height") in ("", None):
        clean["height"] = None
    else:
        clean["height"] = float(clean["height"])
        if not 50 <= clean["height"] <= 250:
            raise ValueError("키는 50~250cm 사이여야 합니다.")
    clean["experience_years"] = int(clean.get("experience_years") or 0)
    if clean["experience_years"] < 0:
        raise ValueError("경력은 0년 이상이어야 합니다.")
    for key in ("genres", "acting_style", "skills"):
        if key in clean:
            clean[key] = join_tags(clean[key] or "")
    if not clean.get("genres"):
        raise ValueError("전문 장르를 하나 이상 선택하세요.")
    for key in ("filmography", "introduction"):
        if key in clean:
            clean[key] = (clean[key] or "").strip()
    clean.setdefault("is_virtual", 0)
    return clean


def create_actor(data: dict, db_path=None) -> int:
    clean = validate_actor(data)
    cols = ", ".join(clean)
    marks = ", ".join("?" for _ in clean)
    with get_connection(db_path) as conn:
        cur = conn.execute(f"INSERT INTO actors ({cols}) VALUES ({marks})", list(clean.values()))
        return cur.lastrowid


def get_actor(actor_id: int, db_path=None) -> dict | None:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM actors WHERE actor_id = ?", (actor_id,)).fetchone()
    return dict(row) if row else None


def list_actors(name: str | None = None, genres: list[str] | None = None,
                gender: str | None = None, age_range: tuple[int, int] | None = None,
                db_path=None) -> list[dict]:
    """이름(부분 일치)·장르(하나라도 포함)·성별·나이 범위로 검색한다."""
    sql = "SELECT * FROM actors WHERE 1 = 1"
    params: list = []
    if name and name.strip():
        sql += " AND name LIKE ?"
        params.append(f"%{name.strip()}%")
    if genres:
        sql += " AND (" + " OR ".join("genres LIKE ?" for _ in genres) + ")"
        params.extend(f"%{g}%" for g in genres)
    if gender and gender in ACTOR_GENDERS:
        sql += " AND gender = ?"
        params.append(gender)
    if age_range:
        sql += " AND age BETWEEN ? AND ?"
        params.extend(age_range)
    sql += " ORDER BY actor_id DESC"
    with get_connection(db_path) as conn:
        return rows_to_dicts(conn.execute(sql, params).fetchall())


def update_actor(actor_id: int, data: dict, db_path=None) -> bool:
    current = get_actor(actor_id, db_path)
    if current is None:
        return False
    merged = {k: current[k] for k in FIELDS}
    merged.update({k: v for k, v in data.items() if k in FIELDS})
    clean = validate_actor(merged)
    sets = ", ".join(f"{k} = ?" for k in clean)
    with get_connection(db_path) as conn:
        cur = conn.execute(
            f"UPDATE actors SET {sets}, updated_at = datetime('now','localtime') WHERE actor_id = ?",
            [*clean.values(), actor_id],
        )
        return cur.rowcount > 0


def delete_actor(actor_id: int, db_path=None) -> bool:
    """배우 삭제. 관련 매칭 결과는 FK ON DELETE CASCADE로 함께 삭제된다."""
    with get_connection(db_path) as conn:
        cur = conn.execute("DELETE FROM actors WHERE actor_id = ?", (actor_id,))
        return cur.rowcount > 0


def count_actors(db_path=None) -> int:
    with get_connection(db_path) as conn:
        return conn.execute("SELECT COUNT(*) FROM actors").fetchone()[0]


def genre_distribution(db_path=None) -> dict[str, int]:
    """전문 장르별 배우 수."""
    from utils.helpers import split_tags

    counts: dict[str, int] = {}
    for actor in list_actors(db_path=db_path):
        for g in split_tags(actor["genres"]):
            counts[g] = counts.get(g, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: -kv[1]))
