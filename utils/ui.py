"""Streamlit 공통 UI: 페이지 설정, 스타일, 카드 컴포넌트."""
from __future__ import annotations

import base64
import hashlib
import html
import mimetypes

import streamlit as st

from database.db import init_db
from database.seed_data import VIRTUAL_NOTICE
from utils.helpers import resolve_image_path, score_grade, split_tags
from utils.scoring import SCORE_LABELS, WEIGHTS

# ---------------------------------------------------------------- 테마 (연회색 뉴모피즘 · 검정 버튼 · 레드 포인트)
INK = "#111111"
BRAND = "#111111"
ACCENT = "#C94C4C"
SCORE_COLORS = {          # 차트용 그레이 단계 (진한 → 연한)
    "age": "#111111",
    "genre": "#3A3A3A",
    "style": "#6B6B6B",
    "experience": "#9C9C9C",
    "skill": "#C9C9C9",
}
STATUS_COLORS = {"모집중": "#C94C4C", "모집마감": "#9A9A9A", "보류": "#4A4A4A"}
FONT_FAMILY = "'NanumSquareRound', 'Nanum Square Round', 'Gowun Dodum', 'Malgun Gothic', sans-serif"

_CSS = """
<style>
@import url('https://cdn.jsdelivr.net/gh/innks/NanumSquareRound@master/nanumsquareround.min.css');
@import url('https://fonts.googleapis.com/css2?family=Gowun+Dodum&display=swap');

:root {
    --bg: #F5F5F5;
    --card: linear-gradient(145deg, #FAFAFA 0%, #F0F0F0 100%);
    /* 입체감 (참고 이미지): 오른쪽 아래로 넓게 번지는 그림자 + 왼쪽 위 하얀 빛 */
    --neu: 14px 18px 38px rgba(0,0,0,.07), -10px -10px 26px rgba(255,255,255,.95);
    --neu-hover: 18px 24px 46px rgba(0,0,0,.10), -10px -10px 26px rgba(255,255,255,.95);
    --neu-sm: 4px 6px 12px rgba(0,0,0,.08), -3px -3px 9px rgba(255,255,255,.95);
    --neu-xs: 2px 3px 6px rgba(0,0,0,.10), -2px -2px 5px rgba(255,255,255,.9);
    --neu-inset: inset 3px 3px 8px rgba(0,0,0,.07), inset -3px -3px 8px rgba(255,255,255,.95);
    --pill-dark: linear-gradient(180deg, #2B2B2B 0%, #0E0E0E 100%);
    --pill-dark-shadow: 0 10px 20px -8px rgba(0,0,0,.50), inset 0 1px 0 rgba(255,255,255,.14);
    --red: #C94C4C;
}

/* ---------- 둥근 폰트 ---------- */
html, body, .stApp, .stMarkdown, p, span, div, label, li, td, th, h1, h2, h3, h4, h5, h6,
button, input, textarea, select, [data-baseweb] {
    font-family: 'NanumSquareRound', 'Nanum Square Round', 'Gowun Dodum', 'Malgun Gothic', sans-serif !important;
    letter-spacing: -0.035em;   /* 글자 가로 간격을 살짝 좁혀 더 슬림하게 */
}
.stApp { background: var(--bg); color: #1A1A1A; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stIconMaterial"], .material-symbols-rounded { font-family: 'Material Symbols Rounded' !important; }
code, pre { font-family: 'Source Code Pro', monospace !important; }
.block-container { padding-top: 2rem; max-width: 1280px; }

/* ---------- 사이드바 ---------- */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #F8F8F8 0%, #EDEDED 100%); border-right: none;
                            box-shadow: 10px 0 30px rgba(0,0,0,.05); }
[data-testid="stSidebar"] * { color: #3A3A3A !important; }
[data-testid="stSidebarNav"] a { border-radius: 999px; margin: 6px 0; padding-left: 1rem;
                                 transition: background .15s, box-shadow .15s; }
[data-testid="stSidebarNav"] a:hover { background: var(--card); box-shadow: var(--neu-xs); }
[data-testid="stSidebarNav"] a[aria-current="page"] { background: var(--pill-dark); box-shadow: var(--pill-dark-shadow); }
[data-testid="stSidebarNav"] a[aria-current="page"] * { color: #FFFFFF !important; }
[data-testid="stSidebarNav"] a span { font-weight: 800; }

/* 사이드바 열기/닫기 아이콘: << >> 대신 ☰ (가로 막대 3개), 항상 표시 */
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapseButton"] * { visibility: visible !important; }
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"],
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] { font-size: 0 !important; line-height: 0; }
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"]::before,
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::before {
    content: "menu"; font-family: "Material Symbols Rounded"; font-size: 1.75rem; line-height: 1;
    font-feature-settings: "liga"; -webkit-font-feature-settings: "liga"; display: inline-block; }
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::before { color: #111111; }

/* ---------- 히어로 ---------- */
.cm-hero { background: var(--card); border-radius: 36px; padding: 2.3rem 2.6rem; margin-bottom: 1.8rem;
           box-shadow: var(--neu); }
.cm-hero .eyebrow { letter-spacing: .22em; font-size: .75rem; font-weight: 800; color: var(--red); }
.cm-hero h1 { color: #111111; font-size: 2.1rem; font-weight: 800; margin: .35rem 0 .5rem; padding: 0; }
.cm-hero p { color: #9A9A9A; font-size: 1rem; font-weight: 700; margin: 0; line-height: 1.7; }

/* ---------- 카드 공통 (입체) ---------- */
.cm-metric, .cm-card, .cm-rank, .cm-chatres, .cm-cond, [class*="st-key-card_"] {
    background: var(--card) !important; border: none !important; box-shadow: var(--neu) !important;
    transition: box-shadow .2s ease, transform .2s ease;
}
.cm-card:hover, .cm-rank:hover, .cm-chatres:hover, .cm-metric:hover { box-shadow: var(--neu-hover) !important; transform: translateY(-2px); }
[class*="st-key-card_"] { border-radius: 30px !important; padding: 1.3rem 1.4rem !important; }

.cm-metric { border-radius: 28px; padding: 1.3rem 1.5rem; margin-bottom: .6rem; }
.cm-metric .label { color: #9A9A9A; font-size: .82rem; font-weight: 800; }
.cm-metric .value { color: #111111; font-size: 1.9rem; font-weight: 800; line-height: 1.2; margin-top: .25rem; }
.cm-metric .sub { color: #B0B0B0; font-size: .78rem; font-weight: 700; }

.cm-card { border-radius: 30px; padding: 1.4rem 1.5rem; height: calc(100% - 1.1rem); margin-bottom: 1.1rem; }
.cm-card .name { font-weight: 800; font-size: 1.12rem; color: #111111; }
.cm-card .meta { color: #ABABAB; font-size: .85rem; font-weight: 700; margin-top: .15rem; }
.cm-card .desc { color: #6A6A6A; font-size: .86rem; margin-top: .6rem; line-height: 1.6; }
.cm-row { display: flex; gap: .9rem; align-items: center; }

/* ---------- 태그 (장르·특기·상태 등, 입체) ---------- */
.cm-chip { display: inline-block; vertical-align: middle; padding: .22rem .72rem; margin: .2rem .3rem .2rem 0; border-radius: 999px;
           font-size: .75rem; font-weight: 800; background: linear-gradient(180deg, #EFEFEF, #E2E2E2);
           color: #4A4A4A; border: none; box-shadow: var(--neu-xs), inset 0 1px 0 rgba(255,255,255,.8); }
.cm-chip.amber { background: linear-gradient(180deg, #D65A5A, #B94141); color: #FFFFFF;
                 box-shadow: 0 4px 10px -3px rgba(201,76,76,.55), inset 0 1px 0 rgba(255,255,255,.25); }
.cm-chip.green { background: linear-gradient(180deg, #F7F7F7, #E9E9E9); color: #3A3A3A; }
.cm-chip.gray { background: #ECECEC; color: #6A6A6A; }
/* 연기 스타일 키워드: 금속(쇠) 느낌의 은회색 + 주기적으로 스치는 광택 */
.cm-chip.metal {
    position: relative; overflow: hidden; color: #2B2D33;
    background: linear-gradient(180deg, #FDFDFE 0%, #E4E6EB 38%, #C7CAD2 52%, #DADCE2 70%, #F2F3F6 100%);
    box-shadow: inset 0 1px 0 rgba(255,255,255,.95), inset 0 -1px 0 rgba(60,64,75,.15),
                2px 3px 7px rgba(0,0,0,.14), -2px -2px 5px rgba(255,255,255,.9);
    text-shadow: 0 1px 0 rgba(255,255,255,.7);
}
.cm-chip.metal::after {
    content: ""; position: absolute; top: -20%; bottom: -20%; left: -60%; width: 40%;
    background: linear-gradient(105deg, rgba(255,255,255,0) 0%, rgba(255,255,255,.85) 50%, rgba(255,255,255,0) 100%);
    transform: skewX(-20deg); animation: cm-sheen 4.5s ease-in-out infinite; pointer-events: none;
}
@keyframes cm-sheen { 0%, 70% { left: -60%; } 100% { left: 130%; } }
.cm-badge { display: inline-block; padding: .24rem .78rem; border-radius: 999px; font-size: .75rem;
            font-weight: 800; color: #fff; box-shadow: 0 4px 10px -3px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.25); }

.cm-avatar { border-radius: 50%; display: flex; align-items: center; justify-content: center;
             color: #fff; font-weight: 800; flex-shrink: 0; object-fit: cover;
             box-shadow: 4px 6px 14px rgba(0,0,0,.18), -3px -3px 8px rgba(255,255,255,.9); }

.cm-rank { border-radius: 32px; padding: 1.4rem 1.6rem; margin-bottom: 1rem; }
.cm-rank .no { font-size: 1.6rem; font-weight: 800; color: #CFCFCF; width: 2.4rem; text-align: center; }
.cm-rank.top .no { color: var(--red); }
.cm-total { font-size: 2.1rem; font-weight: 800; color: #111111; line-height: 1; }
.cm-grade { font-size: .75rem; font-weight: 800; color: #FFFFFF; background: var(--pill-dark); border-radius: 999px;
            padding: .14rem .5rem; margin-left: .35rem; vertical-align: middle; box-shadow: var(--pill-dark-shadow); }

.cm-bar { margin: .35rem 0; }
.cm-bar .top { display: flex; justify-content: space-between; font-size: .78rem; font-weight: 700; color: #6A6A6A; }
.cm-bar .track { background: #E9E9E9; border-radius: 999px; height: 9px; overflow: hidden; margin-top: .18rem;
                 box-shadow: inset 2px 2px 4px rgba(0,0,0,.08), inset -2px -2px 4px rgba(255,255,255,.9); }
.cm-bar .fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #111111, #4A4A4A 70%, #8A8A8A); }

.cm-reason { background: #F0F0F0; border-radius: 20px; padding: .95rem 1.1rem; color: #3A3A3A; font-size: .9rem;
             line-height: 1.7; box-shadow: var(--neu-inset); }
.cm-section { font-size: 1.2rem; font-weight: 800; color: #111111; margin: 1.6rem 0 .8rem; }
.cm-notice { background: var(--card); color: #8A8A8A; font-weight: 700; border-radius: 999px; padding: .6rem 1.2rem;
             font-size: .8rem; margin-bottom: 1.4rem; box-shadow: var(--neu-sm); }
.cm-kv { display: grid; grid-template-columns: 110px 1fr; gap: .4rem .8rem; font-size: .88rem; }
.cm-kv .k { color: #A5A5A5; font-weight: 800; }
.cm-kv .v { color: #1A1A1A; }
.cm-chatres { border-radius: 24px; padding: .7rem 1rem; margin: .6rem 0; }
.cm-cond { border-radius: 24px; padding: 1rem 1.1rem; }

/* ---------- 버튼 (참고 이미지: 검정 알약 버튼) ---------- */
div.stButton > button, div.stFormSubmitButton > button, [data-testid="stPageLink"] a {
    border-radius: 999px; border: none; background: var(--card); color: #111111; box-shadow: var(--neu-sm);
    transition: transform .15s ease, box-shadow .15s ease;
}
div.stButton > button p, div.stFormSubmitButton > button p, [data-testid="stPageLink"] a p { font-weight: 800; }
div.stButton > button:hover, div.stFormSubmitButton > button:hover, [data-testid="stPageLink"] a:hover {
    transform: translateY(-1px); color: #111111; border: none;
    box-shadow: 6px 9px 18px rgba(0,0,0,.11), -4px -4px 10px rgba(255,255,255,.95);
}
div.stButton > button:active, div.stFormSubmitButton > button:active { transform: translateY(0); box-shadow: var(--neu-inset); }
div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primaryFormSubmit"] {
    background: var(--pill-dark); color: #FFFFFF; border: none; box-shadow: var(--pill-dark-shadow);
}
div.stButton > button[kind="primary"] *, div.stFormSubmitButton > button[kind="primaryFormSubmit"] * { color: #FFFFFF !important; }
div.stButton > button[kind="primary"]:hover, div.stFormSubmitButton > button[kind="primaryFormSubmit"]:hover {
    color: #FFFFFF; box-shadow: 0 14px 26px -8px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.16);
}
div.stButton > button[kind="tertiary"] {
    color: #111111; font-size: 1.15rem; padding: .2rem .5rem; min-height: 0; border-radius: 999px;
    background: var(--card); box-shadow: var(--neu-xs);
}

/* ---------- 입력칸 (오목한 입체) ---------- */
[data-testid="stWidgetLabel"] p { font-weight: 800 !important; color: #8A8A8A !important; font-size: .86rem !important; }
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div, [data-testid="stNumberInputContainer"] {
    border-radius: 18px !important; background: #EFEFEF !important; border: none !important;
    box-shadow: var(--neu-inset) !important; transition: box-shadow .15s ease;
}
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea, [data-baseweb="select"] input,
[data-baseweb="base-input"] { background: transparent !important; }
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within, [data-baseweb="select"] > div:focus-within,
[data-testid="stNumberInputContainer"]:focus-within { box-shadow: var(--neu-inset), 0 0 0 2px rgba(17,17,17,.18) !important; }
[data-testid="stNumberInputContainer"] [data-baseweb="input"] { box-shadow: none !important; background: transparent !important; }
[data-testid="stTextInputRootElement"], [data-testid="stTextAreaRootElement"] {
    border: none !important; border-radius: 18px !important; background: #EFEFEF !important; box-shadow: var(--neu-inset) !important; }
[data-testid="stTextInputRootElement"] [data-baseweb="input"], [data-testid="stTextAreaRootElement"] [data-baseweb="textarea"] {
    box-shadow: none !important; background: transparent !important; }
[data-baseweb="select"] div { border-color: transparent !important; }
[data-testid="stSelectbox"] [role="group"], [data-testid="stMultiSelect"] [role="group"] {
    border: none !important; border-radius: 18px !important; background: #EFEFEF !important;
    box-shadow: var(--neu-inset) !important; }
[data-testid="stSelectbox"] [role="group"]:focus-within, [data-testid="stMultiSelect"] [role="group"]:focus-within {
    box-shadow: var(--neu-inset), 0 0 0 2px rgba(17,17,17,.18) !important; }
[data-testid="stFileUploaderDropzone"] { background: #EFEFEF !important; border: none !important; border-radius: 20px !important;
                                         box-shadow: var(--neu-inset) !important; }

/* ---------- 탭 (입체 알약) ---------- */
[data-testid="stTabs"] [role="tablist"] {
    gap: .8rem; padding: .5rem .3rem 1rem .3rem; border: none !important; background: transparent;
    width: fit-content; max-width: 100%; overflow: visible;
}
[data-testid="stTabs"] [role="tablist"]::after, [data-testid="stTabs"] [role="tablist"]::before { display: none !important; }
[data-testid="stTab"] > div:not([data-testid]) { display: none !important; }   /* 기본 밑줄 제거 */
[data-testid="stTab"] {
    border-radius: 999px; padding: .62rem 1.4rem !important; cursor: pointer;
    background: var(--card); border: none; box-shadow: var(--neu-sm); transition: transform .15s ease, box-shadow .15s ease;
}
[data-testid="stTab"]:hover { transform: translateY(-1px); box-shadow: 6px 9px 18px rgba(0,0,0,.11), -4px -4px 10px rgba(255,255,255,.95); }
[data-testid="stTab"] p { font-weight: 800 !important; color: #6A6A6A !important; margin: 0; }
[data-testid="stTab"][aria-selected="true"] { background: var(--pill-dark); box-shadow: var(--pill-dark-shadow); }
[data-testid="stTab"][aria-selected="true"] p { color: #FFFFFF !important; }

/* ---------- 알림 박스 ---------- */
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]),
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {
    background: var(--card) !important; border: none; border-radius: 24px; box-shadow: var(--neu-sm);
}
[data-testid="stAlertContentInfo"] *, [data-testid="stAlertContentSuccess"] * { color: #3A3A3A !important; font-weight: 700; }

/* ---------- 기타 요소 (입체) ---------- */
[data-testid="stExpander"] details { border-radius: 24px !important; border: none !important; background: var(--card);
                                     box-shadow: var(--neu-sm); }
[data-testid="stForm"] { border-radius: 32px !important; padding: 1.5rem 1.6rem !important; border: none !important;
                         background: var(--card) !important; box-shadow: var(--neu) !important; }
[data-testid="stChatMessage"] { border-radius: 24px; background: var(--card); border: none; box-shadow: var(--neu-sm);
                                padding: .8rem 1rem; margin-bottom: .8rem; }
[data-testid="stDataFrame"] { border-radius: 20px; overflow: hidden; box-shadow: var(--neu-sm); }
[data-testid="stChatInput"] > div { border-radius: 999px !important; background: #EFEFEF !important; border: none !important;
                                    box-shadow: var(--neu-inset) !important; }
[data-testid="stVerticalBlock"] { overflow: visible; }
</style>
"""


