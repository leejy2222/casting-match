"""CASTING MATCH - HOME (메인 대시보드).

실행은 루트의 app.py에서: python -m streamlit run app.py
"""
import pandas as pd
import streamlit as st

from models import actor as actor_model
from models import casting as casting_model
from models import project as project_model
from services import ai_service
from utils import charts, ui

ui.setup_page("HOME", "🎬", "views/home.py")
ui.page_back()

ui.hero(
    "AI CASTING PLATFORM",
    "작품에 꼭 맞는 배우를, 데이터로 찾다",
    "캐릭터 조건을 입력하면 배우의 나이·장르·연기 스타일·경력·특기를 AI가 분석해 "
    "가장 적합한 배우 TOP 5를 추천합니다.",
)
ui.notice()

# ---------------------------------------------------------------- 지표
n_actors = actor_model.count_actors()
n_projects = project_model.count_projects()
n_open = project_model.count_projects(status="모집중")
n_runs = casting_model.count_runs()

cols = st.columns(4)
cards = [
    ("등록 배우", f"{n_actors}명", "배우 데이터베이스"),
    ("등록 작품", f"{n_projects}편", f"모집중 {n_open}편"),
    ("매칭 실행", f"{n_runs}회", "누적 AI 매칭 기록"),
    ("추천 이유 생성", "생성형 AI" if ai_service.is_available() else "템플릿 엔진",
     "OpenAI API 연결됨" if ai_service.is_available() else "API 키 없이도 매칭 정상 작동"),
]
for col, (label, value, sub) in zip(cols, cards):
    col.markdown(ui.metric_card(label, value, sub), unsafe_allow_html=True)

# ---------------------------------------------------------------- 바로가기
ui.section("주요 기능 바로가기")
links = [
    ("views/1_배우관리.py", "배우 관리", "🎭", "배우 등록·검색·프로필 관리"),
    ("views/2_작품관리.py", "작품 관리", "🎞️", "작품과 모집 배역 등록"),
    ("views/3_AI캐스팅매칭.py", "AI 캐스팅 매칭", "✨", "조건 분석 후 TOP 5 추천"),
    ("views/4_매칭기록.py", "매칭 기록", "🗂️", "과거 추천 결과 조회"),
]
for i, (col, (page, label, icon, desc)) in enumerate(zip(st.columns(4), links)):
    with col.container(border=True, key=f"card_link_{i}"):
        st.page_link(page, label=f"**{label}**", icon=icon)
        st.caption(desc)

# ---------------------------------------------------------------- 최근 매칭 / 장르 분포
left, right = st.columns([3, 2], gap="large")
with left:
    ui.section("최근 매칭 기록")
    runs = casting_model.list_runs(limit=8)
    if runs:
        df = pd.DataFrame(runs)[["matched_at", "project_title", "role_name", "top_actor", "best_score",
                                 "result_count"]]
        df.columns = ["매칭 일시", "작품", "배역", "1순위 배우", "최고 점수", "추천 수"]
        st.dataframe(df, hide_index=True, width="stretch",
                     column_config={"최고 점수": st.column_config.ProgressColumn(
                         "최고 점수", min_value=0, max_value=100, format="%.1f")})
    else:
        st.info("아직 매칭 기록이 없습니다. **AI 캐스팅 매칭** 메뉴에서 첫 매칭을 실행해 보세요.")
        st.page_link("views/3_AI캐스팅매칭.py", label="AI 캐스팅 매칭 시작하기 →", icon="✨")

    ui.section("모집중인 작품")
    open_projects = project_model.list_projects(status="모집중")[:3]
    for col, p in zip(st.columns(3), open_projects):
        col.markdown(ui.project_card(p), unsafe_allow_html=True)

with right:
    ui.section("배우 데이터 현황")
    dist = actor_model.genre_distribution()
    if dist:
        st.plotly_chart(charts.genre_bar(dist), width="stretch", config={"displayModeBar": False})
    ui.section("매칭 평가 기준")
    st.markdown(
        """
| 평가 항목 | 가중치 | 분석 방법 |
|---|---:|---|
| 연기 스타일 | **30%** | 스타일 태그 충족률 + TF-IDF 코사인 유사도 |
| 전문 장르 | **25%** | 일치 100점 / 연관 장르 60점 |
| 나이 | **20%** | 희망 연령대 내 100점, 1세 벗어날 때마다 -12점 |
| 연기 경력 | **15%** | 요구 경력 대비 충족 비율 |
| 특기 | **10%** | 요구 특기 충족률 + 텍스트 유사도 |
"""
    )
