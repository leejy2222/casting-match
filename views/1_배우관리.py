"""배우 관리: 목록·검색·상세·수정·삭제·등록."""
import pandas as pd
import streamlit as st

from models import actor as actor_model
from models import casting as casting_model
from utils import charts, ui
from utils.helpers import (ACTOR_GENDERS, GENRES, SKILL_SUGGESTIONS, STYLE_SUGGESTIONS, delete_image,
                           join_tags, save_uploaded_image, split_tags)

ui.setup_page("배우 관리", "🎭", "views/1_배우관리.py")

PAGE_SIZE = 12
ss = st.session_state
ss.setdefault("actor_detail", None)
ss.setdefault("actor_flash", None)
ss.setdefault("actor_table_ver", 0)


def close_actor_detail() -> bool:
    """상세 화면을 닫는다 (표 선택 상태도 초기화). 열려 있었으면 True.

    다른 페이지(추천 결과 등)에서 상세 프로필로 들어왔다면 그 페이지로 돌아간다.
    """
    if not ss.actor_detail:
        return False
    ss.actor_detail = None
    ss.actor_table_ver += 1
    if ss.get("actor_detail_from"):
        ss.actor_detail_from = None
        ui.go_back_page()
    return True


ui.page_back(close_actor_detail)
ui.hero("ACTOR DATABASE", "배우 관리", "배우 프로필을 등록·검색하고 상세 정보와 매칭 이력을 확인합니다.")

if ss.actor_flash:
    st.success(ss.actor_flash)
    ss.actor_flash = None


def _tag_input(label: str, options: list[str], default: str, key: str, help_text: str = "") -> str:
    """추천 태그 선택 + 직접 입력을 합친 결과."""
    current = split_tags(default)
    merged = list(dict.fromkeys(options + current))
    picked = st.multiselect(label, merged, default=[t for t in current if t in merged], key=f"{key}_ms",
                            help=help_text, accept_new_options=True)
    return join_tags(picked)


def actor_form(prefix: str, actor: dict | None = None):
    """등록/수정 공용 폼 입력. (data, uploaded_file) 반환."""
    a = actor or {}
    c1, c2, c3 = st.columns(3)
    name = c1.text_input("이름 *", a.get("name", ""), key=f"{prefix}_name")
    age = c2.number_input("나이 *", 1, 120, int(a.get("age") or 25), key=f"{prefix}_age")
    gender = c3.radio("성별 *", ACTOR_GENDERS, horizontal=True, key=f"{prefix}_gender",
                      index=ACTOR_GENDERS.index(a["gender"]) if a.get("gender") in ACTOR_GENDERS else 0)
    c4, c5 = st.columns(2)
    height = c4.number_input("키 (cm)", 50.0, 250.0, float(a.get("height") or 170), step=1.0, key=f"{prefix}_h")
    exp = c5.number_input("연기 경력 (년)", 0, 80, int(a.get("experience_years") or 0), key=f"{prefix}_exp")
    genres = st.multiselect("전문 장르 *", GENRES, default=[g for g in split_tags(a.get("genres")) if g in GENRES],
                            key=f"{prefix}_genres")
    style = _tag_input("연기 스타일", STYLE_SUGGESTIONS, a.get("acting_style", ""), f"{prefix}_style",
                       "목록에 없으면 직접 입력 후 Enter")
    skills = _tag_input("특기", SKILL_SUGGESTIONS, a.get("skills", ""), f"{prefix}_skills",
                        "목록에 없으면 직접 입력 후 Enter")
    filmography = st.text_area("주요 출연작 (연기 경력)", a.get("filmography", ""), key=f"{prefix}_film",
                               placeholder="예) 영화 '○○'(2024) 주연, 드라마 '△△'(2022) 조연")
    intro = st.text_area("자기소개", a.get("introduction", ""), key=f"{prefix}_intro")
    upload = st.file_uploader("프로필 이미지", type=["png", "jpg", "jpeg", "webp"], key=f"{prefix}_img")
    data = dict(name=name, age=age, gender=gender, height=height, experience_years=exp,
                genres=join_tags(genres), acting_style=style, skills=skills,
                filmography=filmography, introduction=intro)
    return data, upload


