"""챗봇형 캐스팅 추천.

사용자가 자연어로 입력한 배역 설명을 캐스팅 조건(나이·성별·장르·스타일·특기·경력)으로 해석하고,
기존 매칭 엔진으로 TOP 5 배우를 추천한다. 대화가 이어지면 조건이 누적·갱신된다.

- 기본: 규칙 기반 한국어 파서 (API 불필요)
- 선택: OPENAI_API_KEY가 있으면 생성형 AI로 조건을 추출하고, 실패 시 규칙 기반으로 대체
"""
from __future__ import annotations

import re
from copy import deepcopy

from models import actor as actor_model
from services import ai_service
from services.matching_service import TOP_N, find_top_matches
from services.recommendation_service import template_reason
from utils.helpers import GENRES

EMPTY_CONDITIONS: dict = {
    "genre": None,
    "age_min": None,
    "age_max": None,
    "gender": "무관",
    "styles": [],
    "skills": [],
    "min_experience": 0,
    "description": "",
}

# ---------------------------------------------------------------- 사전
GENRE_SYNONYMS: dict[str, str] = {
    r"멜로|로맨틱|로코|연애|사랑\s*이야기": "로맨스",
    r"공포|귀신|오컬트": "호러",
    r"시트콤|웃긴\s*작품|희극": "코미디",
    r"시대극|궁중|조선|고려|왕실": "사극",
    r"학원물|하이틴|학교\s*배경|성장물": "청춘",
    r"에스에프|공상\s*과학|우주|미래\s*배경": "SF",
    r"추리|수수께끼": "미스터리",
    r"느와르|조폭|마약": "범죄",
    r"서스펜스|심리극": "스릴러",
    r"홈드라마|가족극": "가족",
    r"휴머니즘|감동\s*실화": "휴먼",
}

STYLE_SYNONYMS: dict[str, str] = {
    r"카리스마": "카리스마",
    r"차가|차갑|냉정|냉철|냉혈|시크": "냉철함",
    r"눈빛": "강렬한 눈빛",
    r"묵직|무게감|중후": "묵직함",
    r"절제": "절제된 감정",
    r"섬세|감성적": "섬세한 감정",
    r"폭발|오열|격정": "폭발적인 감정",
    r"진정성|진솔|진심": "진정성",
    r"따뜻|따듯|다정|포근|온화": "따뜻함",
    r"순수|청순|맑은": "순수함",
    r"사랑스|귀여|귀엽|애교": "사랑스러움",
    r"밝은|밝고|밝게|유쾌|명랑|발랄|에너지|활발": "밝고 유쾌함",
    r"코믹|웃긴|유머|웃음": "코믹",
    r"능청": "능청스러움",
    r"털털|소탈|시원시원": "털털함",
    r"자연스러운|생활\s*연기|현실적인": "자연스러운 생활연기",
    r"우아|기품|품위|고상": "우아함",
    r"신비|몽환|미스터리한|묘한": "신비로움",
    r"어두|어둡|다크|음울": "다크한",
    r"광기|미친|사이코|섬뜩": "광기",
    r"지적|똑똑|엘리트|브레인": "지적인",
    r"차분|침착|조용": "차분함",
    r"반항|거친|거칠|날티|불량|야성": "반항적인",
    r"액션": "액션 연기",
}

SKILL_SYNONYMS: dict[str, str] = {
    r"스턴트|와이어": "액션 스턴트",
    r"무술|태권도|격투|합기도|주짓수": "무술",
    r"복싱|권투": "복싱",
    r"검술|칼싸움|펜싱": "검술",
    r"승마|말\s*타": "승마",
    r"사격|총기|총을": "사격",
    r"수영|잠수": "수영",
    r"운전|카체이싱|드라이빙": "운전",
    r"피아노": "피아노",
    r"바이올린": "바이올린",
    r"기타\s*연주|기타를|통기타": "기타 연주",
    r"노래|가창|보컬|가수": "노래",
    r"댄스|춤|안무": "댄스",
    r"랩|래퍼": "랩",
    r"발레": "발레",
    r"영어": "영어",
    r"일본어": "일본어",
    r"중국어": "중국어",
    r"경상도|부산\s*사투리|대구\s*사투리": "사투리(경상도)",
    r"전라도|광주\s*사투리": "사투리(전라도)",
    r"요리|셰프": "요리",
    r"마술": "마술",
    r"수화": "수화",
    r"서예": "서예",
    r"골프": "골프",
    r"스케이트보드|보드\s*타": "스케이트보드",
}

