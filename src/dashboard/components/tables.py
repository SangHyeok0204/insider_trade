"""테이블 렌더링 + CSV 다운로드 컴포넌트. (Dashboard Form4 slice)

6개 화면이 공통으로 쓰는 표 표시 + 다운로드 위젯.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st


def dataframe_with_download(
    df: pd.DataFrame,
    *,
    filename: str = "data.csv",
    download_label: str = "CSV 다운로드",
    empty_message: str = "표시할 데이터가 없습니다.",
    **dataframe_kwargs,
) -> None:
    """DataFrame 표시 + CSV 다운로드 버튼. 빈 결과는 안내 문구로 graceful 처리."""
    if df is None or len(df) == 0:
        st.info(empty_message)
        return

    st.dataframe(df, width="stretch", **dataframe_kwargs)
    # utf-8-sig: Excel 에서 한글 깨짐 방지
    csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label=download_label,
        data=csv_bytes,
        file_name=filename,
        mime="text/csv",
    )
