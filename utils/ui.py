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

BRAND = "#4F46E5"
ACCENT = "#F59E0B"
SCORE_COLORS = {
    "age": "#6366F1",
    "genre": "#0EA5E9",
    "style": "#F59E0B",
    "experience": "#10B981",
    "skill": "#EC4899",
}
STATUS_COLORS = {"모집중": "#10B981", "모집마감": "#64748B", "보류": "#F59E0B"}

_CSS = """
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
html, body, [class*="css"], .stMarkdown, .stButton button, input, textarea, select {
    font-family: 'Pretendard', -apple-system, 'Malgun Gothic', sans-serif !important;
}
.block-container { padding-top: 2rem; max-width: 1280px; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #0F172A 0%, #1E1B4B 100%); }
[data-testid="stSidebar"] * { color: #E2E8F0 !important; }
[data-testid="stSidebarNav"] a[aria-current="page"] { background: rgba(99,102,241,.35); border-radius: 8px; }

.cm-hero {
    background: radial-gradient(circle at 85% 20%, rgba(245,158,11,.35), transparent 40%),
                linear-gradient(135deg, #0F172A 0%, #312E81 60%, #4F46E5 100%);
    border-radius: 20px; padding: 2.2rem 2.4rem; color: #fff; margin-bottom: 1.4rem;
    box-shadow: 0 20px 40px -20px rgba(49,46,129,.6);
}
.cm-hero .eyebrow { letter-spacing: .25em; font-size: .75rem; font-weight: 700; color: #FCD34D; }
.cm-hero h1 { color: #fff; font-size: 2.1rem; font-weight: 800; margin: .35rem 0 .5rem; padding: 0; }
.cm-hero p { color: #C7D2FE; font-size: 1rem; margin: 0; line-height: 1.6; }

.cm-metric { background: #fff; border: 1px solid #E2E8F0; border-radius: 16px; padding: 1.1rem 1.3rem;
             box-shadow: 0 1px 2px rgba(15,23,42,.04); }
.cm-metric .label { color: #64748B; font-size: .82rem; font-weight: 600; }
.cm-metric .value { color: #0F172A; font-size: 1.9rem; font-weight: 800; line-height: 1.2; margin-top: .2rem; }
.cm-metric .sub { color: #94A3B8; font-size: .78rem; }

.cm-card { background: #fff; border: 1px solid #E2E8F0; border-radius: 16px; padding: 1.1rem 1.2rem;
           box-shadow: 0 1px 3px rgba(15,23,42,.05); height: 100%; transition: box-shadow .2s, transform .2s; }
.cm-card:hover { box-shadow: 0 12px 24px -12px rgba(79,70,229,.35); transform: translateY(-2px); }
.cm-card .name { font-weight: 800; font-size: 1.08rem; color: #0F172A; }
.cm-card .meta { color: #64748B; font-size: .83rem; margin-top: .1rem; }
.cm-card .desc { color: #475569; font-size: .85rem; margin-top: .55rem; line-height: 1.5; }
.cm-row { display: flex; gap: .9rem; align-items: center; }

.cm-chip { display: inline-block; padding: .16rem .6rem; margin: .15rem .2rem .15rem 0; border-radius: 999px;
           font-size: .74rem; font-weight: 600; background: #EEF2FF; color: #4338CA; }
.cm-chip.amber { background: #FEF3C7; color: #92400E; }
.cm-chip.green { background: #D1FAE5; color: #065F46; }
.cm-chip.gray { background: #F1F5F9; color: #475569; }
.cm-badge { display: inline-block; padding: .18rem .65rem; border-radius: 999px; font-size: .72rem;
            font-weight: 700; color: #fff; }

.cm-avatar { border-radius: 50%; display: flex; align-items: center; justify-content: center;
             color: #fff; font-weight: 800; flex-shrink: 0; object-fit: cover; }

.cm-rank { background: #fff; border: 1px solid #E2E8F0; border-radius: 18px; padding: 1.2rem 1.4rem;
           margin-bottom: .4rem; box-shadow: 0 1px 3px rgba(15,23,42,.05); }
.cm-rank.top { border: 2px solid #F59E0B; box-shadow: 0 16px 32px -18px rgba(245,158,11,.6); }
.cm-rank .no { font-size: 1.6rem; font-weight: 900; color: #CBD5E1; width: 2.4rem; text-align: center; }
.cm-rank.top .no { color: #F59E0B; }
.cm-total { font-size: 2.1rem; font-weight: 900; color: #4F46E5; line-height: 1; }
.cm-grade { font-size: .75rem; font-weight: 800; color: #fff; background: #4F46E5; border-radius: 6px;
            padding: .1rem .4rem; margin-left: .35rem; vertical-align: middle; }

.cm-bar { margin: .32rem 0; }
.cm-bar .top { display: flex; justify-content: space-between; font-size: .78rem; color: #475569; }
.cm-bar .track { background: #F1F5F9; border-radius: 999px; height: 8px; overflow: hidden; margin-top: .15rem; }
.cm-bar .fill { height: 100%; border-radius: 999px; }

.cm-reason { background: linear-gradient(135deg, #EEF2FF, #FDF4FF); border-left: 4px solid #6366F1;
             border-radius: 10px; padding: .85rem 1rem; color: #1E293B; font-size: .9rem; line-height: 1.65; }
.cm-section { font-size: 1.2rem; font-weight: 800; color: #0F172A; margin: 1.4rem 0 .6rem; }
.cm-notice { background: #FFFBEB; border: 1px solid #FDE68A; color: #92400E; border-radius: 10px;
             padding: .55rem .9rem; font-size: .8rem; margin-bottom: 1rem; }
.cm-kv { display: grid; grid-template-columns: 110px 1fr; gap: .35rem .8rem; font-size: .88rem; }
.cm-kv .k { color: #64748B; font-weight: 600; }
.cm-kv .v { color: #0F172A; }
div.stButton > button[kind="primary"] { background: linear-gradient(135deg, #4F46E5, #7C3AED); border: 0; }
div.stButton > button[kind="tertiary"] { color: #4F46E5; font-size: 1.15rem; padding: .1rem .35rem; min-height: 0; }
div.stButton > button[kind="tertiary"]:hover { background: #EEF2FF; border-radius: 8px; }
.cm-chatres { background:#fff; border:1px solid #E2E8F0; border-radius:12px; padding:.55rem .8rem; margin:.3rem 0; }
.cm-chatres.top { border:1.5px solid #F59E0B; }
/* 사이드바 열기/닫기 아이콘: << >> 대신 ☰ (가로 막대 3개), 항상 표시 */
[data-testid="stSidebarCollapseButton"], [data-testid="stSidebarCollapseButton"] * { visibility: visible !important; }
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"],
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] { font-size: 0 !important; line-height: 0; }
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"]::before,
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::before {
    content: "menu"; font-family: "Material Symbols Rounded"; font-size: 1.75rem; line-height: 1;
    font-feature-settings: "liga"; -webkit-font-feature-settings: "liga"; display: inline-block; }
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"]::before { color: #312E81; }
.cm-cond { background:#F8FAFC; border:1px solid #E2E8F0; border-radius:12px; padding:.8rem 1rem; }
</style>
"""


