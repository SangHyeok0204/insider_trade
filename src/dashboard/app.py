"""Streamlit 대시보드 진입점.

실행:
    streamlit run src/dashboard/app.py

src/dashboard/pages/ 의 파일들이 자동으로 사이드바 메뉴(멀티페이지)로 노출된다.
이 파일은 홈(Overview 진입) 역할만 한다.

스캐폴드 단계: DB 연결 확인 + 화면 골격만. 데이터 표시는 각 Phase 에서 채운다.
"""

from __future__ import annotations

import sys
from pathlib import Path

# 프로젝트 루트를 import 경로에 추가 (streamlit 은 스크립트 폴더만 sys.path 에 넣음)
_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st  # noqa: E402

from src.dashboard.about import MENU_ITEMS  # noqa: E402

st.set_page_config(
    page_title="insider-dashboard",
    layout="wide",
    menu_items=MENU_ITEMS,  # 화면 안내·주의사항 → 우측 상단 ⋮ 메뉴 > About
)

# 사이드바 좌상단 브랜드(페이지 목록 위). st.navigation 기본 'app' 항목은 노출되지 않음.
st.markdown(
    """
    <style>
    [data-testid="stSidebarNav"]::before {
        content: "insider-dashboard";
        display: block;
        margin: 14px 16px 6px 16px;
        font-size: 1.25rem;
        font-weight: 700;
        line-height: 1.2;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# 멀티페이지 네비게이션 (entrypoint 'app' 미노출, Overview 가 기본 랜딩)
_pages = [
    st.Page("pages/01_overview.py", title="Overview", default=True),
    st.Page("pages/02_stock_view.py", title="Stock View"),
    st.Page("pages/03_investor_view.py", title="Investor View"),
    st.Page("pages/04_insider_view.py", title="Insider View"),
    st.Page("pages/05_13d_13g_events.py", title="13D/13G Events"),
    st.Page("pages/06_theme_view.py", title="Theme View"),
]

st.navigation(_pages).run()
