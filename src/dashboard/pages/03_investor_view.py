"""Investor View — 기관별 상세 화면 (계획서 8.3). 스캐폴드."""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="Investor View", page_icon="🏦", layout="wide")
st.title("🏦 Investor View")
st.caption("기관별 포트폴리오 변화 — 신규 편입 / 전량 매도 / 비중 변화")

st.info("스캐폴드 단계입니다. Phase 3(13F) 적재 후 기관별 보유 변화가 표시됩니다.")
