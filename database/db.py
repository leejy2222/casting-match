"""SQLite 연결 및 초기화 모듈.

- DB 파일 경로: 환경변수 CASTING_DB_PATH 또는 기본값 data/casting_match.db
- 최초 실행 시 schema.sql로 테이블을 만들고, 새 DB라면 가상 초기 데이터를 넣는다.
"""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "casting_match.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_db_path(db_path: str | os.PathLike | None = None) -> Path:
    """사용할 DB 파일 경로를 결정한다 (인자 > 환경변수 > 기본값)."""
    if db_path:
        return Path(db_path)
    env_path = os.getenv("CASTING_DB_PATH")
    return Path(env_path) if env_path else DEFAULT_DB_PATH


@contextmanager
def get_connection(db_path: str | os.PathLike | None = None) -> Iterator[sqlite3.Connection]:
    """외래키가 활성화된 연결을 열고, 블록이 끝나면 커밋(오류 시 롤백) 후 닫는다."""
    path = get_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | os.PathLike | None = None, seed: bool = True) -> bool:
    """테이블을 생성한다. DB 파일이 새로 만들어진 경우에만 초기 데이터를 넣는다.

    Returns:
        새 DB가 생성되었으면 True.
    """
    path = get_db_path(db_path)
    is_new = not path.exists() or path.stat().st_size == 0
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection(path) as conn:
        conn.executescript(schema_sql)
        if is_new and seed:
            from database.seed_data import seed_database

            seed_database(conn)
    return is_new


def reset_db(db_path: str | os.PathLike | None = None, seed: bool = True) -> None:
    """DB 파일을 삭제하고 초기 상태로 다시 만든다."""
    path = get_db_path(db_path)
    if path.exists():
        path.unlink()
    init_db(path, seed=seed)


def rows_to_dicts(rows) -> list[dict]:
    return [dict(r) for r in rows]