MALE_PATTERN = re.compile(r"남자|남성|남배우|남주|남자\s*주인공|아빠|아버지|할아버지|소년|왕자|세자|청년|아들|오빠|형님|삼촌")
FEMALE_PATTERN = re.compile(r"여자|여성|여배우|여주|여자\s*주인공|엄마|어머니|할머니|소녀|공주|딸|언니|누나|이모|아가씨")
ANY_GENDER_PATTERN = re.compile(r"성별\s*(무관|상관\s*없|상관없)|남녀\s*무관|남녀\s*상관")
RESET_PATTERN = re.compile(r"^\s*(초기화|처음부터|리셋|새로\s*시작|조건\s*초기화)")

AGE_KEYWORDS: list[tuple[str, tuple[int, int]]] = [
    (r"아역|어린이|꼬마|초등학생", (7, 13)),
    (r"중학생", (13, 16)),
    (r"고등학생|고딩|청소년", (15, 19)),
    (r"대학생|새내기", (19, 25)),
    (r"중년", (45, 59)),
    (r"노년|노인|할머니|할아버지|어르신", (60, 80)),
]

_BOUND_SUFFIX = {"초반": (0, 3), "중반": (3, 6), "후반": (6, 9)}


# ---------------------------------------------------------------- 파서
def _parse_age(text: str) -> tuple[int, int] | None:
    m = re.search(r"(\d{1,2})\s*(?:세|살)?\s*[~\-–에서부터]+\s*(\d{1,2})\s*(?:세|살)", text)
    if m:
        lo, hi = sorted((int(m.group(1)), int(m.group(2))))
        return lo, hi
    decades = re.findall(r"(\d)0\s*대\s*(초반|중반|후반)?", text)
    if decades:
        ranges = []
        for d, part in decades:
            base = int(d) * 10
            off = _BOUND_SUFFIX.get(part, (0, 9))
            ranges.append((base + off[0], base + off[1]))
        return min(r[0] for r in ranges), max(r[1] for r in ranges)
    m = re.search(r"(\d{1,2})\s*(?:세|살)", text)
    if m:
        age = int(m.group(1))
        return max(1, age - 2), age + 2
    for pattern, rng in AGE_KEYWORDS:
        if re.search(pattern, text):
            return rng
    return None


_SKILL_CONTEXT = r"\s*(가능|연기|씬|장면|되는|잘|신|을|를|도)"


def _parse_genre(text: str) -> str | None:
    """장르 단어를 찾는다. '액션 가능한'처럼 기술을 뜻하는 경우와 포괄적인 '드라마'는 후순위."""
    found: list[str] = []
    for g in GENRES:
        for m in re.finditer(re.escape(g), text, flags=re.IGNORECASE):
            if g == "액션" and re.match(_SKILL_CONTEXT, text[m.end():]):
                continue
            found.append(g)
            break
    specific = [g for g in found if g != "드라마"]
    if specific:
        return specific[0]
    for pattern, genre in GENRE_SYNONYMS.items():
        if re.search(pattern, text):
            return genre
    return found[0] if found else None


def _parse_tags(text: str, synonyms: dict[str, str]) -> list[str]:
    found: list[str] = []
    for pattern, tag in synonyms.items():
        if re.search(pattern, text) and tag not in found:
            found.append(tag)
    return found


def _parse_gender(text: str) -> str | None:
    if ANY_GENDER_PATTERN.search(text):
        return "무관"
    male, female = bool(MALE_PATTERN.search(text)), bool(FEMALE_PATTERN.search(text))
    if male and not female:
        return "남성"
    if female and not male:
        return "여성"
    return None


def _parse_experience(text: str) -> int | None:
    m = re.search(r"경력\s*(\d{1,2})\s*년", text) or re.search(r"(\d{1,2})\s*년\s*(?:이상|차)", text)
    if m:
        return int(m.group(1))
    if re.search(r"베테랑|중견|연기\s*잘", text):
        return 10
    if re.search(r"신인|경력\s*무관|경력\s*상관", text):
        return 0
    return None


