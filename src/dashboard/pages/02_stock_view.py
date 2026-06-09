"""Stock View — 종목별 상세 화면 (계획서 8.2). 스캐폴드.

ticker 입력 → 내부자 거래 테이블 조회 골격 (Form4 데이터 적재 시 동작).
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src.db import crud  # noqa: E402
from src.db.database import SessionLocal  # noqa: E402

st.set_page_config(page_title="Stock View", page_icon="📈", layout="wide")
st.title("📈 Stock View")
st.caption("종목별 상세 — 내부자 거래 / 기관 보유 / 13D·13G")

ticker = st.text_input("티커 입력", value="TSLA").strip().upper()

if ticker:
    with SessionLocal() as db:
        rows = crud.list_insider_transactions_by_ticker(db, ticker=ticker, limit=200)

    st.subheader(f"최근 내부자 거래 — {ticker}")
    if rows:
        df = pd.DataFrame(
            [
                {
                    "거래일": r.transaction_date,
                    "코드": r.transaction_code,
                    "매수/매도": r.buy_sell,
                    "수량": r.shares,
                    "단가": r.price,
                    "거래금액": r.transaction_value,
                    "공시일": r.filing_date,
                    "설명": r.transaction_description,
                }
                for r in rows
            ]
        )
        st.dataframe(df, use_container_width=True)
    else:
        st.info(
            f"`{ticker}` 내부자 거래 데이터가 없습니다. "
            "Phase 2(Form 4 수집) 적재 후 표시됩니다."
        )

st.divider()
st.caption("13F 주요 보유기관 / 13D·13G 타임라인 / Signal Score 추이는 이후 Phase 에서 추가됩니다.")
