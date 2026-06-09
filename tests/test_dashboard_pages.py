"""대시보드 페이지 스모크 테스트. (Dashboard Form4 slice)

streamlit AppTest 로 각 페이지가 **예외 없이 렌더링**되는지 검증한다(FR-050/051).
실제 ownership.db 를 읽으므로 적재 데이터가 있으면 표시까지 함께 확인된다.
streamlit 미설치 환경에서는 자동 skip.
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

_ROOT = Path(__file__).resolve().parents[1]

PAGES = [
    "src/dashboard/app.py",
    "src/dashboard/pages/01_overview.py",
    "src/dashboard/pages/02_stock_view.py",
    "src/dashboard/pages/04_insider_view.py",
]


@pytest.mark.parametrize("page", PAGES)
def test_page_renders_without_exception(page):
    # FR-050/051: 페이지가 예외 없이 로드되어야 한다
    at = AppTest.from_file(str(_ROOT / page), default_timeout=60).run()
    assert not at.exception, f"{page} raised: {at.exception}"
