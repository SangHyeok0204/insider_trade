"""Form 4 (내부자 거래) 수집기 — SEC EDGAR 기반.

상태: 스캐폴드 (인터페이스만). 실제 구현은 Phase 2.

구현 계획 (EDGAR):
1. CIK 의 submissions JSON 에서 form_type == "4" 인 최근 공시 목록 추출.
   - https://data.sec.gov/submissions/CIK{cik10}.json
2. 각 공시의 Form 4 XML (ownershipDocument) 다운로드 후 raw 보관.
   - https://www.sec.gov/Archives/edgar/data/{cik}/{accession_nodash}/{primary_doc}.xml
3. form4_parser 로 거래 명세(nonDerivativeTransaction / derivativeTransaction) 파싱.
4. transaction_code 기준 매수/매도·옵션행사·계획거래 여부 분류 (parser 담당).
5. accession_number 기준 중복 제거 후 정규화 dict 반환.

주의 (계획서 13장):
- 요청 간 rate limit (EdgarClient 가 처리).
- raw XML 보관으로 파싱 오류 시 재처리 가능.
"""

from __future__ import annotations

from src.collectors.base import BaseCollector


class Form4Collector(BaseCollector):
    """EDGAR 에서 특정 발행사(CIK)의 Form 4 내부자 거래를 수집한다."""

    source = "EDGAR"
    raw_subdir = "form4"

    def collect(self, cik: str, *, limit: int = 50) -> list[dict]:  # type: ignore[override]
        """주어진 CIK 의 최근 Form 4 거래를 정규화된 dict 리스트로 반환한다.

        Args:
            cik: 발행사 CIK (예: Tesla = "1318605").
            limit: 가져올 최근 Form 4 공시 수.

        Returns:
            insider_transactions 적재용 정규화 dict 리스트.

        TODO(Phase 2): EDGAR submissions → Form 4 XML 다운로드 → 파싱 → 정규화 구현.
        """
        raise NotImplementedError("Form4Collector.collect 는 Phase 2 에서 구현 예정입니다.")