def setup_page(title: str, icon: str = "🎬", page_path: str = "views/home.py") -> None:
    """모든 페이지 공통: 페이지 설정 + DB 자동 생성 + 스타일 주입 + 사이드바 + 방문 기록."""
    st.set_page_config(page_title=f"{title} · CASTING MATCH", page_icon=icon, layout="wide")
    init_db()
    st.markdown(_CSS, unsafe_allow_html=True)
    _track_page(page_path)
    with st.sidebar:
        st.markdown("### CASTING MATCH")
        st.caption("AI 기반 배우-작품 캐스팅 매칭 플랫폼")
        st.divider()
        st.caption(VIRTUAL_NOTICE)


# ---------------------------------------------------------------- 돌아가기 (이전 화면)
def _track_page(path: str) -> None:
    stack = st.session_state.setdefault("_nav_stack", [])
    if not stack or stack[-1] != path:
        stack.append(path)
        del stack[:-20]


def has_previous_page() -> bool:
    return len(st.session_state.get("_nav_stack", [])) > 1


def go_back_page() -> None:
    """직전에 방문한 페이지로 이동 (기록이 없으면 대시보드)."""
    stack = st.session_state.setdefault("_nav_stack", [])
    if stack:
        stack.pop()  # 현재 페이지
    target = stack.pop() if stack else "views/home.py"
    st.switch_page(target)