def parse_message(text: str) -> dict:
    """한 문장에서 찾은 조건만 담은 dict (못 찾은 항목은 키가 없다)."""
    parsed: dict = {}
    if RESET_PATTERN.search(text):
        parsed["reset"] = True
    age = _parse_age(text)
    if age:
        parsed["age_min"], parsed["age_max"] = age
    gender = _parse_gender(text)
    if gender:
        parsed["gender"] = gender
    genre = _parse_genre(text)
    if genre:
        parsed["genre"] = genre
    styles = _parse_tags(text, STYLE_SYNONYMS)
    if styles:
        parsed["styles"] = styles
    skills = _parse_tags(text, SKILL_SYNONYMS)
    if skills:
        parsed["skills"] = skills
    exp = _parse_experience(text)
    if exp is not None:
        parsed["min_experience"] = exp
    return parsed


def _parse_with_ai(text: str) -> dict | None:
    """생성형 AI로 조건 추출 (선택). 결과를 규칙 기반과 같은 형식으로 정리한다."""
    data = ai_service.extract_conditions(text, GENRES)
    if not data:
        return None
    parsed: dict = {}
    if data.get("genre") in GENRES:
        parsed["genre"] = data["genre"]
    if data.get("gender") in ("남성", "여성", "무관"):
        parsed["gender"] = data["gender"]
    try:
        if data.get("age_min") and data.get("age_max"):
            lo, hi = sorted((int(data["age_min"]), int(data["age_max"])))
            parsed["age_min"], parsed["age_max"] = max(1, lo), min(120, hi)
        if data.get("min_experience") is not None:
            parsed["min_experience"] = max(0, int(data["min_experience"]))
    except (TypeError, ValueError):
        pass
    for key in ("styles", "skills"):
        if isinstance(data.get(key), list):
            parsed[key] = [str(t).strip() for t in data[key] if str(t).strip()]
    return parsed


def merge_conditions(current: dict, parsed: dict, text: str) -> dict:
    """기존 조건에 새 조건을 반영한다. 스타일·특기는 누적, 나머지는 덮어쓴다."""
    base = deepcopy(EMPTY_CONDITIONS) if parsed.get("reset") else deepcopy(current)
    for key in ("genre", "age_min", "age_max", "gender", "min_experience"):
        if key in parsed:
            base[key] = parsed[key]
    for key in ("styles", "skills"):
        for tag in parsed.get(key, []):
            if tag not in base[key]:
                base[key].append(tag)
    cleaned = RESET_PATTERN.sub("", text).strip()
    if cleaned:
        base["description"] = (base["description"] + " " + cleaned).strip()[-600:]
    return base


def has_enough_conditions(cond: dict) -> bool:
    return any([cond["genre"], cond["age_min"], cond["gender"] != "무관", cond["styles"],
                cond["skills"], cond["min_experience"]])


def conditions_to_project(cond: dict, title: str = "챗봇 요청 배역", role_name: str = "요청 배역") -> dict:
    """매칭 엔진이 사용하는 project dict 형식으로 변환."""
    return {
        "project_id": None,
        "title": title,
        "role_name": role_name,
        "genre": cond["genre"] or "",
        "production_company": "",
        "age_min": cond["age_min"] or 1,
        "age_max": cond["age_max"] or 120,
        "gender": cond["gender"],
        "required_style": ", ".join(cond["styles"]),
        "required_skills": ", ".join(cond["skills"]),
        "character_description": cond["description"],
        "min_experience": cond["min_experience"] or 0,
        "status": "모집중",
    }


def describe_conditions(cond: dict) -> list[tuple[str, str]]:
    age = f"{cond['age_min']}~{cond['age_max']}세" if cond["age_min"] else "무관"
    return [
        ("나이", age),
        ("성별", cond["gender"]),
        ("장르", cond["genre"] or "무관"),
        ("연기 스타일", ", ".join(cond["styles"]) or "-"),
        ("특기", ", ".join(cond["skills"]) or "-"),
        ("최소 경력", f"{cond['min_experience']}년" if cond["min_experience"] else "무관"),
    ]


