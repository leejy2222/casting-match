"""작품 관리: 작품·모집 배역 등록, 목록, 상세, 수정, 삭제."""
import pandas as pd
import streamlit as st

from models import casting as casting_model
from models import project as project_model
from utils import ui
from utils.helpers import (GENRES, PROJECT_GENDERS, PROJECT_STATUSES, SKILL_SUGGESTIONS,
                           STYLE_SUGGESTIONS, join_tags, split_tags)

ui.setup_page("작품 관리", "🎞️", "views/2_작품관리.py")

ss = st.session_state
ss.setdefault("project_detail", None)
ss.setdefault("project_flash", None)


def close_project_detail() -> bool:
    if not ss.project_detail:
        return False
    ss.project_detail = None
    return True


ui.page_back(close_project_detail)
ui.hero("PROJECTS & ROLES", "작품 관리", "작품과 모집 배역을 등록하고 모집 조건을 관리합니다.")
if ss.project_flash:
    st.success(ss.project_flash)
    ss.project_flash = None


def _tags(label, options, default, key, required=False):
    current = split_tags(default)
    merged = list(dict.fromkeys(options + current))
    return join_tags(st.multiselect(label + (" *" if required else ""), merged, default=current,
                                    key=key, accept_new_options=True,
                                    help="목록에 없으면 직접 입력 후 Enter"))


def project_form(prefix: str, p: dict | None = None) -> dict:
    p = p or {}
    c1, c2, c3 = st.columns([2, 1, 2])
    title = c1.text_input("작품명 *", p.get("title", ""), key=f"{prefix}_title")
    genre = c2.selectbox("작품 장르 *", GENRES, key=f"{prefix}_genre",
                         index=GENRES.index(p["genre"]) if p.get("genre") in GENRES else 0)
    company = c3.text_input("제작사", p.get("production_company", ""), key=f"{prefix}_company")
    c4, c5, c6 = st.columns([2, 2, 1])
    role = c4.text_input("모집 배역명 *", p.get("role_name", ""), key=f"{prefix}_role")
    ages = c5.slider("희망 연령대 *", 1, 90, (int(p.get("age_min") or 20), int(p.get("age_max") or 35)),
                     key=f"{prefix}_ages")
    min_exp = c6.number_input("최소 경력(년)", 0, 60, int(p.get("min_experience") or 0), key=f"{prefix}_exp")
    c7, c8 = st.columns(2)
    gender = c7.radio("희망 성별", PROJECT_GENDERS, horizontal=True, key=f"{prefix}_gender",
                      index=PROJECT_GENDERS.index(p["gender"]) if p.get("gender") in PROJECT_GENDERS else 0)
    status = c8.radio("모집 상태", PROJECT_STATUSES, horizontal=True, key=f"{prefix}_status",
                      index=PROJECT_STATUSES.index(p["status"]) if p.get("status") in PROJECT_STATUSES else 0)
    style = _tags("요구하는 연기 스타일", STYLE_SUGGESTIONS, p.get("required_style", ""), f"{prefix}_style", True)
    skills = _tags("요구 특기", SKILL_SUGGESTIONS, p.get("required_skills", ""), f"{prefix}_skills")
    desc = st.text_area("캐릭터 설명", p.get("character_description", ""), key=f"{prefix}_desc", height=110,
                        placeholder="캐릭터의 성격, 배경, 주요 장면 등을 구체적으로 적을수록 매칭 정확도가 올라갑니다.")
    return dict(title=title, genre=genre, production_company=company, role_name=role,
                age_min=ages[0], age_max=ages[1], gender=gender, status=status, min_experience=min_exp,
                required_style=style, required_skills=skills, character_description=desc)


