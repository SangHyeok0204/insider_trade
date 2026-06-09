"""Theme View — 테마별 수급 화면 (계획서 8.6). 스캐폴드."""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="Theme View", page_icon="🧩", layout="wide")
st.title("🧩 Theme View")
st.caption("테마별 Ownership Flow Score · 수급 강도 랭킹")

THEMES = [
    "Magnificent 7",
    "AI Semiconductor",
    "AI Software",
    "Cloud",
    "Data Center",
    "Power Infrastructure",
    "Cybersecurity",
    "Aerospace & Defense",
]
st.selectbox("테마 선택", THEMES)

st.info("스캐폴드 단계입니다. Phase 5(점수화) 적재 후 테마별 수급 점수가 표시됩니다.")
