"""Insider View — 내부자 거래 중심 화면 (계획서 8.4). (Dashboard Form4 slice)

전체 종목 교차 최근 내부자 거래. open market / planned / option 필터로
"진짜 신호"(공개시장 매수/매도)를 가려본다. FR-013/FR-053.
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import streamlit as st  # noqa: E402

from src.dashboard import data  # noqa: E402
from src.dashboard.components.format import insider_display_df  # noqa: E402
from src.dashboard.components.tables import dataframe_with_download  # noqa: E402

st.set_page_config(page_title="Insider View", page_icon="👤", layout="wide")
st.title("👤 Insider View")
st.caption("최근 내부자 매수/매도 (전체 종목) · 공개시장 / 계획거래 / 옵션행사 필터")

col_l, col_r = st.columns([4, 1])
col_l.caption(
    "ⓘ '공개시장만 + 10b5-1/옵션 제외' 를 켜면 신호로서 의미 있는 자발적 매수/매도만 남습니다. (FR-013)"
)
if col_r.button("🔄 새로고침", width="stretch"):
    st.cache_data.clear()
    st.rerun()

f1, f2, f3, f4 = st.columns(4)
bs = f1.selectbox("매수/매도", ["전체", "BUY", "SELL", "NEUTRAL"])
open_only = f2.checkbox("공개시장만", value=True)
ex_planned = f3.checkbox("10b5-1 제외", value=True)
ex_option = f4.checkbox("옵션행사 제외", value=True)

df = data.recent_insider_activity_df(
    buy_sell=None if bs == "전체" else bs,
    open_market_only=open_only,
    exclude_planned=ex_planned,
    exclude_option=ex_option,
    limit=500,
)

st.subheader("최근 내부자 거래")
dataframe_with_download(
    insider_display_df(df, include_ticker=True),
    filename="insider_recent.csv",
    empty_message="조건에 맞는 내부자 거래가 없습니다. (Form 4 수집 후 표시)",
)