ACTOR_PAGE = "views/1_배우관리.py"


def actor_profile_button(actor_id: int, name: str, key: str, from_page: str,
                         label: str | None = None, extra_state: dict | None = None) -> None:
    """추천된 배우의 상세 프로필(배우관리)로 바로 이동하는 버튼.

    상세 화면에서 돌아가기를 누르면 from_page로 돌아온다.
    """
    if st.button(label or f"{name} 상세 프로필", key=key, icon=":material/person:", width="stretch"):
        st.session_state.actor_detail = actor_id
        st.session_state.actor_detail_from = from_page
        for k, v in (extra_state or {}).items():
            st.session_state[k] = v
        st.switch_page(ACTOR_PAGE)


def back_button(key: str, help_text: str = "이전 화면으로 돌아가기") -> bool:
    """작은 화살표 아이콘 버튼."""
    return st.button("", icon=":material/arrow_back:", key=key, help=help_text, type="tertiary")


def page_back(close_detail=None) -> None:
    """페이지 상단 돌아가기 버튼.

    close_detail: 세부 화면이 열려 있으면 그것을 닫고 True를 반환하는 함수.
    세부 화면이 없으면 직전 페이지로 이동한다.
    """
    if not has_previous_page() and close_detail is None:
        return
    if back_button("_page_back"):
        if close_detail is not None and close_detail():
            st.rerun()
        go_back_page()


