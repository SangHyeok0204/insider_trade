"""표시용 포맷터. (Dashboard Form4 slice)

data 계층의 표준 DataFrame(영문 컬럼)을 화면 표시용(한글 컬럼 + 도메인 플래그)으로 변환.
stock_view / insider_view 공용. FR-053(도메인 함정 명시)을 표에서 강제한다.
"""

from __future__ import annotations

import pandas as pd

# 거래 성격 플래그(FR-013): 매도가 항상 부정신호가 아님을 표에서 구분
_FLAG_LABELS = [
    ("is_open_market", "공개시장"),
    ("is_option_exercise", "옵션행사"),
    ("is_planned_trade", "10b5-1"),
]

_RENAME = {
    "transaction_date": "거래일",
    "ticker": "종목",
    "insider_name": "내부자",
    "transaction_code": "코드",
    "buy_sell": "매수/매도",
    "shares": "수량",
    "price": "단가",
    "transaction_value": "거래금액",
    "filing_date": "공시일",
}


def insider_display_df(df: pd.DataFrame, *, include_ticker: bool = False) -> pd.DataFrame:
    """내부자 거래 표준 df → 한글 표시 df(+ '플래그' 열). 빈 df 는 그대로."""
    if df is None or len(df) == 0:
        return df

    d = df.copy()
    d["플래그"] = d.apply(
        lambda r: ", ".join(lbl for col, lbl in _FLAG_LABELS if bool(r.get(col))),
        axis=1,
    )
    cols = ["transaction_date"]
    if include_ticker:
        cols.append("ticker")
    cols += [
        "insider_name",
        "transaction_code",
        "buy_sell",
        "shares",
        "price",
        "transaction_value",
        "플래그",
        "filing_date",
    ]
    return d[cols].rename(columns=_RENAME)
