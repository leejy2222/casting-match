"""매칭 기록: 실행 기록 · 작품별 이력 · 배우별 이력."""
import pandas as pd
import streamlit as st

from models import actor as actor_model
from models import casting as casting_model
from models import project as project_model
from utils import charts, ui

ui.setup_page("매칭 기록", "🗂️", "views/4_매칭기록.py")
ss = st.session_state
ss.setdefault("runs_table_ver", 0)
ui.page_back()
ui.hero("MATCH HISTORY", "매칭 기록", "저장된 AI 매칭 결과를 실행별·작품별·배우별로 조회합니다.")

SCORE_COLS = {"rank": "순위", "actor_name": "배우", "total_score": "적합도", "age_score": "나이",
              "genre_score": "장르", "style_score": "스타일", "experience_score": "경력",
              "skill_score": "특기", "reason": "추천 이유"}
PROGRESS = st.column_config.ProgressColumn("적합도", min_value=0, max_value=100, format="%.1f")


def result_table(rows: list[dict], extra: dict | None = None) -> None:
    cols = {**(extra or {}), **SCORE_COLS}
    df = pd.DataFrame(rows)[list(cols)].rename(columns=cols)
    st.dataframe(df, hide_index=True, width="stretch", column_config={"적합도": PROGRESS})


tab_runs, tab_project, tab_actor = st.tabs(["🕒 전체 실행 기록", "🎞️ 작품별 이력", "🎭 배우별 이력"])

with tab_runs:
    runs = casting_model.list_runs()
    if not runs:
        st.info("저장된 매칭 기록이 없습니다.")
        st.page_link("views/3_AI캐스팅매칭.py", label="AI 캐스팅 매칭 실행하기", icon="✨")
    else:
        df = pd.DataFrame(runs)[["run_id", "matched_at", "project_title", "role_name", "top_actor",
                                 "best_score", "result_count", "reason_source"]]
        df["reason_source"] = df["reason_source"].map({"ai": "생성형 AI", "template": "템플릿"})
        df.columns = ["실행 ID", "매칭 일시", "작품", "배역", "1순위", "최고 점수", "추천 수", "추천 이유"]
        st.caption(f"총 {len(runs)}회 실행 · 행을 선택하면 상세 결과를 볼 수 있습니다.")
        event = st.dataframe(df, hide_index=True, width="stretch", on_select="rerun",
                             selection_mode="single-row", key=f"runs_table_{ss.runs_table_ver}",
                             column_config={"최고 점수": st.column_config.ProgressColumn(
                                 "최고 점수", min_value=0, max_value=100, format="%.1f")})
        if event.selection.rows:
            run_id = df.iloc[event.selection.rows[0]]["실행 ID"]
            rows = casting_model.get_run(run_id)
            hb, ht = st.columns([0.05, 0.95], vertical_alignment="center")
            with hb:
                if ui.back_button("run_detail_back", "선택 해제하고 기록 목록으로"):
                    ss.runs_table_ver += 1
                    st.rerun()
            with ht:
                ui.section(f"{rows[0]['project_title']} · {rows[0]['role_name']}  ({rows[0]['matched_at']})")
            result_table(rows)
            with st.expander("이 실행 기록 삭제"):
                if st.button("삭제", key=f"del_{run_id}", type="primary"):
                    casting_model.delete_run(run_id)
                    ss.runs_table_ver += 1
                    st.rerun()

with tab_project:
    projects = project_model.list_projects()
    if not projects:
        st.info("등록된 작품이 없습니다.")
    else:
        pid = st.selectbox("작품 선택", [p["project_id"] for p in projects],
                           format_func={p["project_id"]: f"{p['title']} — {p['role_name']} "
                                        f"(매칭 {p['match_runs']}회)" for p in projects}.get)
        mode = st.radio("조회 범위", ["최근 추천 배우", "전체 이력"], horizontal=True)
        rows = casting_model.get_results_by_project(pid, latest_only=(mode == "최근 추천 배우"))
        if not rows:
            st.info("이 작품의 매칭 기록이 없습니다.")
        elif mode == "최근 추천 배우":
            st.caption(f"매칭 일시: {rows[0]['matched_at']}")
            cols = st.columns(len(rows))
            for col, r in zip(cols, rows):
                col.markdown(f'<div class="cm-card" style="text-align:center">'
                             f'<div style="display:flex;justify-content:center">{ui.avatar(r["actor_name"], r["actor_image"], 64)}</div>'
                             f'<div class="name" style="margin-top:.4rem">{r["rank"]}위 {ui.esc(r["actor_name"])}</div>'
                             f'<div class="cm-total" style="font-size:1.5rem;margin-top:.3rem">{r["total_score"]:.1f}</div>'
                             f'</div>', unsafe_allow_html=True)
                with col:
                    ui.actor_profile_button(r["actor_id"], r["actor_name"], f"hist_prof_{r['match_id']}",
                                            "views/4_매칭기록.py", label="프로필")
            result_table(rows)
        else:
            result_table(rows, {"matched_at": "매칭 일시"})

with tab_actor:
    actors = actor_model.list_actors()
    if not actors:
        st.info("등록된 배우가 없습니다.")
    else:
        aid = st.selectbox("배우 선택", [a["actor_id"] for a in actors],
                           format_func={a["actor_id"]: f"{a['name']} ({a['age']}세, {a['gender']})"
                                        for a in actors}.get)
        history = casting_model.get_history_by_actor(aid)
        if not history:
            st.info("이 배우는 아직 추천된 이력이 없습니다.")
        else:
            m1, m2, m3 = st.columns(3)
            m1.markdown(ui.metric_card("추천 횟수", f"{len(history)}회"), unsafe_allow_html=True)
            m2.markdown(ui.metric_card("평균 적합도", f"{sum(h['total_score'] for h in history) / len(history):.1f}"),
                        unsafe_allow_html=True)
            m3.markdown(ui.metric_card("1순위 추천", f"{sum(1 for h in history if h['rank'] == 1)}회"),
                        unsafe_allow_html=True)
            st.plotly_chart(charts.history_line(history), width="stretch",
                            config={"displayModeBar": False})
            cols = {"matched_at": "매칭 일시", "project_title": "작품", "role_name": "배역"}
            df = pd.DataFrame(history)[list(cols) + ["rank", "total_score", "reason"]]
            df.columns = list(cols.values()) + ["순위", "적합도", "추천 이유"]
            st.dataframe(df, hide_index=True, width="stretch", column_config={"적합도": PROGRESS})
