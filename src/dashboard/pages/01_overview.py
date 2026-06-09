"""Overview — 전체 이벤트 요약 화면 (계획서 8.1). (Dashboard Form4 slice)

적재 현황 요약(공시/거래/종목/매수·매도) + 최근 내부자 거래.
13F/13D/Signal 지표는 해당 Phase 적재 후 추가된다.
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

st.set_page_config(page_title="Overview", page_icon="🏠", layout="wide")
st.title("🏠 Overview")
st.caption("전체 적재 현황 요약")

if st.button("🔄 새로고침"):
    st.cache_data.clear()
    st.rerun()

stats = data.overview_stats()

c1, c2, c3, c4 = st.columns(4)
c1.metric("공시(Form 4)", stats["filings"])
c2.metric("내부자 거래", stats["transactions"])
c3.metric("종목 수", stats["issuers"])
c4.metric("내부자 수", stats["insiders"])

c5, c6, c7, _ = st.columns(4)
c5.metric("매수(BUY)", stats["buy_count"])
c6.metric("매도(SELL)", stats["sell_count"])
c7.metric("중립(NEUTRAL)", stats["neutral_count"])

st.divider()
st.subheader("최근 내부자 거래 (전체 종목)")
df = data.recent_insider_activity_df(limit=30)
dataframe_with_download(
    insider_display_df(df, include_ticker=True),
    filename="overview_recent.csv",
    empty_message="적재된 데이터가 없습니다. `python scripts/run_form4_collection.py --cik 1318605` 로 수집하세요.",
)

st.info(
    "13D/13G · 13F · Signal Score 요약 카드는 각 Phase(4·3·5) 적재 후 추가됩니다."
)
