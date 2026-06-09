"""13D/13G Events — 대량보유 이벤트 화면 (계획서 8.5). 스캐폴드."""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="13D/13G Events", page_icon="🚨", layout="wide")
st.title("🚨 13D / 13G Events")
st.caption("신규 13D/13G · 보유비율 변화 · activist 진입")

st.info("스캐폴드 단계입니다. Phase 4(13D/13G) 적재 후 이벤트 목록/타임라인이 표시됩니다.")
