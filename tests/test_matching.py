"""매칭 점수 계산·추천·저장·조회 테스트."""
import pytest

from models import casting as casting_model
from models import project as project_model
from services import ai_service
from services.matching_service import find_top_matches, score_actors
from services.recommendation_service import run_matching, template_reason
from utils import scoring
from utils.helpers import split_tags


# ---------------------------------------------------------------- 단위 점수
def test_weights_sum_to_one():
    assert sum(scoring.WEIGHTS.values()) == pytest.approx(1.0)
    assert scoring.WEIGHTS == {"age": 0.20, "genre": 0.25, "style": 0.30, "experience": 0.15, "skill": 0.10}


def test_age_score():
    assert scoring.age_score(30, 25, 35) == 100
    assert scoring.age_score(37, 25, 35) == pytest.approx(76)
    assert scoring.age_score(10, 25, 35) == 0


def test_genre_score():
    assert scoring.genre_score("스릴러, 범죄", "스릴러") == 100
    assert scoring.genre_score("범죄, 액션", "스릴러") == scoring.RELATED_GENRE_SCORE
    assert scoring.genre_score("코미디, 가족", "스릴러") == 0


def test_experience_score():
    assert scoring.experience_score(10, 5) == 100
    assert scoring.experience_score(2, 4) == 50
    assert scoring.experience_score(0, 0) == 100


def test_tag_matching():
    assert scoring.tags_match("무술", "무술(태권도)")
    assert scoring.tags_match("운전", "운전(1종)")
    assert scoring.tags_match("강렬한 눈빛", "강렬한눈빛")
    assert not scoring.tags_match("영어", "일본어")
    assert scoring.tag_overlap(["승마", "검술"], ["승마", "노래"]) == 0.5
    assert scoring.tag_overlap([], ["승마"]) is None


def test_style_and_skill_score_ranges():
    assert scoring.style_score(1.0, 0.5) == 100
    assert scoring.style_score(0.0, 0.0) == 0
    assert 0 <= scoring.style_score(0.5, 0.1) <= 100
    assert scoring.skill_score(None, 0.0) == 100  # 요구 특기 없음


def test_tfidf_similarity_prefers_relevant_text():
    sims = scoring.text_similarities("냉철하고 카리스마 있는 형사",
                                     ["카리스마, 냉철함, 형사 역할 다수", "밝고 유쾌한 코미디, 노래와 댄스"])
    assert sims[0] > sims[1]
    assert scoring.text_similarities("query", []).size == 0


def test_weighted_total():
    scores = {"age": 100, "genre": 100, "style": 50, "experience": 100, "skill": 0}
    assert scoring.weighted_total(scores) == pytest.approx(20 + 25 + 15 + 15 + 0)


# ---------------------------------------------------------------- 매칭 엔진
def _project(db_path, title):
    return next(p for p in project_model.list_projects(db_path=db_path) if p["title"] == title)


def test_top5_sorted_and_consistent(db_path):
    from models.actor import list_actors

    project = _project(db_path, "그림자 수사대")
    results = find_top_matches(project, list_actors(db_path=db_path))
    assert len(results) == 5
    totals = [r["total"] for r in results]
    assert totals == sorted(totals, reverse=True)
    assert [r["rank"] for r in results] == [1, 2, 3, 4, 5]
    for r in results:
        assert 0 <= r["total"] <= 100
        assert set(r["scores"]) == set(scoring.WEIGHTS)
        assert r["total"] == pytest.approx(scoring.weighted_total(r["scores"]))
        assert r["actor"]["gender"] == "남성"  # 희망 성별 필터
    assert results[0]["actor"]["name"] == "도윤재"  # 조건에 가장 잘 맞도록 설계된 가상 배우


@pytest.mark.parametrize("title, expected", [
    ("우당탕 하숙집", "서지안"),
    ("달빛 궁궐", "민태오"),
    ("아웃라인: 경계의 끝", "백승현"),
])
def test_expected_best_match(db_path, title, expected):
    from models.actor import list_actors

    results = find_top_matches(_project(db_path, title), list_actors(db_path=db_path))
    assert results[0]["actor"]["name"] == expected


def test_gender_free_role_includes_all(db_path):
    from models.actor import list_actors

    actors = list_actors(db_path=db_path)
    project = _project(db_path, "아웃라인: 경계의 끝")
    assert len(score_actors(project, actors)) == len(actors)


def test_no_candidates_returns_empty(db_path):
    project = _project(db_path, "그림자 수사대")
    assert find_top_matches(project, []) == []


# ---------------------------------------------------------------- 추천 이유 / 저장
def test_template_reason_without_api(db_path):
    assert ai_service.is_available() is False
    out = run_matching(_project(db_path, "봄날의 편지")["project_id"], db_path=db_path)
    for r in out["results"]:
        assert r["reason_source"] == "template"
        assert r["actor"]["name"] in r["reason"]


def test_ai_failure_falls_back_to_template(db_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-invalid-test-key")
    monkeypatch.setattr(ai_service, "generate_reason", lambda *a, **k: None)  # API 오류 시뮬레이션
    out = run_matching(_project(db_path, "달빛 궁궐")["project_id"], db_path=db_path)
    assert len(out["results"]) == 5
    assert all(r["reason_source"] == "template" for r in out["results"])


def test_run_matching_saves_and_queries(db_path):
    pid = _project(db_path, "그림자 수사대")["project_id"]
    out = run_matching(pid, db_path=db_path)
    assert out["saved"] == 5

    stored = casting_model.get_run(out["run_id"], db_path)
    assert [s["actor_id"] for s in stored] == [r["actor_id"] for r in out["results"]]
    assert stored[0]["total_score"] == pytest.approx(out["results"][0]["total"])
    assert stored[0]["reason"]

    run_matching(pid, db_path=db_path)  # 두 번째 실행
    assert len(casting_model.list_runs(project_id=pid, db_path=db_path)) == 2
    assert len(casting_model.get_results_by_project(pid, latest_only=True, db_path=db_path)) == 5
    assert len(casting_model.get_results_by_project(pid, latest_only=False, db_path=db_path)) == 10

    top_actor = out["results"][0]["actor_id"]
    history = casting_model.get_history_by_actor(top_actor, db_path)
    assert len(history) == 2 and all(h["project_id"] == pid for h in history)


def test_run_matching_without_save(db_path):
    pid = _project(db_path, "봄날의 편지")["project_id"]
    run_matching(pid, save=False, db_path=db_path)
    assert casting_model.count_runs(db_path) == 0


def test_run_matching_invalid_project(db_path):
    with pytest.raises(ValueError):
        run_matching(99999, db_path=db_path)


def test_template_reason_mentions_weakness():
    project = {"age_min": 20, "age_max": 30, "genre": "사극", "min_experience": 5}
    actor = {"name": "가상", "age": 45, "genres": "코미디", "experience_years": 1}
    scores = {"age": 0, "genre": 0, "style": 30, "experience": 20, "skill": 100}
    reason = template_reason(project, actor, scores, {"matched_styles": [], "matched_skills": []})
    assert "보완" in reason and "나이" in reason


def test_split_tags():
    assert split_tags("a, b / c·a") == ["a", "b", "c"]
    assert split_tags(None) == []
