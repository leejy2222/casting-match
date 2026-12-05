"""CASTING MATCH - 진입점 (페이지 내비게이션).

실행: python -m streamlit run app.py
사이드바 메뉴 이름과 순서를 여기서 정의한다.
"""
import streamlit as st

PAGES = [
    st.Page("pages/home.py", title="HOME", icon="🏠", default=True),
    st.Page("pages/1_배우관리.py", title="배우관리", icon="🎭"),
    st.Page("pages/2_작품관리.py", title="작품관리", icon="🎞️"),
    st.Page("pages/3_AI캐스팅매칭.py", title="AI캐스팅매칭", icon="✨"),
    st.Page("pages/4_매칭기록.py", title="매칭기록", icon="🗂️"),
]

st.navigation(PAGES).run()