def setup_page(title: str, icon: str = "🎬", page_path: str = "pages/home.py") -> None:
    """모든 페이지 공통: 페이지 설정 + DB 자동 생성 + 스타일 주입 + 사이드바 + 방문 기록."""
    st.set_page_config(page_title=f"{title} · CASTING MATCH", page_icon=icon, layout="wide")
    init_db()
    st.markdown(_CSS, unsafe_allow_html=True)
    _track_page(page_path)
    with st.sidebar:
        st.markdown("### 🎬 CASTING MATCH")
        st.caption("AI 기반 배우-작품 캐스팅 매칭 플랫폼")
        st.divider()
        st.caption("⚠️ " + VIRTUAL_NOTICE)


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
    target = stack.pop() if stack else "pages/home.py"
    st.switch_page(target)


ACTOR_PAGE = "pages/1_배우관리.py"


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
    color = STATUS_COLORS.get(status, "#64748B")
    return f'<span class="cm-badge" style="background:{color}">{esc(status)}</span>'


def _avatar_color(name: str) -> str:
    palette = ["#6366F1", "#8B5CF6", "#EC4899", "#F43F5E", "#F59E0B", "#10B981", "#0EA5E9", "#14B8A6"]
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
            f'background:linear-gradient(135deg,{color},#1E1B4B)">{initial}</div>')


def score_bars(scores: dict) -> str:
    rows = []
    for key, label in SCORE_LABELS.items():
        v = float(scores.get(key, 0))
        rows.append(
            f'<div class="cm-bar"><div class="top"><span>{label} <small style="color:#94A3B8">'
            f'({WEIGHTS[key] * 100:.0f}%)</small></span><b>{v:.0f}</b></div>'
            f'<div class="track"><div class="fill" style="width:{v:.0f}%;background:{SCORE_COLORS[key]}">'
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
        ("요구 특기", chips(project.get("required_skills", ""), "green") or "<span style='color:#94A3B8'>없음</span>"),
        ("캐릭터 설명", esc(project.get("character_description") or "-")),
        ("모집 상태", status_badge(project["status"])),
        ("등록일", esc(project.get("created_at", ""))),
    ])


def html_block(content: str) -> None:
    st.markdown(compact(content), unsafe_allow_html=True)
