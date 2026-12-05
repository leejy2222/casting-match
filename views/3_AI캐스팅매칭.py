"""AI 캐스팅 매칭.

탭 1) 등록 작품으로 매칭: 작품 선택 → 매칭 실행 → TOP 5 · 시각화 · 추천 이유 (결과 DB 저장)
탭 2) 챗봇으로 추천받기: 배역을 자연어로 설명 → 조건 해석 → TOP 5 추천, 대화로 조건 수정, 작품으로 저장 가능
"""
import streamlit as st

from models import project as project_model
from services import ai_service, chat_service
from services.recommendation_service import run_matching
from utils import charts, ui

PAGE = "views/3_AI캐스팅매칭.py"
ui.setup_page("AI 캐스팅 매칭", "✨", PAGE)

ss = st.session_state
ss.setdefault("match_output", None)
ss.setdefault("chat_messages", [])
ss.setdefault("chat_conditions", None)
ss.setdefault("chat_pending", None)
ss.setdefault("chat_saved", None)

ui.page_back()
ui.hero("AI CASTING MATCH", "AI 캐스팅 매칭",
        "등록된 작품으로 매칭하거나, 찾는 배역을 대화하듯 설명해 바로 추천받으세요. "
        "TF-IDF·코사인 유사도로 배우 데이터를 분석해 최적의 TOP 5를 찾아드립니다.")

AI_OK = ai_service.is_available()


# ================================================================ 공통: TOP 5 상세 카드
TAB_PROJECT, TAB_CHAT = "📋 등록 작품으로 매칭", "💬 챗봇으로 추천받기"


def render_result_cards(results: list[dict], key_prefix: str) -> None:
    for r in results:
        a = r["actor"]
        top = " top" if r["rank"] == 1 else ""
        src = "🤖 생성형 AI" if r["reason_source"] == "ai" else "📝 템플릿 분석"
        ui.html_block(f"""
        <div class="cm-rank{top}">
          <div class="cm-row" style="gap:1.2rem;align-items:flex-start;flex-wrap:wrap">
            <div class="no">{r['rank']}</div>
            {ui.avatar(a['name'], a.get('profile_image'), 84)}
            <div style="flex:1;min-width:220px">
              <div style="font-size:1.35rem;font-weight:800">{ui.esc(a['name'])}
                {'<span class="cm-chip amber">BEST MATCH</span>' if r['rank'] == 1 else ''}</div>
              <div class="meta" style="color:#7A6E96;font-size:.85rem">{a['age']}세 · {ui.esc(a['gender'])} ·
                경력 {a['experience_years']}년</div>
              <div style="margin-top:.4rem">{ui.chips(a['genres'])}{ui.chips(a['acting_style'], 'metal')}</div>
              <div style="margin-top:.7rem" class="cm-reason"><b style="font-size:.78rem;color:#65509A">
                추천 이유 · {src}</b><br>{ui.esc(r['reason'])}</div>
            </div>
            <div style="width:240px">
              <div style="text-align:right"><span style="color:#A99FC0;font-size:.8rem">최종 적합도</span><br>
                <span class="cm-total">{r['total']:.1f}</span>{ui.grade_html(r['total'])}</div>
              <div style="margin-top:.6rem">{ui.score_bars(r['scores'])}</div>
            </div>
          </div>
        </div>""")
        _, btn_col = st.columns([3, 1])
        with btn_col:
            ui.actor_profile_button(a["actor_id"], a["name"], f"{key_prefix}_prof_{a['actor_id']}", PAGE,
                                    label=f"{a['name']} 상세 프로필로 이동",
                                    extra_state={"match_tab": TAB_PROJECT})
        with st.expander(f"{a['name']} 분석 근거 · 프로필 요약"):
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


