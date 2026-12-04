"""데이터베이스 생성·CRUD·관계(FK) 테스트."""
import sqlite3

import pytest

from database.db import get_connection, init_db
from database.seed_data import ACTORS, PROJECTS
from models import actor as actor_model
from models import casting as casting_model
from models import project as project_model

SAMPLE_ACTOR = dict(name="테스트배우", age=30, gender="여성", height=168, experience_years=5,
                    genres="스릴러, 드라마", acting_style="냉철함, 카리스마", skills="영어, 승마",
                    filmography="영화 '테스트'(2024) 주연", introduction="테스트용 배우입니다.")
SAMPLE_PROJECT = dict(title="테스트 작품", genre="스릴러", role_name="형사", age_min=25, age_max=35,
                      gender="무관", required_style="냉철함, 카리스마", required_skills="영어",
                      character_description="냉철한 형사", min_experience=3, status="모집중")


def test_db_and_tables_created_automatically(tmp_path):
    path = tmp_path / "new.db"
    assert not path.exists()
    assert init_db(path) is True
    assert path.exists()
    with get_connection(path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"actors", "projects", "casting_results"} <= tables
    # 두 번째 실행은 기존 DB를 유지하고 데이터를 중복 삽입하지 않는다
    assert init_db(path) is False
    assert actor_model.count_actors(path) == len(ACTORS)


def test_seed_data_counts(db_path):
    assert actor_model.count_actors(db_path) >= 30
    assert project_model.count_projects(db_path=db_path) >= 5
    assert len(ACTORS) == actor_model.count_actors(db_path)
    assert len(PROJECTS) == project_model.count_projects(db_path=db_path)
    assert all(a["is_virtual"] == 1 for a in actor_model.list_actors(db_path=db_path))


def test_actor_create_and_read(empty_db):
    actor_id = actor_model.create_actor(SAMPLE_ACTOR, empty_db)
    actor = actor_model.get_actor(actor_id, empty_db)
    assert actor["name"] == "테스트배우"
    assert actor["genres"] == "스릴러, 드라마"
    assert actor["is_virtual"] == 0
    assert actor_model.count_actors(empty_db) == 1


def test_actor_search(db_path):
    by_name = actor_model.list_actors(name="도윤", db_path=db_path)
    assert {a["name"] for a in by_name} >= {"도윤재"}
    by_genre = actor_model.list_actors(genres=["사극"], db_path=db_path)
    assert by_genre and all("사극" in a["genres"] for a in by_genre)
    females = actor_model.list_actors(gender="여성", age_range=(20, 30), db_path=db_path)
    assert females and all(a["gender"] == "여성" and 20 <= a["age"] <= 30 for a in females)


def test_actor_update_and_delete(empty_db):
    actor_id = actor_model.create_actor(SAMPLE_ACTOR, empty_db)
    assert actor_model.update_actor(actor_id, {"age": 33, "skills": "영어, 사격"}, empty_db)
    updated = actor_model.get_actor(actor_id, empty_db)
    assert updated["age"] == 33 and updated["skills"] == "영어, 사격"
    assert updated["name"] == "테스트배우"  # 다른 필드는 유지
    assert actor_model.delete_actor(actor_id, empty_db)
    assert actor_model.get_actor(actor_id, empty_db) is None
    assert actor_model.update_actor(9999, {"age": 1}, empty_db) is False


@pytest.mark.parametrize("bad", [{"name": ""}, {"age": 0}, {"gender": "기타"}, {"genres": ""},
                                 {"height": 400}, {"experience_years": -1}])
def test_actor_validation(empty_db, bad):
    with pytest.raises(ValueError):
        actor_model.create_actor({**SAMPLE_ACTOR, **bad}, empty_db)


def test_project_crud(empty_db):
    pid = project_model.create_project(SAMPLE_PROJECT, empty_db)
    project = project_model.get_project(pid, empty_db)
    assert project["title"] == "테스트 작품" and project["status"] == "모집중"
    assert project["created_at"]  # 등록 날짜 자동 기록
    assert project_model.update_project(pid, {"status": "모집마감", "age_max": 40}, empty_db)
    assert project_model.get_project(pid, empty_db)["status"] == "모집마감"
    assert project_model.list_projects(status="모집마감", db_path=empty_db)[0]["project_id"] == pid
    assert project_model.delete_project(pid, empty_db)
    assert project_model.get_project(pid, empty_db) is None


def test_project_validation(empty_db):
    with pytest.raises(ValueError):
        project_model.create_project({**SAMPLE_PROJECT, "age_min": 40, "age_max": 20}, empty_db)
    with pytest.raises(ValueError):
        project_model.create_project({**SAMPLE_PROJECT, "status": "없음"}, empty_db)
    with pytest.raises(ValueError):
        project_model.create_project({**SAMPLE_PROJECT, "required_style": ""}, empty_db)


def _result(actor_id, rank=1):
    return {"actor_id": actor_id, "rank": rank, "total": 80.0, "reason": "테스트",
            "scores": {"age": 100, "genre": 100, "style": 60, "experience": 50, "skill": 70}}


def test_foreign_key_enforced(empty_db):
    pid = project_model.create_project(SAMPLE_PROJECT, empty_db)
    with pytest.raises(sqlite3.IntegrityError):
        casting_model.save_results("run-x", pid, [_result(actor_id=12345)], empty_db)


def test_many_to_many_and_cascade(empty_db):
    a1 = actor_model.create_actor(SAMPLE_ACTOR, empty_db)
    a2 = actor_model.create_actor({**SAMPLE_ACTOR, "name": "두번째"}, empty_db)
    p1 = project_model.create_project(SAMPLE_PROJECT, empty_db)
    p2 = project_model.create_project({**SAMPLE_PROJECT, "title": "두번째 작품"}, empty_db)
    casting_model.save_results("r1", p1, [_result(a1, 1), _result(a2, 2)], empty_db)
    casting_model.save_results("r2", p2, [_result(a1, 1)], empty_db)

    assert len(casting_model.get_history_by_actor(a1, empty_db)) == 2   # 배우 1명 → 작품 여러 개
    assert len(casting_model.get_results_by_project(p1, db_path=empty_db)) == 2  # 작품 1개 → 배우 여러 명

    project_model.delete_project(p1, empty_db)  # 작품 삭제 → 해당 결과 CASCADE 삭제
    assert casting_model.get_run("r1", empty_db) == []
    actor_model.delete_actor(a1, empty_db)      # 배우 삭제 → 해당 결과 CASCADE 삭제
    assert casting_model.get_run("r2", empty_db) == []
    assert casting_model.count_runs(empty_db) == 0
