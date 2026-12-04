"""공통 상수와 유틸리티 함수."""
from __future__ import annotations

import os
import re
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
IMAGE_DIR = BASE_DIR / "assets" / "images"

GENRES = ["드라마", "로맨스", "코미디", "액션", "스릴러", "범죄", "미스터리", "호러",
          "판타지", "SF", "사극", "청춘", "가족", "휴먼", "뮤지컬", "전쟁"]
ACTOR_GENDERS = ["남성", "여성"]
PROJECT_GENDERS = ["무관", "남성", "여성"]
PROJECT_STATUSES = ["모집중", "모집마감", "보류"]

STYLE_SUGGESTIONS = ["카리스마", "냉철함", "강렬한 눈빛", "묵직함", "절제된 감정", "섬세한 감정",
                     "폭발적인 감정", "진정성", "따뜻함", "순수함", "사랑스러움", "밝고 유쾌함",
                     "코믹", "능청스러움", "털털함", "자연스러운 생활연기", "우아함", "신비로움",
                     "다크한", "광기", "지적인", "차분함", "반항적인", "액션 연기"]
SKILL_SUGGESTIONS = ["액션 스턴트", "무술(태권도)", "복싱", "검술", "승마", "사격", "수영",
                     "운전(1종)", "피아노", "바이올린", "기타 연주", "노래", "댄스", "랩", "발레",
                     "영어", "일본어", "중국어", "사투리(경상도)", "사투리(전라도)", "요리",
                     "마술", "수화", "서예", "골프", "스케이트보드"]

_TAG_SPLIT = re.compile(r"[,/·;\n]+")
_ALLOWED_IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def split_tags(text: str | None) -> list[str]:
    """'a, b / c' 같은 문자열을 중복 없는 태그 리스트로 바꾼다."""
    if not text:
        return []
    seen, tags = set(), []
    for part in _TAG_SPLIT.split(str(text)):
        tag = part.strip()
        if tag and tag not in seen:
            seen.add(tag)
            tags.append(tag)
    return tags


def join_tags(tags) -> str:
    if isinstance(tags, str):
        return ", ".join(split_tags(tags))
    return ", ".join(t.strip() for t in tags if t and t.strip())


def load_env() -> None:
    """.env 파일이 있으면 환경변수로 읽어온다 (python-dotenv 미설치 시 무시)."""
    try:
        from dotenv import load_dotenv

        load_dotenv(BASE_DIR / ".env")
    except ImportError:
        pass


def save_uploaded_image(file_name: str, data: bytes) -> str:
    """업로드된 이미지를 assets/images에 저장하고 상대 경로를 돌려준다."""
    ext = Path(file_name).suffix.lower()
    if ext not in _ALLOWED_IMAGE_EXT:
        raise ValueError(f"지원하지 않는 이미지 형식입니다: {ext}")
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    new_name = f"{uuid.uuid4().hex}{ext}"
    (IMAGE_DIR / new_name).write_bytes(data)
    return f"assets/images/{new_name}"


def resolve_image_path(rel_path: str | None) -> Path | None:
    """DB에 저장된 상대 경로를 실제 파일 경로로 바꾼다. 파일이 없으면 None."""
    if not rel_path:
        return None
    path = (BASE_DIR / rel_path).resolve()
    if IMAGE_DIR.resolve() not in path.parents or not path.is_file():
        return None
    return path


def delete_image(rel_path: str | None) -> None:
    path = resolve_image_path(rel_path)
    if path:
        try:
            os.remove(path)
        except OSError:
            pass


def score_grade(score: float) -> str:
    if score >= 85:
        return "S"
    if score >= 70:
        return "A"
    if score >= 55:
        return "B"
    if score >= 40:
        return "C"
    return "D"
