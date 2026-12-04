"""AI 캐스팅 매칭: 작품 선택 → 매칭 실행 → TOP 5 추천 · 시각화 · 추천 이유."""
import streamlit as st

from models import project as project_model
from services import ai_service
from services.recommendation_service import run_matching
from utils import charts, ui

ui.setup_page("AI 캐스팅 매칭", "✨")
ui.hero("AI CASTING MATCH", "AI 캐스팅 매칭",
        "작품의 캐릭터 조건과 배우 데이터를 TF-IDF·코사인 유사도로 분석해 최적의 배우 TOP 5를 추천합니다.")

ss = st.session_state
ss.setdefault("match_output", None)

projects = project_model.list_projects()
if not projects:
    st.warning("등록된 작품이 없습니다. 먼저 작품을 등록하세요.")
    st.page_link("pages/2_작품관리.py", label="작품 관리로 이동", icon="🎞️")
    st.stop()

ids = [p["project_id"] for p in projects]
labels = {p["project_id"]: f"[{p['status']}] {p['title']} — {p['role_name']}" for p in projects}
default_id = ss.get("match_project_id")
index = ids.index(default_id) if default_id in ids else 0

# ---------------------------------------------------------------- 1. 작품 선택
left, right = st.columns([3, 2], gap="large")
with left:
    ui.section("① 작품 선택")
    project_id = st.selectbox("매칭할 작품 · 배역", ids, index=index, format_func=labels.get)
    ss.match_project_id = project_id
    project = project_model.get_project(project_id)
    with st.container(border=True):
        ui.html_block(ui.project_profile_html(project))

with right:
    ui.section("② 매칭 실행")
    with st.container(border=True):
        ai_ok = ai_service.is_available()
        use_ai = st.toggle("생성형 AI로 추천 이유 작성", value=ai_ok, disabled=not ai_ok,
                           help="OPENAI_API_KEY가 설정된 경우에만 사용할 수 있습니다.")
        if not ai_ok:
            st.caption("🔌 OpenAI API 키가 없어 **템플릿 기반 추천 이유**를 사용합니다. 매칭 기능은 동일하게 작동합니다.")
        if project["status"] != "모집중":
            st.caption(f"ℹ️ 이 작품은 현재 '{project['status']}' 상태입니다. 매칭은 가능합니다.")
        st.markdown("**평가 가중치** · 연기 스타일 30% · 장르 25% · 나이 20% · 경력 15% · 특기 10%")
        if project["gender"] != "무관":
            st.caption(f"희망 성별이 '{project['gender']}'(으)로 지정되어 해당 성별 배우만 후보가 됩니다.")
        run = st.button("✨ AI 매칭 실행", type="primary", width="stretch")

    if run:
        with st.spinner("배우 데이터를 분석하는 중입니다..."):
            ss.match_output = run_matching(project_id, use_ai=use_ai, save=True)
        if use_ai and ai_service.last_error():
            st.warning("일부 추천 이유는 AI 호출 오류로 템플릿으로 대체되었습니다.")

out = ss.match_output
if not out or out["project"]["project_id"] != project_id:
    st.info("작품을 선택하고 **AI 매칭 실행** 버튼을 누르면 추천 결과가 표시됩니다.")
    st.stop()

results = out["results"]
if not results:
    st.warning("조건에 맞는 후보 배우가 없습니다. 희망 성별 등 조건을 확인하세요.")
    st.stop()

st.success(f"후보 배우 {out['candidate_count']}명을 분석해 TOP {len(results)}를 추천했습니다. "
           f"결과가 매칭 기록에 저장되었습니다. (실행 ID: {out['run_id']})")

# ---------------------------------------------------------------- 3. 시각화
ui.section("③ 적합도 분석")
c1, c2 = st.columns([3, 2])
c1.plotly_chart(charts.stacked_contribution(results), width="stretch", config={"displayModeBar": False})
c2.plotly_chart(charts.radar(results), width="stretch", config={"displayModeBar": False})

# ---------------------------------------------------------------- 4. TOP 5
ui.section("④ 추천 배우 TOP 5")
for r in results:
    a = r["actor"]
    top = " top" if r["rank"] == 1 else ""
    src = "🤖 생성형 AI" if r["reason_source"] == "ai" else "📝 템플릿 분석"
    with st.container():
        ui.html_block(f"""
        <div class="cm-rank{top}">
          <div class="cm-row" style="gap:1.2rem;align-items:flex-start;flex-wrap:wrap">
            <div class="no">{r['rank']}</div>
            {ui.avatar(a['name'], a.get('profile_image'), 84)}
            <div style="flex:1;min-width:220px">
              <div style="font-size:1.35rem;font-weight:800">{ui.esc(a['name'])}
                {'<span class="cm-chip amber">BEST MATCH</span>' if r['rank'] == 1 else ''}</div>
              <div class="meta" style="color:#64748B;font-size:.85rem">{a['age']}세 · {ui.esc(a['gender'])} ·
                경력 {a['experience_years']}년</div>
              <div style="margin-top:.4rem">{ui.chips(a['genres'])}{ui.chips(a['acting_style'], 'amber')}</div>
              <div style="margin-top:.7rem" class="cm-reason"><b style="font-size:.78rem;color:#6366F1">
                추천 이유 · {src}</b><br>{ui.esc(r['reason'])}</div>
            </div>
            <div style="width:240px">
              <div style="text-align:right"><span style="color:#94A3B8;font-size:.8rem">최종 적합도</span><br>
                <span class="cm-total">{r['total']:.1f}</span>{ui.grade_html(r['total'])}</div>
              <div style="margin-top:.6rem">{ui.score_bars(r['scores'])}</div>
            </div>
          </div>
        </div>""")
        with st.expander(f"{a['name']} 상세 프로필 · 분석 근거"):
            p1, p2 = st.columns([3, 2])
            p1.markdown(ui.actor_profile_html(a), unsafe_allow_html=True)
            d = r["details"]
            p2.markdown(
                f"- 일치한 연기 스타일: **{', '.join(d['matched_styles']) or '없음'}**\n"
                f"- 부족한 연기 스타일: {', '.join(d['missing_styles']) or '없음'}\n"
                f"- 일치한 특기: **{', '.join(d['matched_skills']) or '없음'}**\n"
                f"- 장르 정확 일치: {'예' if d['genre_exact'] else '아니오'}\n"
                f"- 캐릭터 설명 TF-IDF 유사도: `{d['style_similarity']:.3f}`\n"
                f"- 특기 TF-IDF 유사도: `{d['skill_similarity']:.3f}`")
