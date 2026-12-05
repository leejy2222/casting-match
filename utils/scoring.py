"""항목별 적합도 점수 계산 (각 0~100점).

가중치: 나이 20% · 장르 25% · 연기 스타일 30% · 경력 15% · 특기 10%
텍스트 비교는 Scikit-learn TF-IDF(문자 n-gram) + 코사인 유사도를 사용한다.
한국어는 띄어쓰기·조사 변형이 많아 형태소 분석기 없이도 잘 동작하도록 char_wb 2~3gram을 쓴다.
"""
from __future__ import annotations

import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from utils.helpers import split_tags

WEIGHTS: dict[str, float] = {
    "age": 0.20,
    "genre": 0.25,
    "style": 0.30,
    "experience": 0.15,
    "skill": 0.10,
}
SCORE_LABELS: dict[str, str] = {
    "age": "나이",
    "genre": "장르",
    "style": "연기 스타일",
    "experience": "경력",
    "skill": "특기",
}

# 장르 간 유사 관계 (완전 일치 100점, 연관 장르 60점)
RELATED_GENRES: dict[str, set[str]] = {
    "드라마": {"휴먼", "가족", "로맨스", "청춘"},
    "로맨스": {"드라마", "청춘", "뮤지컬", "코미디"},
    "코미디": {"가족", "청춘", "로맨스"},
    "액션": {"범죄", "SF", "스릴러", "전쟁"},
    "스릴러": {"범죄", "미스터리", "호러", "액션"},
    "범죄": {"스릴러", "미스터리", "액션"},
    "미스터리": {"스릴러", "범죄", "호러"},
    "호러": {"스릴러", "미스터리", "판타지"},
    "판타지": {"SF", "사극", "호러"},
    "SF": {"판타지", "액션"},
    "사극": {"판타지", "전쟁", "드라마"},
    "청춘": {"로맨스", "코미디", "드라마", "뮤지컬"},
    "가족": {"드라마", "휴먼", "코미디"},
    "휴먼": {"드라마", "가족"},
    "뮤지컬": {"청춘", "로맨스"},
    "전쟁": {"액션", "사극", "드라마"},
}

AGE_PENALTY_PER_YEAR = 12.0     # 희망 연령대에서 1살 벗어날 때마다 감점
RELATED_GENRE_SCORE = 60.0
COSINE_SATURATION = 0.35        # 이 이상의 코사인 유사도는 만점으로 본다


def _normalize(tag: str) -> str:
    """비교용 정규화: 공백 제거, 소문자, 괄호 안 세부 내용 제거 전 원형 유지."""
    return re.sub(r"\s+", "", tag).lower()


def _base(tag: str) -> str:
    """'무술(태권도)' -> '무술', '운전(1종)' -> '운전'."""
    return re.sub(r"\(.*?\)", "", _normalize(tag))


def tags_match(a: str, b: str) -> bool:
    """두 태그가 같은 의미인지 판단 (정확 일치, 괄호 제거 일치, 2자 이상 부분 포함)."""
    na, nb = _normalize(a), _normalize(b)
    if not na or not nb:
        return False
    if na == nb or _base(a) == _base(b):
        return True
    shorter, longer = sorted((_base(a), _base(b)), key=len)
    return len(shorter) >= 2 and shorter in longer


def matched_tags(required: list[str], owned: list[str]) -> list[str]:
    """요구 태그 중 보유 태그와 매칭되는 것들."""
    return [r for r in required if any(tags_match(r, o) for o in owned)]


def tag_overlap(required: list[str], owned: list[str]) -> float | None:
    """요구 태그 충족 비율 (0~1). 요구 태그가 없으면 None."""
    if not required:
        return None
    return len(matched_tags(required, owned)) / len(required)


# ---------------------------------------------------------------- 항목별 점수
def age_score(age: int, age_min: int, age_max: int) -> float:
    if age_min <= age <= age_max:
        return 100.0
    gap = (age_min - age) if age < age_min else (age - age_max)
    return max(0.0, 100.0 - gap * AGE_PENALTY_PER_YEAR)


def genre_score(actor_genres: str, project_genre: str) -> float:
    if not (project_genre or "").strip():  # 장르 조건 없음
        return 100.0
    genres = split_tags(actor_genres)
    if any(tags_match(g, project_genre) for g in genres):
        return 100.0
    related = RELATED_GENRES.get(project_genre.strip(), set())
    if any(g in related for g in genres):
        return RELATED_GENRE_SCORE
    return 0.0


def experience_score(years: int, required_years: int) -> float:
    if required_years <= 0 or years >= required_years:
        return 100.0
    return round(100.0 * max(0, years) / required_years, 1)


def _cos_part(cos: float) -> float:
    return min(1.0, max(0.0, cos) / COSINE_SATURATION)


def style_score(overlap: float | None, cosine: float) -> float:
    """스타일 태그 충족률 60% + 캐릭터 설명과의 TF-IDF 유사도 40%."""
    if overlap is None:
        return round(100.0 * _cos_part(cosine), 1)
    return round(100.0 * (0.6 * overlap + 0.4 * _cos_part(cosine)), 1)


def skill_score(overlap: float | None, cosine: float) -> float:
    """요구 특기 충족률 70% + 특기 텍스트 유사도 30%. 요구 특기가 없으면 만점."""
    if overlap is None:
        return 100.0
    return round(100.0 * (0.7 * overlap + 0.3 * _cos_part(cosine)), 1)


def weighted_total(scores: dict[str, float]) -> float:
    return round(sum(scores[k] * w for k, w in WEIGHTS.items()), 1)


# ---------------------------------------------------------------- TF-IDF
def text_similarities(query: str, documents: list[str]) -> np.ndarray:
    """query와 각 document 사이의 TF-IDF 코사인 유사도 배열."""
    if not documents:
        return np.zeros(0)
    corpus = [d or "" for d in documents] + [query or ""]
    if not any(t.strip() for t in corpus):
        return np.zeros(len(documents))
    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 3), sublinear_tf=True)
    try:
        matrix = vectorizer.fit_transform(corpus)
    except ValueError:  # 어휘가 비어 있는 경우
        return np.zeros(len(documents))
    return cosine_similarity(matrix[-1], matrix[:-1]).ravel()