# ================================================================ 상세 화면
def render_detail(actor_id: int) -> None:
    actor = actor_model.get_actor(actor_id)
    if actor is None:
        st.warning("배우 정보를 찾을 수 없습니다.")
        ss.actor_detail = None
        return
    back_help = "추천 결과로 돌아가기" if ss.get("actor_detail_from") else "배우 목록으로 돌아가기"
    if ui.back_button("actor_detail_back", back_help):
        close_actor_detail()
        st.rerun()

    head_l, head_r = st.columns([1, 3])
    with head_l:
        ui.html_block(f'<div style="display:flex;justify-content:center;padding:1rem">'
                      f'{ui.avatar(actor["name"], actor.get("profile_image"), 150)}</div>')
    with head_r:
        ui.html_block(f'<div style="font-size:1.8rem;font-weight:800">{ui.esc(actor["name"])}'
                      f' <span style="font-size:.9rem;color:#A5A5A5">#{actor["actor_id"]}</span></div>')
        ui.html_block(ui.actor_profile_html(actor))

    t_hist, t_edit, t_del = st.tabs(["📈 매칭 이력", "✏️ 정보 수정", "🗑️ 삭제"])
    with t_hist:
        history = casting_model.get_history_by_actor(actor_id)
        if history:
            st.plotly_chart(charts.history_line(history), width="stretch",
                            config={"displayModeBar": False})
            df = pd.DataFrame(history)[["matched_at", "project_title", "role_name", "rank", "total_score"]]
            df.columns = ["매칭 일시", "작품", "배역", "순위", "적합도"]
            st.dataframe(df, hide_index=True, width="stretch")
        else:
            st.info("아직 추천된 이력이 없습니다.")
    with t_edit:
        with st.form(f"edit_{actor_id}"):
            data, upload = actor_form(f"edit{actor_id}", actor)
            remove_img = st.checkbox("기존 프로필 이미지 삭제", disabled=not actor.get("profile_image"))
            if st.form_submit_button("수정 내용 저장", type="primary"):
                try:
                    if upload is not None:
                        data["profile_image"] = save_uploaded_image(upload.name, upload.getvalue())
                        delete_image(actor.get("profile_image"))
                    elif remove_img:
                        data["profile_image"] = None
                        delete_image(actor.get("profile_image"))
                    actor_model.update_actor(actor_id, data)
                    ss.actor_flash = f"'{data['name']}' 배우 정보가 수정되었습니다."
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
    with t_del:
        st.warning("삭제하면 이 배우의 매칭 기록도 함께 삭제되며 되돌릴 수 없습니다.")
        confirm = st.checkbox(f"'{actor['name']}' 배우를 삭제합니다.", key=f"del_ck_{actor_id}")
        if st.button("배우 삭제", type="primary", disabled=not confirm):
            actor_model.delete_actor(actor_id)
            delete_image(actor.get("profile_image"))
            close_actor_detail()
            ss.actor_flash = f"'{actor['name']}' 배우가 삭제되었습니다."
            st.rerun()


# ================================================================ 목록 화면
def render_list() -> None:
    with st.container(border=True, key="card_actor_filter"):
        f1, f2, f3, f4 = st.columns([2, 3, 1.4, 2.4])
        name = f1.text_input("이름 검색", placeholder="배우 이름")
        genres = f2.multiselect("장르 필터", GENRES, placeholder="전체 장르")
        gender = f3.selectbox("성별", ["전체"] + ACTOR_GENDERS)
        age_range = f4.slider("나이", 1, 90, (1, 90))
    actors = actor_model.list_actors(name=name, genres=genres, gender=None if gender == "전체" else gender,
                                     age_range=age_range)

    top_l, top_r = st.columns([3, 1])
    top_l.markdown(f"**검색 결과 {len(actors)}명**")
    view = top_r.radio("보기", ["카드", "표"], horizontal=True, label_visibility="collapsed")
    if not actors:
        st.info("조건에 맞는 배우가 없습니다.")
        return

    if view == "표":
        df = pd.DataFrame(actors)[["actor_id", "name", "age", "gender", "height", "experience_years",
                                   "genres", "acting_style", "skills"]]
        df.columns = ["ID", "이름", "나이", "성별", "키", "경력(년)", "전문 장르", "연기 스타일", "특기"]
        event = st.dataframe(df, hide_index=True, width="stretch", on_select="rerun",
                             selection_mode="single-row", key=f"actor_table_{ss.actor_table_ver}")
        st.caption("행을 선택하면 상세 프로필로 이동합니다.")
        if event.selection.rows:
            ss.actor_detail = int(df.iloc[event.selection.rows[0]]["ID"])
            ss.actor_detail_from = None
            st.rerun()
        return

    pages = max(1, -(-len(actors) // PAGE_SIZE))
    page = st.number_input("페이지", 1, pages, 1, key="actor_page") if pages > 1 else 1
    chunk = actors[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
    for i in range(0, len(chunk), 3):
        cols = st.columns(3)
        for col, actor in zip(cols, chunk[i:i + 3]):
            with col:
                ui.html_block(ui.actor_card(actor))
                if st.button("상세 프로필 보기", key=f"open_{actor['actor_id']}", width="stretch"):
                    ss.actor_detail = actor["actor_id"]
                    ss.actor_detail_from = None
                    st.rerun()
    if pages > 1:
        st.caption(f"{page} / {pages} 페이지")


# ================================================================ 등록 화면
def render_register() -> None:
    with st.form("register_actor", clear_on_submit=True):
        st.markdown("##### 신규 배우 정보 입력")
        data, upload = actor_form("new")
        if st.form_submit_button("배우 등록", type="primary", width="stretch"):
            try:
                if upload is not None:
                    data["profile_image"] = save_uploaded_image(upload.name, upload.getvalue())
                new_id = actor_model.create_actor(data)
                ss.actor_flash = f"'{data['name']}' 배우가 등록되었습니다. (ID {new_id})"
                ss.actor_detail = new_id
                ss.actor_detail_from = None
                st.rerun()
            except ValueError as e:
                st.error(str(e))


tab_list, tab_new = st.tabs(["📋 배우 목록 · 검색", "➕ 배우 등록"])
with tab_list:
    if ss.actor_detail:
        render_detail(ss.actor_detail)
    else:
        render_list()
with tab_new:
    render_register()
