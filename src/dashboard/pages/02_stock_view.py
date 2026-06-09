"""Stock View — 종목별 상세 화면 (계획서 8.2). (Dashboard Form4 slice)

ticker 입력 → 탭[내부자 거래(live) | 기관 보유 13F(예정) | 대량보유 13D·G(예정) | Signal(예정)].
내부자 탭은 적재된 Form4 데이터를 필터/표/도메인주석과 함께 표시한다. FR-052/FR-053.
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

st.set_page_config(page_title="Stock View", page_icon="📈", layout="wide")
st.title("📈 Stock View")
st.caption("종목별 상세 — 내부자 거래 / 기관 보유 / 13D·13G")

col_t, col_r = st.columns([4, 1])
ticker = col_t.text_input("티커 입력", value="TSLA").strip().upper()
if col_r.button("🔄 새로고침", width="stretch"):
    st.cache_data.clear()
    st.rerun()

tab_insider, tab_13f, tab_13dg, tab_signal = st.tabs(
    ["내부자 거래", "기관 보유 (13F)", "대량보유 (13D·G)", "Signal"]
)

with tab_insider:
    if not ticker:
        st.info("티커를 입력하세요.")
    else:
        # --- 인라인 필터 (FR-013) ---
        f1, f2, f3, f4 = st.columns(4)
        bs = f1.selectbox("매수/매도", ["전체", "BUY", "SELL", "NEUTRAL"])
        open_only = f2.checkbox("공개시장만", value=False)
        ex_planned = f3.checkbox("10b5-1 제외", value=False)
        ex_option = f4.checkbox("옵션행사 제외", value=False)

        df = data.insider_transactions_df(
            ticker,
            buy_sell=None if bs == "전체" else bs,
            open_market_only=open_only,
            exclude_planned=ex_planned,
            exclude_option=ex_option,
        )

        # --- 요약 지표 ---
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("거래 건수", len(df))
        if len(df):
            buys = int((df["buy_sell"] == "BUY").sum())
            sells = int((df["buy_sell"] == "SELL").sum())
            net = (
                df.loc[df["buy_sell"] == "BUY", "transaction_value"].fillna(0).sum()
                - df.loc[df["buy_sell"] == "SELL", "transaction_value"].fillna(0).sum()
            )
            m2.metric("매수", buys)
            m3.metric("매도", sells)
            m4.metric("순매수 금액", f"${net:,.0f}")

        # --- 도메인 주석 (FR-053) ---
        st.caption(
            "ⓘ 매도(S)는 항상 부정 신호가 아닙니다. '플래그'의 10b5-1(계획거래)·옵션행사를 함께 보세요. "
            "공개시장 매수/매도(P/S)가 신호로서 더 의미 있습니다."
        )

        st.subheader(f"내부자 거래 — {ticker}")
        dataframe_with_download(
            insider_display_df(df),
            filename=f"insider_{ticker}.csv",
            empty_message=f"`{ticker}` 내부자 거래 데이터가 없습니다. (Form 4 수집 후 표시)",
        )

with tab_13f:
    st.info("기관 보유(13F) 는 **Phase 3** 에서 추가됩니다. (분기 지연·롱 only 데이터)")

with tab_13dg:
    st.info("대량보유(13D·13G) 이벤트는 **Phase 4** 에서 추가됩니다.")

with tab_signal:
    st.info("Ownership Signal Score 추이는 **Phase 5** 에서 추가됩니다.")
