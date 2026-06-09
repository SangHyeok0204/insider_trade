"""Overview — 전체 이벤트 요약 화면 (계획서 8.1). 스캐폴드."""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="Overview", page_icon="🏠", layout="wide")
st.title("🏠 Overview")
st.caption("전체 이벤트 요약")

c1, c2, c3, c4 = st.columns(4)
c1.metric("오늘 신규 Form 4", "—")
c2.metric("오늘 신규 13D/13G", "—")
c3.metric("최근 업데이트 13F", "—")
c4.metric("Top Signal Score", "—")

st.info("스캐폴드 단계입니다. MVP4(점수화·요약) 에서 카드/랭킹 테이블이 채워집니다.")
