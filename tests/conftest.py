import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from database.db import init_db  # noqa: E402


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    """테스트마다 독립된 임시 DB (가상 초기 데이터 포함)."""
    path = tmp_path / "test_casting.db"
    monkeypatch.setenv("CASTING_DB_PATH", str(path))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    init_db(path)
    return path


@pytest.fixture
def empty_db(tmp_path, monkeypatch):
    path = tmp_path / "empty.db"
    monkeypatch.setenv("CASTING_DB_PATH", str(path))
    init_db(path, seed=False)
    return path
