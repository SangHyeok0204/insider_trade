"""13D / 13G (대량보유 공시) 수집기 — SEC EDGAR 기반.

상태: 스캐폴드 (인터페이스만). 실제 구현은 Phase 4.

구현 계획 (EDGAR):
1. EDGAR full-text search 또는 발행사/투자자 submissions 에서
   form_type in ("SC 13D", "SC 13D/A", "SC 13G", "SC 13G/A") 추출.
2. 공시 본문(HTML/TXT) 다운로드 후 raw 보관.
3. thirteen_dg_parser 로 ownership_percent, shares_owned, event_date 등 파싱.
4. amendment_flag / activist_flag(13D=활동주의 성향) 분류 후 정규화.

비고:
- 13D/13G 는 이벤트성 대량보유 공시 → 신규/변경 이벤트 구분.
- Phase 4 초기에는 샘플 CSV/JSON 으로 적재 구조부터 검증한다 (계획서 12장 MVP3).
"""

from __future__ import annotations

from src.collectors.base import BaseCollector


class ThirteenDGCollector(BaseCollector):
    """EDGAR 에서 13D/13G 대량보유 이벤트를 수집한다."""

    source = "EDGAR"
    raw_subdir = "13d_13g"

    def collect(self, *, cik: str | None = None, since: str | None = None) -> list[dict]:  # type: ignore[override]
        """발행사/투자자 CIK 또는 기간 기준 13D/13G 이벤트를 정규화 dict 로 반환한다.

        TODO(Phase 4): EDGAR full-text search / submissions 기반 수집 구현.
        초기에는 collector interface 만 두고 샘플 데이터로 적재 구조를 검증한다.
        """
        raise NotImplementedError(
            "ThirteenDGCollector.collect 는 Phase 4 에서 구현 예정입니다."
        )
