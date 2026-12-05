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

# ---------------------------------------------------------------- 테마 (연보라 파스텔 그라데이션)
INK = "#2E2548"
BRAND = "#4A3B73"
ACCENT = "#7A6E96"
SCORE_COLORS = {          # 차트용 라벤더 단계 (진한 → 연한)
    "age": "#6B55A8",
    "genre": "#8C76C6",
    "style": "#AE9BDD",
    "experience": "#CDBDEB",
    "skill": "#E8D2EC",
}
STATUS_COLORS = {"모집중": "#8169B8", "모집마감": "#B8AECB", "보류": "#C29BCB"}
FONT_FAMILY = "'NanumSquareRound', 'Nanum Square Round', 'Gowun Dodum', 'Malgun Gothic', sans-serif"

_CSS = """
<style>
@import url('https://cdn.jsdelivr.net/gh/innks/NanumSquareRound@master/nanumsquareround.min.css');
@import url('https://fonts.googleapis.com/css2?family=Gowun+Dodum&display=swap');

:root {
    --ink: #2E2548; --g900: #4A3B73; --g800: #3D3456; --g700: #65509A; --g600: #5B5275;
    --g500: #7A6E96; --g400: #A99FC0; --g300: #D9CFEA; --g200: #E6DDF2; --g100: #F3EEF9; --g50: #FBF8FE;
    /* 참고 이미지: 좌상단 라일락 → 가운데 분홍빛 라벤더 → 옅은 라벤더 그레이 */
    --grad-lavender: radial-gradient(ellipse at 8% 12%, rgba(185,160,230,.95) 0%, rgba(185,160,230,0) 42%),
                     radial-gradient(ellipse at 45% 50%, rgba(238,206,234,.85) 0%, rgba(238,206,234,0) 55%),
                     linear-gradient(160deg, #D9CBEF 0%, #E6D8EE 45%, #E5DFEC 100%);
    --grad-accent: linear-gradient(135deg, #B7A1E2 0%, #CBB4E8 50%, #E4C8E8 100%);
    --grad-accent-strong: linear-gradient(180deg, #C2ADE8 0%, #A891DB 100%);
    --surface: #FFFFFF;
    /* 부드러운 입체감 (참고 이미지 스타일): 흰 테두리 하이라이트 + 넓게 번지는 옅은 그림자 */
    --soft-rim: inset 0 1px 0 rgba(255,255,255,.95);
    --soft-shadow: 0 14px 30px -16px rgba(110,85,170,.38), 0 2px 6px -2px rgba(110,85,170,.10);
    --soft-shadow-hover: 0 18px 36px -16px rgba(110,85,170,.48), 0 3px 8px -2px rgba(110,85,170,.14);
    --glass-card: radial-gradient(ellipse at 0% 45%, rgba(214,196,242,.50) 0%, rgba(214,196,242,0) 55%),
                  radial-gradient(ellipse at 100% 100%, rgba(242,214,236,.45) 0%, rgba(242,214,236,0) 50%),
                  linear-gradient(160deg, #FFFFFF 0%, #F8F4FC 100%);
    --btn-primary: linear-gradient(90deg, #F3ECFC 0%, #E1D2F5 45%, #CDB8EC 100%);
    /* 입체감: 탭·사이드바 메뉴(선택하면 새 화면/기능이 열리는 요소)에만 사용 */
}

/* ---------- 둥근 폰트 ---------- */
html, body, .stApp, .stMarkdown, p, span, div, label, li, td, th, h1, h2, h3, h4, h5, h6,
button, input, textarea, select, [data-baseweb] {
    font-family: 'NanumSquareRound', 'Nanum Square Round', 'Gowun Dodum', 'Malgun Gothic', sans-serif !important;
    letter-spacing: -0.035em;   /* 글자 가로 간격을 살짝 좁혀 더 슬림하게 */
}
.stApp { background: #FFFFFF; color: #3D3456; }
[data-testid="stIconMaterial"], .material-symbols-rounded {
    font-family: 'Material Symbols Rounded' !important;
}
code, pre { font-family: 'Source Code Pro', monospace !important; }

.block-container { padding-top: 2rem; max-width: 1280px; }

/* ---------- 사이드바 ---------- */
[data-testid="stSidebar"] { background: var(--grad-lavender); border-right: 1px solid rgba(255,255,255,.6);
}
[data-testid="stSidebar"] * { color: #3D3456 !important; }
[data-testid="stSidebarNav"] a { border-radius: 10px; margin: 2px 0; transition: background .15s, box-shadow .15s; }
[data-testid="stSidebarNav"] a:hover { background: rgba(255,255,255,.35); }
[data-testid="stSidebarNav"] a[aria-current="page"] {
    background: linear-gradient(180deg, rgba(255,255,255,.85), rgba(255,255,255,.55));
    box-shadow: inset 0 1px 0 #fff, 0 4px 12px rgba(74,59,115,.18); }
[data-testid="stSidebarNav"] a span { font-weight: 700; }

/* 사이드바 열기/닫기 아이콘: << >> 대신 ☰ (가로 막대 3개), 항상 표시 */
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapseButton"] * { visibility: visible !important; }
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"],
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] { font-size: 0 !important; line-height: 0; }
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"]::before,
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::before {
    content: "menu"; font-family: "Material Symbols Rounded"; font-size: 1.75rem; line-height: 1;
    font-feature-settings: "liga"; -webkit-font-feature-settings: "liga"; display: inline-block; }
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::before { color: #4A3B73; }

/* ---------- 히어로 ---------- */
.cm-hero {
    background: var(--grad-lavender);
    border-radius: 22px; padding: 2.2rem 2.4rem; color: #2E2548; margin-bottom: 1.4rem;
    border: 1.5px solid rgba(255,255,255,.95);
    box-shadow: 0 0 0 1px #EEE6F7, 0 22px 44px -28px rgba(110,85,170,.45);
}
.cm-hero .eyebrow { letter-spacing: .25em; font-size: .75rem; font-weight: 800; color: #8169B8; }
.cm-hero h1 { color: #2E2548; font-size: 2.1rem; font-weight: 800; margin: .35rem 0 .5rem; padding: 0;
}
.cm-hero p { color: #5B5275; font-size: 1rem; margin: 0; line-height: 1.7; }

/* ---------- 카드 공통 (평면) ---------- */
.cm-metric, .cm-card, .cm-rank, .cm-chatres, .cm-cond,
[class*="st-key-card_"] {
    background: #FFFFFF !important; border: 1px solid #ECE5F5 !important; box-shadow: none !important;
    transition: border-color .15s ease;
}
.cm-card:hover, .cm-chatres:hover { border-color: #D3C3EA !important; }
[class*="st-key-card_"] {
    border-radius: 24px !important; padding: 1.1rem 1.2rem !important;
    background: var(--glass-card) !important; border: 1.5px solid rgba(255,255,255,.95) !important;
    box-shadow: 0 0 0 1px #EDE6F6, 0 22px 44px -26px rgba(110,85,170,.40), var(--soft-rim) !important;
}

.cm-metric { border-radius: 18px; padding: 1.1rem 1.3rem; }
.cm-metric .label { color: #7A6E96; font-size: .82rem; font-weight: 700; }
.cm-metric .value { color: #2E2548; font-size: 1.9rem; font-weight: 800; line-height: 1.2; margin-top: .2rem; }
.cm-metric .sub { color: #A99FC0; font-size: .78rem; }

.cm-card { border-radius: 18px; padding: 1.1rem 1.2rem; height: calc(100% - .9rem); margin-bottom: .9rem; }
.cm-card .name { font-weight: 800; font-size: 1.08rem; color: #2E2548; }
.cm-card .meta { color: #7A6E96; font-size: .83rem; margin-top: .1rem; }
.cm-card .desc { color: #5B5275; font-size: .85rem; margin-top: .55rem; line-height: 1.55; }
.cm-row { display: flex; gap: .9rem; align-items: center; }

.cm-chip { display: inline-block; padding: .18rem .62rem; margin: .15rem .2rem .15rem 0; border-radius: 999px;
           font-size: .74rem; font-weight: 700; background: linear-gradient(180deg, #FFFFFF, #EFE8F7);
           color: #3D3456; border: 1px solid #E6DDF2; }
.cm-chip.amber { background: var(--grad-accent); color: #3D2F66; border-color: #CDBDEB; }
/* 연기 스타일 키워드: 금속(쇠) 느낌의 은회색 + 주기적으로 스치는 광택 */
.cm-chip.metal {
    position: relative; overflow: hidden; color: #2B2D33; border: 1px solid #B4B7C0;
    background: linear-gradient(180deg, #FDFDFE 0%, #E4E6EB 38%, #C7CAD2 52%, #DADCE2 70%, #F2F3F6 100%);
    box-shadow: inset 0 1px 0 rgba(255,255,255,.95), inset 0 -1px 0 rgba(60,64,75,.12), 0 1px 3px rgba(60,64,75,.18);
    text-shadow: 0 1px 0 rgba(255,255,255,.7);
}
.cm-chip.metal::after {
    content: ""; position: absolute; top: -20%; bottom: -20%; left: -60%; width: 40%;
    background: linear-gradient(105deg, rgba(255,255,255,0) 0%, rgba(255,255,255,.85) 50%, rgba(255,255,255,0) 100%);
    transform: skewX(-20deg); animation: cm-sheen 4.5s ease-in-out infinite; pointer-events: none;
}
@keyframes cm-sheen { 0%, 70% { left: -60%; } 100% { left: 130%; } }
.cm-chip.green { background: linear-gradient(180deg, #E6DDF2, #D9CFEA); color: #3D3456; border-color: #D9CFEA; }
.cm-chip.gray { background: #F3EEF9; color: #5B5275; }
.cm-badge { display: inline-block; padding: .2rem .68rem; border-radius: 999px; font-size: .72rem;
            font-weight: 800; color: #fff; }

.cm-avatar { border-radius: 50%; display: flex; align-items: center; justify-content: center;
             color: #fff; font-weight: 800; flex-shrink: 0; object-fit: cover; }

.cm-rank { border-radius: 20px; padding: 1.2rem 1.4rem; margin-bottom: .4rem; }
.cm-rank.top { border: 2px solid #C9B6EC !important; }
.cm-rank .no { font-size: 1.6rem; font-weight: 800; color: #D9CFEA; width: 2.4rem; text-align: center; }
.cm-rank.top .no { color: #8169B8; }
.cm-total { font-size: 2.1rem; font-weight: 800; color: #2E2548; line-height: 1; }
.cm-grade { font-size: .75rem; font-weight: 800; color: #3D2F66; background: var(--grad-accent); border-radius: 7px;
            padding: .12rem .45rem; margin-left: .35rem; vertical-align: middle; }

.cm-bar { margin: .32rem 0; }
.cm-bar .top { display: flex; justify-content: space-between; font-size: .78rem; color: #5B5275; }
.cm-bar .track { background: #F1ECF8; border-radius: 999px; height: 9px; overflow: hidden; margin-top: .15rem; }
.cm-bar .fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #9B83D6, #C3AEE8 60%, #E8CCE9); }

.cm-reason { background: #FAF7FD; border-left: 4px solid #C9B6EC;
             border-radius: 12px; padding: .85rem 1rem; color: #3D3456; font-size: .9rem; line-height: 1.7; }
.cm-section { font-size: 1.2rem; font-weight: 800; color: #2E2548; margin: 1.4rem 0 .6rem; }
.cm-notice { background: #FAF7FD; border: 1px solid #ECE5F5; color: #65509A;
             border-radius: 12px; padding: .55rem .9rem; font-size: .8rem; margin-bottom: 1rem; }
.cm-kv { display: grid; grid-template-columns: 110px 1fr; gap: .35rem .8rem; font-size: .88rem; }
.cm-kv .k { color: #7A6E96; font-weight: 700; }
.cm-kv .v { color: #2E2548; }
.cm-chatres { border-radius: 14px; padding: .55rem .8rem; margin: .3rem 0; }
.cm-chatres.top { border: 1.5px solid #B7A1E2 !important; }
.cm-cond { border-radius: 14px; padding: .8rem 1rem; }

/* ---------- 버튼 (참고 이미지: 'Google로 계속하기' / '로그인' 스타일) ---------- */
div.stButton > button, div.stFormSubmitButton > button, [data-testid="stPageLink"] a {
    border-radius: 16px; border: 1px solid rgba(255,255,255,.95); background: #FFFFFF; color: #2E2548;
    font-weight: 800; box-shadow: 0 0 0 1px #EEE7F7, var(--soft-shadow), var(--soft-rim);
    transition: transform .15s ease, box-shadow .15s ease;
}
div.stButton > button:hover, div.stFormSubmitButton > button:hover, [data-testid="stPageLink"] a:hover {
    transform: translateY(-1px); color: #2E2548; border-color: rgba(255,255,255,.95);
    box-shadow: 0 0 0 1px #E4D9F2, var(--soft-shadow-hover), var(--soft-rim);
}
div.stButton > button:active, div.stFormSubmitButton > button:active { transform: translateY(0); }
div.stButton > button p, div.stFormSubmitButton > button p { font-weight: 800; }
div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primaryFormSubmit"] {
    background: var(--btn-primary); color: #2E2548; border: 1px solid rgba(255,255,255,.9);
    box-shadow: 0 0 0 1px #DCCDF1, 0 16px 30px -14px rgba(120,90,195,.55), var(--soft-rim);
}
div.stButton > button[kind="primary"]:hover, div.stFormSubmitButton > button[kind="primaryFormSubmit"]:hover {
    color: #2E2548; border-color: rgba(255,255,255,.9);
    box-shadow: 0 0 0 1px #CDB8EC, 0 20px 36px -14px rgba(120,90,195,.65), var(--soft-rim);
}
div.stButton > button[kind="tertiary"] {
    color: #4A3B73; font-size: 1.15rem; padding: .15rem .45rem; min-height: 0; border-radius: 12px;
    background: #FFFFFF; box-shadow: 0 0 0 1px #EEE7F7, 0 8px 18px -12px rgba(110,85,170,.40), var(--soft-rim);
}

/* ---------- 입력칸 (참고 이미지: 이메일·비밀번호 입력칸) ---------- */
[data-testid="stWidgetLabel"] p { font-weight: 800 !important; color: #8A7FA3 !important; font-size: .86rem !important; }
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div,
[data-testid="stNumberInputContainer"] {
    border-radius: 16px !important; background: rgba(248,244,253,.85) !important;
    border: 1px solid #DED5EC !important; box-shadow: var(--soft-rim) !important;
    transition: border-color .15s ease, box-shadow .15s ease;
}
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea, [data-baseweb="select"] input { background: transparent !important; }
[data-baseweb="base-input"] { background: transparent !important; }
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within, [data-baseweb="select"] > div:focus-within,
[data-testid="stNumberInputContainer"]:focus-within {
    border-color: #B7A1E2 !important; box-shadow: 0 0 0 4px rgba(183,161,226,.22), var(--soft-rim) !important;
}
[data-testid="stNumberInputContainer"] [data-baseweb="input"] { border: none !important; box-shadow: none !important; background: transparent !important; }

/* ---------- 탭 (입체: 선택하면 새 기능이 열리는 요소) ---------- */
[data-testid="stTabs"] [role="tablist"] {
    gap: .6rem; padding: .45rem; border-radius: 20px; border: 1px solid #F0EAF8 !important;
    background: #FAF7FD; width: fit-content; max-width: 100%; margin-bottom: 1rem; overflow: visible;
}
[data-testid="stTabs"] [role="tablist"]::after, [data-testid="stTabs"] [role="tablist"]::before { display: none !important; }
[data-testid="stTab"] > div:not([data-testid]) { display: none !important; }   /* 기본 밑줄 제거 */
[data-testid="stTab"] {
    border-radius: 16px; padding: .6rem 1.3rem !important; cursor: pointer;
    background: #FFFFFF; border: 1px solid rgba(255,255,255,.95);
    box-shadow: 0 0 0 1px #EEE7F7, var(--soft-shadow), var(--soft-rim);
    transition: transform .15s ease, box-shadow .15s ease;
}
[data-testid="stTab"]:hover { transform: translateY(-1px);
    box-shadow: 0 0 0 1px #E4D9F2, var(--soft-shadow-hover), var(--soft-rim); }
[data-testid="stTab"] p { font-weight: 800 !important; color: #7A6E96 !important; margin: 0; }
[data-testid="stTab"][aria-selected="true"] {
    background: var(--btn-primary); border-color: rgba(255,255,255,.9);
    box-shadow: 0 0 0 1px #DCCDF1, 0 16px 30px -14px rgba(120,90,195,.55), var(--soft-rim);
}
[data-testid="stTab"][aria-selected="true"] p { color: #2E2548 !important; }

/* ---------- 알림 박스 (라벤더) ---------- */
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]),
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {
    background: #FAF7FD !important; border: 1px solid #ECE5F5; border-radius: 14px;
}
[data-testid="stAlertContentInfo"] *, [data-testid="stAlertContentSuccess"] * { color: #3D3456 !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) { border-left: 4px solid #A891DB; }

/* ---------- 기타 요소 ---------- */
[data-testid="stExpander"] details { border-radius: 14px !important; border: 1px solid #ECE5F5 !important; background: #FFFFFF; }
[data-testid="stForm"] {
    border-radius: 24px !important; padding: 1.4rem 1.5rem !important;
    background: var(--glass-card) !important; border: 1.5px solid rgba(255,255,255,.95) !important;
    box-shadow: 0 0 0 1px #EDE6F6, 0 22px 44px -26px rgba(110,85,170,.40), var(--soft-rim) !important;
}
[data-testid="stChatMessage"] {
    border-radius: 16px; background: #FFFFFF; border: 1px solid #F0EAF7; padding: .7rem .9rem; margin-bottom: .5rem;
}
[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; border: 1px solid #ECE5F5; }
[data-testid="stChatInput"] > div { border-radius: 18px !important; background: rgba(248,244,253,.9) !important;
    border: 1px solid #DED5EC !important; box-shadow: 0 14px 30px -18px rgba(110,85,170,.35), var(--soft-rim) !important; }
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
    palette = ["#9B83D6", "#A891DB", "#B49BE0", "#8C76C6", "#C29BCB", "#A58FCF", "#9787C9", "#B08CC9"]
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
            f'background:linear-gradient(145deg,#EBD7EE 0%,{color} 55%,#6B55A8 100%)">{initial}</div>')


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