def _changes_text(parsed: dict) -> str:
    labels = []
    if "age_min" in parsed:
        labels.append(f"나이 {parsed['age_min']}~{parsed['age_max']}세")
    if "gender" in parsed:
        labels.append(f"성별 {parsed['gender']}")
    if "genre" in parsed:
        labels.append(f"장르 {parsed['genre']}")
    if parsed.get("styles"):
        labels.append("스타일 " + ", ".join(parsed["styles"]))
    if parsed.get("skills"):
        labels.append("특기 " + ", ".join(parsed["skills"]))
    if "min_experience" in parsed:
        labels.append(f"경력 {parsed['min_experience']}년 이상")
    return " · ".join(labels)


HELP_TEXT = ("어떤 배역을 찾고 계신지 조금 더 알려주세요. 예를 들어 이렇게 말씀해 주시면 됩니다.\n\n"
             "- \"30대 남자 형사, 카리스마 있고 액션 가능한 스릴러 배우\"\n"
             "- \"20대 초반 여자 주인공, 순수하고 섬세한 감정 연기, 피아노 칠 수 있는 로맨스\"\n"
             "- \"50대 엄마 역할인데 전라도 사투리 쓰는 코믹한 배우\"")


def chat_turn(message: str, conditions: dict | None, use_ai: bool = False,
              top_n: int = TOP_N, db_path=None) -> dict:
    """대화 한 턴을 처리한다.

    Returns:
        {"conditions", "reply", "results", "parsed", "parser"}
    """
    current = deepcopy(conditions) if conditions else deepcopy(EMPTY_CONDITIONS)
    parsed, parser = None, "rule"
    if use_ai and ai_service.is_available():
        parsed = _parse_with_ai(message)
        if parsed is not None:
            parser = "ai"
            if RESET_PATTERN.search(message):
                parsed["reset"] = True
    if parsed is None:
        parsed = parse_message(message)

    if not parsed and has_enough_conditions(current):
        return {"conditions": current, "results": [], "parsed": parsed, "parser": parser,
                "reply": "새로운 조건을 찾지 못해 기존 조건을 그대로 유지했어요. 나이·성별·장르·연기 스타일·특기·경력 중 "
                         "바꾸고 싶은 내용을 말씀해 주세요. (예: \"40대로 바꿔줘\", \"영어 가능한 배우\", \"초기화\")"}

    new_cond = merge_conditions(current, parsed, message)
    if parsed.get("reset") and len(parsed) == 1:
        return {"conditions": deepcopy(EMPTY_CONDITIONS), "results": [], "parsed": parsed, "parser": parser,
                "reply": "조건을 초기화했습니다. 새로 찾으실 배역을 설명해 주세요."}
    if not has_enough_conditions(new_cond):
        return {"conditions": new_cond, "results": [], "parsed": parsed, "parser": parser, "reply": HELP_TEXT}

    project = conditions_to_project(new_cond)
    results = find_top_matches(project, actor_model.list_actors(db_path=db_path), top_n=top_n)
    for r in results:
        r["reason"] = template_reason(project, r["actor"], r["scores"], r["details"])
        r["reason_source"] = "template"

    changes = _changes_text(parsed)
    if not results:
        reply = "말씀하신 조건에 맞는 후보 배우가 없습니다. 성별이나 나이 조건을 완화해 보세요."
    else:
        head = f"**{changes}** 조건을 반영했어요. " if changes else "말씀하신 내용을 반영했어요. "
        best = results[0]
        reply = (head + f"가장 잘 맞는 배우는 **{best['actor']['name']}**"
                 f"({best['actor']['age']}세, 적합도 {best['total']:.1f}점)입니다. "
                 f"TOP {len(results)} 추천 결과를 확인해 보세요.\n\n"
                 "조건을 바꾸고 싶으면 이어서 말씀해 주세요. (예: \"여자로 바꿔줘\", \"20대 후반으로\", \"승마도 가능해야 해\", \"초기화\")")
    return {"conditions": new_cond, "results": results, "parsed": parsed, "parser": parser, "reply": reply}
