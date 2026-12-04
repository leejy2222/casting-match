"""AI 배우 매칭 엔진.

작품 조건과 배우 프로필을 비교해 항목별 점수와 가중 합계(100점 만점)를 계산하고 순위를 매긴다.
- 성별: 작품이 특정 성별을 요구하면 해당 성별 배우만 후보로 삼는다 (필수 조건).
- 연기 스타일: 스타일 태그 충족률 + TF-IDF 코사인 유사도 (작품 스타일·캐릭터 설명 ↔ 배우 스타일·소개·필모그래피)
- 특기: 요구 특기 충족률 + TF-IDF 코사인 유사도
"""
from __future__ import annotations

from utils.helpers import split_tags
from utils import scoring

TOP_N = 5


def _candidate_filter(project: dict, actors: list[dict]) -> list[dict]:
    gender = project.get("gender") or "무관"
    if gender == "무관":
        return list(actors)
    return [a for a in actors if a.get("gender") == gender]


def _actor_style_text(actor: dict) -> str:
    return " ".join([actor.get("acting_style") or ""] * 2 +
                    [actor.get("introduction") or "", actor.get("filmography") or ""])


def _project_style_text(project: dict) -> str:
    return " ".join([project.get("required_style") or ""] * 2 +
                    [project.get("character_description") or ""])


def score_actors(project: dict, actors: list[dict]) -> list[dict]:
    """후보 배우 전원의 점수를 계산해 총점 내림차순으로 돌려준다."""
    candidates = _candidate_filter(project, actors)
    if not candidates:
        return []

    style_cos = scoring.text_similarities(
        _project_style_text(project), [_actor_style_text(a) for a in candidates])
    skill_cos = scoring.text_similarities(
        project.get("required_skills") or "", [a.get("skills") or "" for a in candidates])

    required_styles = split_tags(project.get("required_style"))
    required_skills = split_tags(project.get("required_skills"))

    results = []
    for idx, actor in enumerate(candidates):
        actor_styles = split_tags(actor.get("acting_style"))
        actor_skills = split_tags(actor.get("skills"))
        actor_genres = split_tags(actor.get("genres"))

        scores = {
            "age": scoring.age_score(actor["age"], project["age_min"], project["age_max"]),
            "genre": scoring.genre_score(actor.get("genres") or "", project["genre"]),
            "style": scoring.style_score(scoring.tag_overlap(required_styles, actor_styles),
                                         float(style_cos[idx])),
            "experience": scoring.experience_score(actor.get("experience_years") or 0,
                                                   project.get("min_experience") or 0),
            "skill": scoring.skill_score(scoring.tag_overlap(required_skills, actor_skills),
                                         float(skill_cos[idx])),
        }
        results.append({
            "actor_id": actor["actor_id"],
            "actor": actor,
            "scores": scores,
            "total": scoring.weighted_total(scores),
            "details": {
                "matched_styles": scoring.matched_tags(required_styles, actor_styles),
                "missing_styles": [s for s in required_styles
                                   if s not in scoring.matched_tags(required_styles, actor_styles)],
                "matched_skills": scoring.matched_tags(required_skills, actor_skills),
                "genre_exact": any(scoring.tags_match(g, project["genre"]) for g in actor_genres),
                "style_similarity": round(float(style_cos[idx]), 4),
                "skill_similarity": round(float(skill_cos[idx]), 4),
            },
        })

    results.sort(key=lambda r: (-r["total"], -r["scores"]["style"], r["actor_id"]))
    for rank, r in enumerate(results, start=1):
        r["rank"] = rank
    return results


def find_top_matches(project: dict, actors: list[dict], top_n: int = TOP_N) -> list[dict]:
    return score_actors(project, actors)[:top_n]
