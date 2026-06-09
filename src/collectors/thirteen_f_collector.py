"""13F (기관 보유 현황) 수집기 — SEC EDGAR 기반.

상태: 스캐폴드 (인터페이스만). 실제 구현은 Phase 3.

구현 계획 (EDGAR):
1. 기관(투자자) CIK 의 submissions 에서 form_type in ("13F-HR", "13F-HR/A") 추출.
2. INFORMATION TABLE XML(information table) 다운로드 후 raw 보관.
3. thirteen_f_parser 로 보유 명세(nameOfIssuer, cusip, value, sshPrnamt 등) 파싱.
4. report_date + investor 기준 upsert (계획서 7장: 분기 보유 현황).

비고:
- 13F 는 실시간이 아니라 분기 말 기준 보유 현황 → UI 에 분기 지연 명시 필요.
- Phase 3 초기에는 샘플 CSV/JSON 으로 적재 구조부터 검증한다 (계획서 12장 MVP2).
"""

from __future__ import annotations

from src.collectors.base import BaseCollector


class ThirteenFCollector(BaseCollector):
    """EDGAR 에서 특정 기관(CIK)의 13F 보유 현황을 수집한다."""

    source = "EDGAR"
    raw_subdir = "13f"

    def collect(self, investor_cik: str, *, limit: int = 4) -> list[dict]:  # type: ignore[override]
        """주어진 기관 CIK 의 최근 13F 보유 명세를 정규화 dict 리스트로 반환한다.

        TODO(Phase 3): EDGAR 13F INFORMATION TABLE 파싱 구현.
        초기에는 collector interface 만 두고 샘플 데이터로 적재 구조를 검증한다.
        """
        raise NotImplementedError("ThirteenFCollector.collect 는 Phase 3 에서 구현 예정입니다.")
