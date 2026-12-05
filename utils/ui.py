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

# ---------------------------------------------------------------- 테마 (블랙 → 그레이 모노톤)
INK = "#09090B"
BRAND = "#18181B"
ACCENT = "#71717A"
SCORE_COLORS = {          # 차트용 그레이 단계 (진한 → 연한)
    "age": "#09090B",
    "genre": "#3F3F46",
    "style": "#71717A",
    "experience": "#A1A1AA",
    "skill": "#C8C8CF",
}
STATUS_COLORS = {"모집중": "#18181B", "모집마감": "#A1A1AA", "보류": "#71717A"}
FONT_FAMILY = "'NanumSquareRound', 'Nanum Square Round', 'Gowun Dodum', 'Malgun Gothic', sans-serif"

_CSS = """
<style>
@import url('https://cdn.jsdelivr.net/gh/innks/NanumSquareRound@master/nanumsquareround.min.css');
@import url('https://fonts.googleapis.com/css2?family=Gowun+Dodum&display=swap');

:root {
    --ink: #09090B; --g900: #18181B; --g800: #27272A; --g700: #3F3F46; --g600: #52525B;
    --g500: #71717A; --g400: #A1A1AA; --g300: #D4D4D8; --g200: #E4E4E7; --g100: #F4F4F5; --g50: #FAFAFA;
    --grad-dark: linear-gradient(135deg, #09090B 0%, #27272A 45%, #52525B 80%, #71717A 100%);
    --surface: linear-gradient(180deg, #FFFFFF 0%, #F7F7F8 100%);
    /* 입체감: 윗면 하이라이트 + 아랫면 음영 + 겹 그림자 */
    --shadow-3d: inset 0 1px 0 rgba(255,255,255,.95), inset 0 -2px 0 rgba(0,0,0,.05),
                 0 1px 1px rgba(0,0,0,.08), 0 3px 6px rgba(0,0,0,.07), 0 12px 24px -10px rgba(0,0,0,.25);
    --shadow-3d-hover: inset 0 1px 0 rgba(255,255,255,.95), inset 0 -2px 0 rgba(0,0,0,.06),
                 0 2px 2px rgba(0,0,0,.08), 0 8px 16px rgba(0,0,0,.10), 0 22px 40px -14px rgba(0,0,0,.35);
}

/* ---------- 둥근 폰트 ---------- */
html, body, .stApp, .stMarkdown, p, span, div, label, li, td, th, h1, h2, h3, h4, h5, h6,
button, input, textarea, select, [data-baseweb] {
    font-family: 'NanumSquareRound', 'Nanum Square Round', 'Gowun Dodum', 'Malgun Gothic', sans-serif !important;
}
[data-testid="stIconMaterial"], .material-symbols-rounded {
    font-family: 'Material Symbols Rounded' !important;
}
code, pre { font-family: 'Source Code Pro', monospace !important; }

.block-container { padding-top: 2rem; max-width: 1280px; }

/* ---------- 사이드바 ---------- */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #09090B 0%, #1C1C1F 40%, #3F3F46 100%);
                            box-shadow: 4px 0 24px rgba(0,0,0,.25); }
[data-testid="stSidebar"] * { color: #E4E4E7 !important; }
[data-testid="stSidebarNav"] a { border-radius: 10px; margin: 2px 0; transition: background .15s, box-shadow .15s; }
[data-testid="stSidebarNav"] a:hover { background: rgba(255,255,255,.07); }
[data-testid="stSidebarNav"] a[aria-current="page"] {
    background: linear-gradient(180deg, rgba(255,255,255,.18), rgba(255,255,255,.06));
    box-shadow: inset 0 1px 0 rgba(255,255,255,.25), 0 4px 12px rgba(0,0,0,.35); }
[data-testid="stSidebarNav"] a span { font-weight: 700; letter-spacing: .02em; }

/* 사이드바 열기/닫기 아이콘: << >> 대신 ☰ (가로 막대 3개), 항상 표시 */
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapseButton"] * { visibility: visible !important; }
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"],
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] { font-size: 0 !important; line-height: 0; }
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"]::before,
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::before {
    content: "menu"; font-family: "Material Symbols Rounded"; font-size: 1.75rem; line-height: 1;
    font-feature-settings: "liga"; -webkit-font-feature-settings: "liga"; display: inline-block; }
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::before { color: #18181B; }

/* ---------- 히어로 ---------- */
.cm-hero {
    background: radial-gradient(ellipse at 90% 0%, rgba(255,255,255,.22), transparent 45%), var(--grad-dark);
    border-radius: 22px; padding: 2.2rem 2.4rem; color: #fff; margin-bottom: 1.4rem;
    box-shadow: inset 0 1px 0 rgba(255,255,255,.18), inset 0 -3px 0 rgba(0,0,0,.35),
                0 18px 40px -16px rgba(0,0,0,.55), 0 4px 10px rgba(0,0,0,.15);
}
.cm-hero .eyebrow { letter-spacing: .25em; font-size: .75rem; font-weight: 800; color: #D4D4D8; }
.cm-hero h1 { color: #fff; font-size: 2.1rem; font-weight: 800; margin: .35rem 0 .5rem; padding: 0;
              text-shadow: 0 2px 10px rgba(0,0,0,.35); }
.cm-hero p { color: #D4D4D8; font-size: 1rem; margin: 0; line-height: 1.7; }

/* ---------- 입체 카드 공통 ---------- */
.cm-metric, .cm-card, .cm-rank, .cm-chatres, .cm-cond,
[class*="st-key-card_"] {
    background: var(--surface) !important; border: 1px solid #E4E4E7 !important;
    box-shadow: var(--shadow-3d) !important;
    transition: box-shadow .2s ease, transform .2s ease;
}
.cm-metric:hover, .cm-card:hover, .cm-rank:hover, .cm-chatres:hover, [class*="st-key-card_"]:hover {
    box-shadow: var(--shadow-3d-hover) !important; transform: translateY(-3px);
}
[class*="st-key-card_"] { border-radius: 18px !important; padding: 1rem 1.1rem !important; }
[class*="st-key-card_chatbox"]:hover { transform: none; }

.cm-metric { border-radius: 18px; padding: 1.1rem 1.3rem; position: relative; overflow: hidden; }
.cm-metric::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 5px; background: var(--grad-dark); }
.cm-metric .label { color: #71717A; font-size: .82rem; font-weight: 700; }
.cm-metric .value { color: #09090B; font-size: 1.9rem; font-weight: 800; line-height: 1.2; margin-top: .2rem; }
.cm-metric .sub { color: #A1A1AA; font-size: .78rem; }

.cm-card { border-radius: 18px; padding: 1.1rem 1.2rem; height: 100%; }
.cm-card .name { font-weight: 800; font-size: 1.08rem; color: #09090B; }
.cm-card .meta { color: #71717A; font-size: .83rem; margin-top: .1rem; }
.cm-card .desc { color: #52525B; font-size: .85rem; margin-top: .55rem; line-height: 1.55; }
.cm-row { display: flex; gap: .9rem; align-items: center; }

.cm-chip { display: inline-block; padding: .18rem .62rem; margin: .15rem .2rem .15rem 0; border-radius: 999px;
           font-size: .74rem; font-weight: 700; background: linear-gradient(180deg, #FFFFFF, #EDEDF0);
           color: #27272A; border: 1px solid #E4E4E7; box-shadow: 0 1px 2px rgba(0,0,0,.06); }
.cm-chip.amber { background: linear-gradient(180deg, #3F3F46, #18181B); color: #FAFAFA; border-color: #18181B; }
.cm-chip.green { background: linear-gradient(180deg, #E4E4E7, #D4D4D8); color: #27272A; border-color: #D4D4D8; }
.cm-chip.gray { background: #F4F4F5; color: #52525B; }
.cm-badge { display: inline-block; padding: .2rem .68rem; border-radius: 999px; font-size: .72rem;
            font-weight: 800; color: #fff; box-shadow: inset 0 1px 0 rgba(255,255,255,.25), 0 2px 4px rgba(0,0,0,.2); }

.cm-avatar { border-radius: 50%; display: flex; align-items: center; justify-content: center;
             color: #fff; font-weight: 800; flex-shrink: 0; object-fit: cover;
             box-shadow: inset 0 2px 0 rgba(255,255,255,.2), 0 4px 10px rgba(0,0,0,.25); }

.cm-rank { border-radius: 20px; padding: 1.2rem 1.4rem; margin-bottom: .4rem; }
.cm-rank.top { border: 2px solid #18181B !important; }
.cm-rank .no { font-size: 1.6rem; font-weight: 800; color: #D4D4D8; width: 2.4rem; text-align: center; }
.cm-rank.top .no { color: #09090B; }
.cm-total { font-size: 2.1rem; font-weight: 800; color: #09090B; line-height: 1; }
.cm-grade { font-size: .75rem; font-weight: 800; color: #fff; background: var(--grad-dark); border-radius: 7px;
            padding: .12rem .45rem; margin-left: .35rem; vertical-align: middle;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.25), 0 2px 4px rgba(0,0,0,.25); }

.cm-bar { margin: .32rem 0; }
.cm-bar .top { display: flex; justify-content: space-between; font-size: .78rem; color: #52525B; }
.cm-bar .track { background: #EDEDF0; border-radius: 999px; height: 9px; overflow: hidden; margin-top: .15rem;
                 box-shadow: inset 0 1px 2px rgba(0,0,0,.15); }
.cm-bar .fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #09090B, #52525B 70%, #A1A1AA);
                box-shadow: inset 0 1px 0 rgba(255,255,255,.3); }

.cm-reason { background: linear-gradient(135deg, #FAFAFA, #EFEFF1); border-left: 4px solid #27272A;
             border-radius: 12px; padding: .85rem 1rem; color: #27272A; font-size: .9rem; line-height: 1.7;
             box-shadow: inset 0 1px 0 #fff, 0 2px 6px rgba(0,0,0,.06); }
.cm-section { font-size: 1.2rem; font-weight: 800; color: #09090B; margin: 1.4rem 0 .6rem; }
.cm-notice { background: linear-gradient(180deg, #FAFAFA, #F1F1F3); border: 1px solid #E4E4E7; color: #3F3F46;
             border-radius: 12px; padding: .55rem .9rem; font-size: .8rem; margin-bottom: 1rem;
             box-shadow: inset 0 1px 0 #fff, 0 1px 3px rgba(0,0,0,.06); }
.cm-kv { display: grid; grid-template-columns: 110px 1fr; gap: .35rem .8rem; font-size: .88rem; }
.cm-kv .k { color: #71717A; font-weight: 700; }
.cm-kv .v { color: #09090B; }
.cm-chatres { border-radius: 14px; padding: .55rem .8rem; margin: .3rem 0; }
.cm-chatres.top { border: 1.5px solid #18181B !important; }
.cm-cond { border-radius: 14px; padding: .8rem 1rem; }

/* ---------- 버튼 (입체) ---------- */
div.stButton > button, div.stFormSubmitButton > button, [data-testid="stPageLink"] a {
    border-radius: 12px; border: 1px solid #D4D4D8;
    background: linear-gradient(180deg, #FFFFFF 0%, #EDEDF0 100%); color: #18181B;
    box-shadow: inset 0 1px 0 #fff, 0 1px 1px rgba(0,0,0,.08), 0 3px 6px rgba(0,0,0,.08);
    transition: transform .12s ease, box-shadow .12s ease;
}
div.stButton > button:hover, div.stFormSubmitButton > button:hover {
    transform: translateY(-1px); border-color: #A1A1AA; color: #09090B;
    box-shadow: inset 0 1px 0 #fff, 0 2px 2px rgba(0,0,0,.08), 0 8px 14px rgba(0,0,0,.12);
}
div.stButton > button:active, div.stFormSubmitButton > button:active {
    transform: translateY(1px); box-shadow: inset 0 2px 4px rgba(0,0,0,.15);
}
div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primaryFormSubmit"] {
    background: linear-gradient(180deg, #3F3F46 0%, #18181B 55%, #09090B 100%); color: #FAFAFA; border: 1px solid #09090B;
    box-shadow: inset 0 1px 0 rgba(255,255,255,.22), 0 2px 3px rgba(0,0,0,.25), 0 8px 16px -6px rgba(0,0,0,.45);
}
div.stButton > button[kind="primary"]:hover, div.stFormSubmitButton > button[kind="primaryFormSubmit"]:hover {
    color: #fff; border-color: #09090B;
    box-shadow: inset 0 1px 0 rgba(255,255,255,.28), 0 4px 6px rgba(0,0,0,.25), 0 14px 24px -8px rgba(0,0,0,.5);
}
div.stButton > button[kind="tertiary"] {
    color: #18181B; font-size: 1.15rem; padding: .15rem .4rem; min-height: 0; border-radius: 10px;
    background: linear-gradient(180deg, #FFFFFF, #EDEDF0); border: 1px solid #E4E4E7;
}

/* ---------- 탭 (입체 세그먼트) ---------- */
[data-testid="stTabs"] [role="tablist"] {
    gap: .45rem; padding: .4rem; border-radius: 16px; border: none !important;
    background: linear-gradient(180deg, #E9E9EC, #E1E1E5); width: fit-content; max-width: 100%;
    box-shadow: inset 0 2px 5px rgba(0,0,0,.12), inset 0 -1px 0 rgba(255,255,255,.85); margin-bottom: .8rem;
}
[data-testid="stTabs"] [role="tablist"]::after, [data-testid="stTabs"] [role="tablist"]::before { display: none !important; }
[data-testid="stTab"] > div:not([data-testid]) { display: none !important; }   /* 기본 밑줄 제거 */
[data-testid="stTab"] {
    border-radius: 12px; padding: .5rem 1.15rem !important; cursor: pointer;
    background: linear-gradient(180deg, #FFFFFF, #F1F1F3); border: 1px solid #E4E4E7;
    box-shadow: inset 0 1px 0 #fff, 0 1px 2px rgba(0,0,0,.10), 0 4px 8px rgba(0,0,0,.08);
    transition: transform .12s, box-shadow .12s;
}
[data-testid="stTab"]:hover { transform: translateY(-1px);
    box-shadow: inset 0 1px 0 #fff, 0 2px 3px rgba(0,0,0,.10), 0 8px 14px rgba(0,0,0,.12); }
[data-testid="stTab"] p { font-weight: 800 !important; color: #3F3F46 !important; margin: 0; }
[data-testid="stTab"][aria-selected="true"] {
    background: linear-gradient(180deg, #3F3F46 0%, #18181B 60%, #09090B 100%); border-color: #09090B;
    box-shadow: inset 0 1px 0 rgba(255,255,255,.22), 0 3px 6px rgba(0,0,0,.3), 0 10px 18px -6px rgba(0,0,0,.45);
}
[data-testid="stTab"][aria-selected="true"] p { color: #FAFAFA !important; }

/* ---------- 알림 박스 (모노톤) ---------- */
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]),
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {
    background: linear-gradient(180deg, #FAFAFA, #EFEFF1) !important; border: 1px solid #E4E4E7;
    border-radius: 14px; box-shadow: inset 0 1px 0 #fff, 0 2px 6px rgba(0,0,0,.07);
}
[data-testid="stAlertContentInfo"] *, [data-testid="stAlertContentSuccess"] * { color: #27272A !important; }
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) { border-left: 4px solid #18181B; }

/* ---------- 기타 요소 입체감 ---------- */
[data-testid="stExpander"] details {
    border-radius: 14px !important; border: 1px solid #E4E4E7 !important; background: var(--surface);
    box-shadow: inset 0 1px 0 #fff, 0 1px 2px rgba(0,0,0,.06), 0 4px 10px rgba(0,0,0,.05);
}
[data-testid="stForm"] {
    border-radius: 18px !important; border: 1px solid #E4E4E7 !important; background: var(--surface);
    box-shadow: var(--shadow-3d);
}
[data-testid="stChatMessage"] {
    border-radius: 16px; background: linear-gradient(180deg, #FFFFFF, #F7F7F8); border: 1px solid #EDEDF0;
    box-shadow: inset 0 1px 0 #fff, 0 2px 6px rgba(0,0,0,.06); padding: .7rem .9rem; margin-bottom: .5rem;
}
[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden;
                              box-shadow: 0 1px 2px rgba(0,0,0,.06), 0 6px 16px -6px rgba(0,0,0,.15); }
[data-testid="stChatInput"] > div { border-radius: 16px !important;
    box-shadow: inset 0 1px 2px rgba(0,0,0,.08), 0 4px 12px -4px rgba(0,0,0,.18); }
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
    color = STATUS_COLORS.get(status, "#71717A")
    return f'<span class="cm-badge" style="background:{color}">{esc(status)}</span>'


def _avatar_color(name: str) -> str:
    palette = ["#18181B", "#27272A", "#3F3F46", "#52525B", "#71717A", "#5B5B63", "#44444B", "#2F2F35"]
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
            f'background:linear-gradient(145deg,#A1A1AA 0%,{color} 45%,#09090B 100%)">{initial}</div>')


def score_bars(scores: dict) -> str:
    rows = []
    for key, label in SCORE_LABELS.items():
        v = float(scores.get(key, 0))
        rows.append(
            f'<div class="cm-bar"><div class="top"><span>{label} <small style="color:#A1A1AA">'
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
        <div>{chips(actor.get('acting_style', ''), 'amber')}</div>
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
        <div style="margin-top:.5rem">{chips(project.get('required_style', ''), 'amber')}</div>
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
        ("연기 스타일", chips(actor.get("acting_style", ""), "amber") or "-"),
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
        ("연기 스타일", chips(project.get("required_style", ""), "amber") or "-"),
        ("요구 특기", chips(project.get("required_skills", ""), "green") or "<span style='color:#A1A1AA'>없음</span>"),
        ("캐릭터 설명", esc(project.get("character_description") or "-")),
        ("모집 상태", status_badge(project["status"])),
        ("등록일", esc(project.get("created_at", ""))),
    ])


def html_block(content: str) -> None:
    st.markdown(compact(content), unsafe_allow_html=True)
