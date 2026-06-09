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

from src.db.database import engine  # noqa: E402

st.set_page_config(
    page_title="Ownership & Insider Flow",
    page_icon="📊",
    layout="wide",
)

st.title("📊 미국 기관보유·내부자거래 모니터링 대시보드")
st.caption("Global Ownership & Insider Flow Dashboard — Form 4 / 13F / 13D·13G")

# --- DB 연결 상태 표시 ---
try:
    with engine.connect():
        st.success(f"DB 연결 OK  ·  엔진: `{engine.url.render_as_string(hide_password=True)}`")
except Exception as exc:  # noqa: BLE001
    st.error(f"DB 연결 실패: {exc}")
    st.info("`python scripts/init_db.py` 를 먼저 실행해 DB 를 초기화하세요.")

st.divider()

st.markdown(
    """
### 화면 안내 (왼쪽 사이드바)
- **01 Overview** — 전체 이벤트 요약
- **02 Stock View** — 종목별 상세 (내부자 거래 / 기관 보유 / 13D·13G)
- **03 Investor View** — 기관별 포트폴리오 변화
- **04 Insider View** — 내부자 거래 중심
- **05 13D/13G Events** — 대량보유 이벤트
- **06 Theme View** — 테마별 수급

> 현재는 **스캐폴드(골격)** 단계입니다. 각 화면은 해당 Phase 의 수집기가 데이터를
> 적재하면 채워집니다. (MVP1: Form 4 → Insider/Stock View)
"""
)

st.warning(
    "참고: 13F 는 분기 말 기준 보유 현황으로 분기 지연 데이터입니다. "
    "Form 4 매도는 항상 부정적 신호가 아니므로 거래 코드/설명을 함께 확인하세요."
)