def compact(content: str) -> str:
    """들여쓰기된 HTML이 마크다운 코드 블록으로 렌더링되지 않도록 줄 앞 공백을 제거한다."""
    return " ".join(line.strip() for line in content.splitlines() if line.strip())


def esc(text) -> str:
    return html.escape(str(text if text is not None else ""))


def hero(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(compact(f"""<div class="cm-hero"><div class="eyebrow">{esc(eyebrow)}</div>
        <h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>"""), unsafe_allow_html=True)


def notice() -> None:
    st.markdown(f'<div class="cm-notice">⚠️ {esc(VIRTUAL_NOTICE)}</div>', unsafe_allow_html=True)


def section(title: str) -> None:
    st.markdown(f'<div class="cm-section">{esc(title)}</div>', unsafe_allow_html=True)


def metric_card(label: str, value, sub: str = "") -> str:
    return (f'<div class="cm-metric"><div class="label">{esc(label)}</div>'
            f'<div class="value">{esc(value)}</div><div class="sub">{esc(sub)}</div></div>')


def chips(tags, kind: str = "") -> str:
    items = split_tags(tags) if isinstance(tags, str) else list(tags)
    return "".join(f'<span class="cm-chip {kind}">{esc(t)}</span>' for t in items)


def status_badge(status: str) -> str:
    color = STATUS_COLORS.get(status, "#7A6E96")
    return f'<span class="cm-badge" style="background:{color}">{esc(status)}</span>'


def _avatar_color(name: str) -> str:
    palette = ["#3A3A3A", "#4A4A4A", "#2E2E2E", "#555555", "#444444", "#3F3F3F", "#505050", "#363636"]
    return palette[int(hashlib.md5(name.encode("utf-8")).hexdigest(), 16) % len(palette)]


def avatar(name: str, image_path: str | None = None, size: int = 56) -> str:
    """프로필 이미지가 있으면 이미지, 없으면 이니셜 아바타 HTML."""
    path = resolve_image_path(image_path)
    if path:
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        data = base64.b64encode(path.read_bytes()).decode()
        return (f'<img class="cm-avatar" src="data:{mime};base64,{data}" '
                f'style="width:{size}px;height:{size}px">')
    initial = esc(name[-2:] if len(name) >= 2 else name)
    color = _avatar_color(name)
    return (f'<div class="cm-avatar" style="width:{size}px;height:{size}px;font-size:{size * 0.3:.0f}px;'
            f'background:linear-gradient(145deg,#9A9A9A 0%,{color} 50%,#0E0E0E 100%)">{initial}</div>')


def score_bars(scores: dict) -> str:
    rows = []
    for key, label in SCORE_LABELS.items():
        v = float(scores.get(key, 0))
        rows.append(
            f'<div class="cm-bar"><div class="top"><span>{label} <small style="color:#A99FC0">'
            f'({WEIGHTS[key] * 100:.0f}%)</small></span><b>{v:.0f}</b></div>'
            f'<div class="track"><div class="fill" style="width:{v:.0f}%">'
            f'</div></div></div>')
    return "".join(rows)


def grade_html(total: float) -> str:
    return f'<span class="cm-grade">{score_grade(total)}</span>'


def actor_card(actor: dict) -> str:
    intro = actor.get("introduction") or ""
    if len(intro) > 60:
        intro = intro[:60] + "…"
    height = f" · {actor['height']:.0f}cm" if actor.get("height") else ""
    return compact(f"""<div class="cm-card"><div class="cm-row">{avatar(actor['name'], actor.get('profile_image'))}
        <div><div class="name">{esc(actor['name'])}</div>
        <div class="meta">{actor['age']}세 · {esc(actor['gender'])}{height} · 경력 {actor['experience_years']}년</div></div></div>
        <div style="margin-top:.6rem">{chips(actor.get('genres', ''))}</div>
        <div>{chips(actor.get('acting_style', ''), 'metal')}</div>
        <div class="desc">{esc(intro)}</div></div>""")


def project_card(project: dict) -> str:
    desc = project.get("character_description") or ""
    if len(desc) > 70:
        desc = desc[:70] + "…"
    return compact(f"""<div class="cm-card">
        <div style="display:flex;justify-content:space-between;align-items:center">
            <span class="cm-chip">{esc(project['genre'])}</span>{status_badge(project['status'])}</div>
        <div class="name" style="margin-top:.5rem">{esc(project['title'])}</div>
        <div class="meta">배역 <b>{esc(project['role_name'])}</b> · {project['age_min']}~{project['age_max']}세 ·
            {esc(project['gender'])} · 경력 {project['min_experience']}년↑</div>
        <div style="margin-top:.5rem">{chips(project.get('required_style', ''), 'metal')}</div>
        <div class="desc">{esc(desc)}</div></div>""")


def kv_table(pairs: list[tuple[str, str]]) -> str:
    """값은 이미 이스케이프/HTML 처리된 문자열을 받는다."""
    return '<div class="cm-kv">' + "".join(
        f'<div class="k">{esc(k)}</div><div class="v">{v}</div>' for k, v in pairs) + "</div>"


def actor_profile_html(actor: dict) -> str:
    height = f"{actor['height']:.0f}cm" if actor.get("height") else "-"
    return kv_table([
        ("나이 / 성별", f"{actor['age']}세 / {esc(actor['gender'])}"),
        ("키", height),
        ("연기 경력", f"{actor['experience_years']}년"),
        ("주요 출연작", esc(actor.get("filmography") or "-")),
        ("전문 장르", chips(actor.get("genres", "")) or "-"),
        ("연기 스타일", chips(actor.get("acting_style", ""), "metal") or "-"),
        ("특기", chips(actor.get("skills", ""), "green") or "-"),
        ("자기소개", esc(actor.get("introduction") or "-")),
        ("데이터 구분", "가상 데이터" if actor.get("is_virtual") else "사용자 등록"),
    ])


def project_profile_html(project: dict) -> str:
    return kv_table([
        ("작품명", f"<b>{esc(project['title'])}</b>"),
        ("제작사", esc(project.get("production_company") or "-")),
        ("장르", chips([project["genre"]])),
        ("모집 배역", f"<b>{esc(project['role_name'])}</b>"),
        ("희망 연령대", f"{project['age_min']} ~ {project['age_max']}세"),
        ("희망 성별", esc(project["gender"])),
        ("최소 경력", f"{project['min_experience']}년 이상"),
        ("연기 스타일", chips(project.get("required_style", ""), "metal") or "-"),
        ("요구 특기", chips(project.get("required_skills", ""), "green") or "<span style='color:#A99FC0'>없음</span>"),
        ("캐릭터 설명", esc(project.get("character_description") or "-")),
        ("모집 상태", status_badge(project["status"])),
        ("등록일", esc(project.get("created_at", ""))),
    ])


def html_block(content: str) -> None:
    st.markdown(compact(content), unsafe_allow_html=True)
