"""Insider View — 내부자 거래 중심 화면 (계획서 8.4). 스캐폴드."""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="Insider View", page_icon="👤", layout="wide")
st.title("👤 Insider View")
st.caption("최근 내부자 매수/매도 · CEO/CFO 매수 · open market 필터")

with st.expander("필터 (Phase 2 적재 후 동작)"):
    st.checkbox("open market purchase 만", value=True)
    st.checkbox("option exercise / planned sale 제외", value=True)

st.info("스캐폴드 단계입니다. Phase 2(Form 4) 적재 후 거래 목록/필터가 동작합니다.")
