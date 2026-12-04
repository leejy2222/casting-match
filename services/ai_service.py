"""OpenAI API 연동 (선택 기능).

OPENAI_API_KEY가 없거나 호출이 실패하면 None을 돌려주고, 호출 측은 템플릿 추천 이유로 대체한다.
따라서 API 유무와 관계없이 핵심 매칭 기능은 항상 동작한다.
"""
from __future__ import annotations

import logging
import os

from utils.helpers import load_env
from utils.scoring import SCORE_LABELS

load_env()
logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gpt-4o-mini"
_last_error: str | None = None


def is_available() -> bool:
    if not os.getenv("OPENAI_API_KEY", "").strip():
        return False
    try:
        import openai  # noqa: F401
    except ImportError:
        return False
    return True


def last_error() -> str | None:
    return _last_error


def _build_prompt(project: dict, actor: dict, scores: dict, total: float) -> str:
    score_text = ", ".join(f"{SCORE_LABELS[k]} {v:.0f}점" for k, v in scores.items())
    return f"""당신은 영화·드라마 캐스팅 디렉터입니다. 아래 정보를 바탕으로 이 배우를 추천하는 이유를
한국어 3~4문장으로 작성하세요. 점수 근거를 구체적으로 언급하고, 부족한 점이 있다면 한 문장으로 보완 방안을 제시하세요.

[작품] {project['title']} ({project['genre']}) / 배역: {project['role_name']}
- 희망 조건: {project['age_min']}~{project['age_max']}세, 성별 {project['gender']}, 최소 경력 {project['min_experience']}년
- 요구 연기 스타일: {project['required_style']}
- 요구 특기: {project.get('required_skills') or '없음'}
- 캐릭터 설명: {project.get('character_description') or ''}

[배우] {actor['name']} ({actor['age']}세, {actor['gender']}, 경력 {actor['experience_years']}년)
- 전문 장르: {actor['genres']}
- 연기 스타일: {actor['acting_style']}
- 특기: {actor.get('skills') or '없음'}
- 주요 출연작: {actor.get('filmography') or ''}
- 자기소개: {actor.get('introduction') or ''}

[매칭 점수] 총점 {total:.1f}점 ({score_text})"""


def generate_reason(project: dict, actor: dict, scores: dict, total: float) -> str | None:
    """생성형 AI로 추천 이유를 만든다. 실패하면 None."""
    global _last_error
    if not is_available():
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=20.0, max_retries=1)
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", DEFAULT_MODEL),
            messages=[
                {"role": "system", "content": "당신은 전문 캐스팅 디렉터입니다. 간결하고 근거 중심으로 답합니다."},
                {"role": "user", "content": _build_prompt(project, actor, scores, total)},
            ],
            temperature=0.6,
            max_tokens=350,
        )
        text = (response.choices[0].message.content or "").strip()
        _last_error = None
        return text or None
    except Exception as exc:  # 네트워크·인증·쿼터 등 모든 오류에서 템플릿으로 대체
        _last_error = f"{type(exc).__name__}: {exc}"
        logger.warning("OpenAI 추천 이유 생성 실패, 템플릿으로 대체: %s", _last_error)
        return None