def render_detail(project_id: int) -> None:
    p = project_model.get_project(project_id)
    if p is None:
        ss.project_detail = None
        st.warning("작품 정보를 찾을 수 없습니다.")
        return
    b1, b2, _ = st.columns([0.3, 1.6, 6], vertical_alignment="center")
    with b1:
        if ui.back_button("project_detail_back", "작품 목록으로 돌아가기"):
            close_project_detail()
            st.rerun()
    if b2.button("✨ 이 작품으로 매칭", type="primary"):
        ss.match_project_id = project_id
        st.switch_page("views/3_AI캐스팅매칭.py")

    left, right = st.columns([3, 2], gap="large")
    with left:
        ui.section("모집 조건")
        ui.html_block(ui.project_profile_html(p))
    with right:
        ui.section("최근 추천 배우")
        latest = casting_model.get_results_by_project(project_id)
        if latest:
            for r in latest:
                row_col, btn_col = st.columns([3, 1.5], vertical_alignment="center")
                with row_col:
                    ui.html_block(f'<div class="cm-row" style="margin:.35rem 0">'
                                  f'{ui.avatar(r["actor_name"], r["actor_image"], 36)}'
                                  f'<div style="flex:1"><b>{r["rank"]}위 {ui.esc(r["actor_name"])}</b>'
                                  f'<div style="font-size:.78rem;color:#8A8A8A">{r["actor_age"]}세 · '
                                  f'{ui.esc(r["actor_genres"])}</div></div>'
                                  f'<b style="color:#111111">{r["total_score"]:.1f}</b></div>')
                with btn_col:
                    ui.actor_profile_button(r["actor_id"], r["actor_name"], f"pj_prof_{r['match_id']}",
                                            "views/2_작품관리.py", label="프로필")
            st.caption(f"매칭 일시: {latest[0]['matched_at']}")
        else:
            st.info("아직 매칭을 실행하지 않았습니다.")

    t_edit, t_del = st.tabs(["✏️ 정보 수정", "🗑️ 삭제"])
    with t_edit:
        with st.form(f"edit_p_{project_id}"):
            data = project_form(f"editp{project_id}", p)
            if st.form_submit_button("수정 내용 저장", type="primary"):
                try:
                    project_model.update_project(project_id, data)
                    ss.project_flash = f"'{data['title']}' 작품 정보가 수정되었습니다."
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
    with t_del:
        st.warning("삭제하면 이 작품의 매칭 기록도 함께 삭제되며 되돌릴 수 없습니다.")
        ok = st.checkbox(f"'{p['title']}' 작품을 삭제합니다.", key=f"del_p_{project_id}")
        if st.button("작품 삭제", type="primary", disabled=not ok):
            project_model.delete_project(project_id)
            ss.project_detail = None
            ss.project_flash = f"'{p['title']}' 작품이 삭제되었습니다."
            st.rerun()


def render_list() -> None:
    with st.container(border=True, key="card_project_filter"):
        f1, f2, f3 = st.columns([3, 1.5, 1.5])
        kw = f1.text_input("검색", placeholder="작품명 또는 배역명")
        status = f2.selectbox("모집 상태", ["전체"] + PROJECT_STATUSES)
        genre = f3.selectbox("장르", ["전체"] + GENRES)
    projects = project_model.list_projects(keyword=kw, status=None if status == "전체" else status,
                                           genre=None if genre == "전체" else genre)
    st.markdown(f"**작품 {len(projects)}편**")
    if not projects:
        st.info("조건에 맞는 작품이 없습니다.")
        return
    for i in range(0, len(projects), 3):
        for col, p in zip(st.columns(3), projects[i:i + 3]):
            with col:
                ui.html_block(ui.project_card(p))
                c1, c2 = st.columns(2)
                if c1.button("상세 보기", key=f"pd_{p['project_id']}", width="stretch"):
                    ss.project_detail = p["project_id"]
                    st.rerun()
                if c2.button("매칭 실행", key=f"pm_{p['project_id']}", width="stretch"):
                    ss.match_project_id = p["project_id"]
                    st.switch_page("views/3_AI캐스팅매칭.py")
                st.caption(f"매칭 {p['match_runs']}회 · 등록 {p['created_at'][:10]}")

    with st.expander("표로 보기"):
        df = pd.DataFrame(projects)[["project_id", "title", "genre", "role_name", "age_min", "age_max",
                                     "gender", "min_experience", "status", "created_at"]]
        df.columns = ["ID", "작품명", "장르", "배역", "최소연령", "최대연령", "성별", "최소경력", "상태", "등록일"]
        st.dataframe(df, hide_index=True, width="stretch")


def render_register() -> None:
    with st.form("register_project", clear_on_submit=True):
        st.markdown("##### 신규 작품 · 모집 배역 입력")
        data = project_form("newp")
        if st.form_submit_button("작품 등록", type="primary", width="stretch"):
            try:
                new_id = project_model.create_project(data)
                ss.project_flash = f"'{data['title']}' 작품이 등록되었습니다. (ID {new_id})"
                ss.project_detail = new_id
                st.rerun()
            except ValueError as e:
                st.error(str(e))


tab_list, tab_new = st.tabs(["📋 작품 목록", "➕ 작품 등록"])
with tab_list:
    if ss.project_detail:
        render_detail(ss.project_detail)
    else:
        render_list()
with tab_new:
    render_register()
