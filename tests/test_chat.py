"""챗봇형 추천: 자연어 조건 해석 · 대화 누적 · 추천 테스트."""
import pytest

from services import chat_service as chat
from utils import scoring


@pytest.mark.parametrize("text, expected", [
    ("30대 남자 형사, 카리스마 있고 액션 가능한 스릴러 배우",
     {"age_min": 30, "age_max": 39, "gender": "남성", "genre": "스릴러"}),
    ("20대 초반 여자 주인공, 피아노 칠 수 있는 로맨스", {"age_min": 20, "age_max": 23, "gender": "여성",
                                              "genre": "로맨스", "skills": ["피아노"]}),
    ("세자 역할 25~30살 사극", {"age_min": 25, "age_max": 30, "gender": "남성", "genre": "사극"}),
    ("아역 배우, 공포 영화", {"age_min": 7, "age_max": 13, "genre": "호러"}),
    ("경력 10년 이상, 성별 무관", {"min_experience": 10, "gender": "무관"}),
    ("17살 고등학생", {"age_min": 15, "age_max": 19}),
])
def test_parse_message(text, expected):
    parsed = chat.parse_message(text)
    for key, value in expected.items():
        assert parsed[key] == value, (key, parsed)


def test_parse_styles_and_skills():
    parsed = chat.parse_message("차갑고 카리스마 있는, 승마랑 검술 되는 배우, 전라도 사투리")
    assert {"냉철함", "카리스마"} <= set(parsed["styles"])
    assert {"승마", "검술", "사투리(전라도)"} <= set(parsed["skills"])


def test_action_as_skill_not_genre():
    assert chat.parse_message("액션 가능한 로맨스 주인공")["genre"] == "로맨스"
    assert chat.parse_message("액션 영화 주인공")["genre"] == "액션"


def test_conversation_accumulates_conditions(db_path):
    out1 = chat.chat_turn("30대 남자 형사, 카리스마 있는 스릴러 배우", None, db_path=db_path)
    assert len(out1["results"]) == 5
    assert all(r["actor"]["gender"] == "남성" for r in out1["results"])
    assert out1["results"][0]["actor"]["name"] == "도윤재"

    out2 = chat.chat_turn("여자로 바꿔줘", out1["conditions"], db_path=db_path)
    cond = out2["conditions"]
    assert cond["gender"] == "여성"
    assert cond["genre"] == "스릴러" and cond["age_min"] == 30  # 기존 조건 유지
    assert "카리스마" in cond["styles"]
    assert all(r["actor"]["gender"] == "여성" for r in out2["results"])

    out3 = chat.chat_turn("영어도 가능해야 해", cond, db_path=db_path)
    assert "영어" in out3["conditions"]["skills"]

    out4 = chat.chat_turn("초기화", out3["conditions"], db_path=db_path)
    assert out4["conditions"] == chat.EMPTY_CONDITIONS
    assert out4["results"] == []


def test_unclear_message_asks_for_more(db_path):
    out = chat.chat_turn("안녕하세요", None, db_path=db_path)
    assert out["results"] == [] and "예를 들어" in out["reply"]
    first = chat.chat_turn("40대 남자 배우", None, db_path=db_path)
    keep = chat.chat_turn("음...", first["conditions"], db_path=db_path)
    assert keep["conditions"] == first["conditions"] and keep["results"] == []


def test_results_consistent_with_scoring(db_path):
    out = chat.chat_turn("50대 엄마 역할, 전라도 사투리 쓰는 코믹한 코미디 배우", None, db_path=db_path)
    totals = [r["total"] for r in out["results"]]
    assert totals == sorted(totals, reverse=True)
    for r in out["results"]:
        assert r["total"] == pytest.approx(scoring.weighted_total(r["scores"]))
        assert r["reason"] and r["reason_source"] == "template"
    assert out["results"][0]["actor"]["name"] in {"서지안", "봉서진"}


def test_unspecified_conditions_are_neutral():
    assert scoring.genre_score("코미디", "") == 100
    project = chat.conditions_to_project(dict(chat.EMPTY_CONDITIONS, styles=["코믹"]))
    assert project["age_min"] == 1 and project["age_max"] == 120 and project["genre"] == ""


def test_save_chat_conditions_as_project(db_path):
    from models import project as project_model
    from services.recommendation_service import run_matching

    out = chat.chat_turn("20대 남자 사극 세자, 우아한, 승마 가능", None, db_path=db_path)
    data = chat.conditions_to_project(out["conditions"], title="챗봇 작품", role_name="세자")
    data.pop("project_id")
    pid = project_model.create_project(data, db_path)
    saved = run_matching(pid, db_path=db_path)
    assert saved["saved"] == 5
    assert project_model.get_project(pid, db_path)["required_skills"] == "승마"
