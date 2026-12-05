"""추천 이유 생성 + 매칭 실행·저장 오케스트레이션."""
from __future__ import annotations

import uuid
from datetime import datetime

from models import actor as actor_model
from models import casting as casting_model
from models import project as project_model
from services import ai_service
from services.matching_service import TOP_N, find_top_matches
from utils.scoring import SCORE_LABELS


def template_reason(project: dict, actor: dict, scores: dict, details: dict) -> str:
    """API 없이 점수와 매칭 근거로 추천 이유를 만든다."""
    name = actor["name"]
    parts: list[str] = []

    age_given = not (project["age_min"] <= 1 and project["age_max"] >= 120)
    genre_given = bool((project.get("genre") or "").strip())

    # 나이
    if not age_given:
        pass
    elif scores["age"] >= 100:
        parts.append(f"{actor['age']}세로 희망 연령대({project['age_min']}~{project['age_max']}세)에 정확히 부합합니다")
    elif scores["age"] >= 50:
        parts.append(f"{actor['age']}세로 희망 연령대({project['age_min']}~{project['age_max']}세)와 근접합니다")

    # 장르
    if not genre_given:
        pass
    elif details.get("genre_exact"):
        parts.append(f"'{project['genre']}' 장르를 전문 분야로 보유하고 있습니다")
    elif scores["genre"] > 0:
        parts.append(f"전문 장르({actor['genres']})가 '{project['genre']}' 장르와 연관성이 높습니다")

    # 스타일
    matched = details.get("matched_styles") or []
    if matched:
        parts.append(f"요구 연기 스타일 중 '{', '.join(matched)}' 성향이 일치합니다")
    elif scores["style"] >= 40:
        parts.append("캐릭터 설명과 배우의 연기 성향 사이 텍스트 유사도가 높게 분석되었습니다")

    # 경력
    req = project.get("min_experience") or 0
    if req and actor["experience_years"] >= req:
        parts.append(f"경력 {actor['experience_years']}년으로 요구 경력({req}년 이상)을 충족합니다")

    # 특기
    skills = details.get("matched_skills") or []
    if skills:
        parts.append(f"배역에 필요한 특기({', '.join(skills)})를 갖추고 있습니다")

    if parts:
        body = " ".join([f"{name} 배우는 {parts[0]}."] +
                        [f"또한 {p}." if i == 0 else f"{p}." for i, p in enumerate(parts[1:])])
    else:
        body = f"{name} 배우는 다른 후보 대비 종합 적합도가 상대적으로 높습니다."

    # 보완점
    weak = [SCORE_LABELS[k] for k, v in scores.items() if v < 50]
    if weak:
        tip = f" 다만 {', '.join(weak)} 항목은 보완이 필요하므로 오디션에서 확인을 권장합니다."
    else:
        tip = " 모든 평가 항목이 기준 이상으로, 우선 오디션 대상으로 추천합니다."
    best = max(scores, key=scores.get)
    return f"{body} 특히 {SCORE_LABELS[best]} 적합도({scores[best]:.0f}점)가 가장 돋보입니다.{tip}"


def generate_reason(project: dict, actor: dict, scores: dict, total: float,
                    details: dict, use_ai: bool = True) -> tuple[str, str]:
    """(추천 이유, 출처 'ai' | 'template')."""
    if use_ai and ai_service.is_available():
        text = ai_service.generate_reason(project, actor, scores, total)
        if text:
            return text, "ai"
    return template_reason(project, actor, scores, details), "template"


def new_run_id() -> str:
    return f"{datetime.now():%Y%m%d%H%M%S}-{uuid.uuid4().hex[:6]}"


def run_matching(project_id: int, top_n: int = TOP_N, use_ai: bool = True,
                 save: bool = True, db_path=None) -> dict:
    """작품에 대해 매칭을 실행하고 (선택적으로) DB에 저장한다.

    Returns:
        {"run_id", "project", "results": [...], "candidate_count", "saved"}
    """
    project = project_model.get_project(project_id, db_path)
    if project is None:
        raise ValueError(f"작품(ID {project_id})을 찾을 수 없습니다.")
    actors = actor_model.list_actors(db_path=db_path)
    results = find_top_matches(project, actors, top_n=top_n)

    for r in results:
        r["reason"], r["reason_source"] = generate_reason(
            project, r["actor"], r["scores"], r["total"], r["details"], use_ai=use_ai)

    run_id = new_run_id()
    saved = casting_model.save_results(run_id, project_id, results, db_path) if (save and results) else 0
    candidates = [a for a in actors if project["gender"] == "무관" or a["gender"] == project["gender"]]
    return {"run_id": run_id, "project": project, "results": results,
            "candidate_count": len(candidates), "saved": saved}