# ================================================================ 탭 1: 등록 작품으로 매칭
def render_project_matching() -> None:
    projects = project_model.list_projects()
    if not projects:
        st.warning("등록된 작품이 없습니다. 먼저 작품을 등록하거나 챗봇 탭을 이용하세요.")
        st.page_link("views/2_작품관리.py", label="작품 관리로 이동", icon="🎞️")
        return

    ids = [p["project_id"] for p in projects]
    labels = {p["project_id"]: f"[{p['status']}] {p['title']} — {p['role_name']}" for p in projects}
    default_id = ss.get("match_project_id")
    index = ids.index(default_id) if default_id in ids else 0

    left, right = st.columns([3, 2], gap="large")
    with left:
        ui.section("① 작품 선택")
        project_id = st.selectbox("매칭할 작품 · 배역", ids, index=index, format_func=labels.get)
        ss.match_project_id = project_id
        project = project_model.get_project(project_id)
        with st.container(border=True, key="card_match_project"):
            ui.html_block(ui.project_profile_html(project))

    with right:
        ui.section("② 매칭 실행")
        with st.container(border=True, key="card_match_run"):
            use_ai = st.toggle("생성형 AI로 추천 이유 작성", value=AI_OK, disabled=not AI_OK,
                               help="OPENAI_API_KEY가 설정된 경우에만 사용할 수 있습니다.")
            if not AI_OK:
                st.caption("🔌 OpenAI API 키가 없어 **템플릿 기반 추천 이유**를 사용합니다. 매칭 기능은 동일하게 작동합니다.")
            if project["status"] != "모집중":
                st.caption(f"ℹ️ 이 작품은 현재 '{project['status']}' 상태입니다. 매칭은 가능합니다.")
            st.markdown("**평가 가중치** · 연기 스타일 30% · 장르 25% · 나이 20% · 경력 15% · 특기 10%")
            if project["gender"] != "무관":
                st.caption(f"희망 성별이 '{project['gender']}'(으)로 지정되어 해당 성별 배우만 후보가 됩니다.")
            run = st.button("✨ AI 매칭 실행", type="primary", width="stretch")
            if run:
                ss.match_tab = TAB_PROJECT

        if run:
            with st.spinner("배우 데이터를 분석하는 중입니다..."):
                ss.match_output = run_matching(project_id, use_ai=use_ai, save=True)
            if use_ai and ai_service.last_error():
                st.warning("일부 추천 이유는 AI 호출 오류로 템플릿으로 대체되었습니다.")

    out = ss.match_output
    if not out or out["project"]["project_id"] != project_id:
        st.info("작품을 선택하고 **AI 매칭 실행** 버튼을 누르면 추천 결과가 표시됩니다.")
        return
    results = out["results"]
    if not results:
        st.warning("조건에 맞는 후보 배우가 없습니다. 희망 성별 등 조건을 확인하세요.")
        return

    b, msg = st.columns([0.05, 0.95], vertical_alignment="center")
    with b:
        if ui.back_button("back_results", "결과 닫고 작품 선택으로 돌아가기"):
            ss.match_output = None
            st.rerun()
    msg.success(f"후보 배우 {out['candidate_count']}명을 분석해 TOP {len(results)}를 추천했습니다. "
                f"결과가 매칭 기록에 저장되었습니다. (실행 ID: {out['run_id']})")

    ui.section("③ 적합도 분석")
    c1, c2 = st.columns([3, 2])
    c1.plotly_chart(charts.stacked_contribution(results), width="stretch", config={"displayModeBar": False},
                    key="proj_stack")
    c2.plotly_chart(charts.radar(results), width="stretch", config={"displayModeBar": False}, key="proj_radar")

    ui.section("④ 추천 배우 TOP 5")
    render_result_cards(results, "proj")


# ================================================================ 탭 2: 챗봇
EXAMPLES = [
    "30대 남자 형사, 카리스마 있고 액션 가능한 스릴러 배우",
    "20대 초반 여자 주인공, 순수하고 섬세한 감정 연기, 피아노 칠 수 있는 로맨스",
    "50대 엄마 역할인데 전라도 사투리 쓰는 코믹한 배우",
    "세자 역할, 승마랑 검술 되는 우아한 사극 배우 25~30살",
]


def _chat_result_row(r: dict) -> str:
    a = r["actor"]
    top = " top" if r["rank"] == 1 else ""
    return ui.compact(f"""
    <div class="cm-chatres{top}"><div class="cm-row" style="gap:.75rem">
      <div style="font-weight:900;color:{'#2E2548' if r['rank'] == 1 else '#A99FC0'};width:1.4rem">{r['rank']}</div>
      {ui.avatar(a['name'], a.get('profile_image'), 42)}
      <div style="flex:1"><b>{ui.esc(a['name'])}</b>
        <span style="color:#7A6E96;font-size:.8rem"> {a['age']}세 · {ui.esc(a['gender'])} · 경력 {a['experience_years']}년</span>
        <div>{ui.chips(a['genres'])}{ui.chips(a['acting_style'], 'metal')}</div></div>
      <div style="text-align:right"><span class="cm-total" style="font-size:1.45rem">{r['total']:.1f}</span>
        {ui.grade_html(r['total'])}</div>
    </div></div>""")


def _process_message(text: str, use_ai: bool) -> None:
    ss.chat_messages.append({"role": "user", "content": text})
    with st.spinner("배역 조건을 분석하고 배우를 찾는 중..."):
        out = chat_service.chat_turn(text, ss.chat_conditions, use_ai=use_ai)
    ss.chat_conditions = out["conditions"]
    ss.chat_saved = None
    ss.chat_messages.append({"role": "assistant", "content": out["reply"], "results": out["results"],
                             "parser": out["parser"]})


def _reset_chat() -> None:
    ss.chat_messages = []
    ss.chat_conditions = None
    ss.chat_saved = None


def render_save_panel(cond: dict) -> None:
    with st.expander("💾 이 조건을 작품으로 등록", expanded=False):
        st.caption("작품으로 등록하면 작품 관리에 추가되고, 매칭 결과도 매칭 기록에 저장됩니다.")
        with st.form("chat_save_form"):
            title = st.text_input("작품명 *", placeholder="예) 그림자 수사대 시즌2")
            role = st.text_input("배역명 *", placeholder="예) 강력계 형사")
            if st.form_submit_button("작품 등록 + 매칭 결과 저장", type="primary", width="stretch"):
                data = chat_service.conditions_to_project(cond, title=title, role_name=role)
                if not data["genre"]:
                    st.error("작품 장르를 대화에서 말씀해 주세요. (예: \"스릴러 작품이야\")")
                elif not data["required_style"]:
                    st.error("연기 스타일을 하나 이상 말씀해 주세요. (예: \"카리스마 있는\")")
                else:
                    try:
                        data.pop("project_id")
                        pid = project_model.create_project(data)
                        out = run_matching(pid, use_ai=False, save=True)
                        ss.chat_saved = {"project_id": pid, "title": title, "run_id": out["run_id"]}
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))
        if ss.chat_saved:
            st.success(f"'{ss.chat_saved['title']}' 작품이 등록되고 매칭 결과가 저장되었습니다.")
            st.page_link("views/4_매칭기록.py", label="매칭 기록에서 보기", icon="🗂️")


def render_chat() -> None:
    chat_col, side_col = st.columns([3, 1.3], gap="large")

    with side_col:
        ui.section("인식된 조건")
        use_ai = st.toggle("생성형 AI로 문장 해석", value=AI_OK, disabled=not AI_OK, key="chat_use_ai",
                           help="OPENAI_API_KEY가 있으면 AI가 문장을 해석합니다. 없으면 자체 규칙 기반 해석기를 사용합니다.")
        cond = ss.chat_conditions
        if cond and chat_service.has_enough_conditions(cond):
            ui.html_block('<div class="cm-cond">' + ui.kv_table(
                [(k, ui.esc(v)) for k, v in chat_service.describe_conditions(cond)]) + "</div>")
        else:
            st.caption("아직 인식된 조건이 없습니다. 왼쪽 대화창에 찾는 배역을 설명해 주세요.")
        if st.button("🔄 새 대화 시작", width="stretch", disabled=not ss.chat_messages):
            _reset_chat()
            st.rerun()
        if cond and chat_service.has_enough_conditions(cond):
            render_save_panel(cond)
        st.caption("💡 \"여자로 바꿔줘\", \"40대로\", \"영어도 가능해야 해\"처럼 이어서 말하면 조건이 누적·수정됩니다. "
                   "\"초기화\"라고 하면 처음부터 시작합니다.")

    with chat_col:
        box = st.container(height=620, border=True, key="card_chatbox")
        with box:
            with st.chat_message("assistant", avatar="🎬"):
                st.markdown("안녕하세요, **CASTING MATCH AI 캐스팅 디렉터**입니다. 찾고 계신 배역을 자유롭게 설명해 주세요. "
                            "나이·성별·장르·연기 스타일·특기·경력을 분석해 가장 어울리는 배우 TOP 5를 추천해 드릴게요.")
                if not ss.chat_messages:
                    st.caption("예시를 눌러 바로 시작해 보세요")
                    for i, ex in enumerate(EXAMPLES):
                        if st.button(ex, key=f"ex_{i}", width="stretch"):
                            ss.chat_pending = ex
                            st.rerun()

            last_idx = max((i for i, m in enumerate(ss.chat_messages) if m.get("results")), default=-1)
            for i, m in enumerate(ss.chat_messages):
                with st.chat_message(m["role"], avatar="🎬" if m["role"] == "assistant" else "🙋"):
                    st.markdown(m["content"])
                    results = m.get("results") or []
                    if results:
                        for r in results:
                            row_col, btn_col = st.columns([5, 1.1], vertical_alignment="center")
                            with row_col:
                                ui.html_block(_chat_result_row(r))
                            with btn_col:
                                ui.actor_profile_button(r["actor"]["actor_id"], r["actor"]["name"],
                                                        f"chat_prof_{i}_{r['actor']['actor_id']}", PAGE,
                                                        label="프로필", extra_state={"match_tab": TAB_CHAT})
                        if i == last_idx:
                            with st.expander("추천 이유 · 항목별 점수 자세히 보기"):
                                st.plotly_chart(charts.stacked_contribution(results), width="stretch",
                                                config={"displayModeBar": False}, key=f"chat_stack_{i}")
                                for r in results:
                                    st.markdown(f"**{r['rank']}위 {r['actor']['name']}** · {r['total']:.1f}점")
                                    ui.html_block(f'<div class="cm-reason">{ui.esc(r["reason"])}</div>'
                                                  f'<div style="max-width:420px">{ui.score_bars(r["scores"])}</div>')
                    if m.get("parser") == "ai":
                        st.caption("🤖 생성형 AI로 문장을 해석했습니다.")

        prompt = st.chat_input("찾는 배역을 자유롭게 설명해 주세요 (예: 30대 남자 형사, 카리스마 있는 스릴러)")

    text = prompt or ss.chat_pending
    if text:
        ss.chat_pending = None
        ss.match_tab = TAB_CHAT
        _process_message(text.strip(), use_ai)
        st.rerun()


tab_project, tab_chat = st.tabs([TAB_PROJECT, TAB_CHAT], default=ss.get("match_tab") or TAB_PROJECT)
with tab_project:
    render_project_matching()
with tab_chat:
    render_chat()
