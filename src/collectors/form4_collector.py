"""Form 4 (내부자 거래) 수집기 — SEC EDGAR 기반. (Phase 2)

수집 흐름 (EDGAR):
1. CIK 의 submissions JSON 에서 form == "4" / "4/A" 인 최근 공시 추출.
   - https://data.sec.gov/submissions/CIK{cik10}.json
2. 각 공시의 Form 4 XML(ownershipDocument) 다운로드 후 raw 보관.
   - https://www.sec.gov/Archives/edgar/data/{cik}/{accession_nodash}/{primary_doc}
   - primaryDocument 가 xsl 렌더러 경로면 원본 XML 파일명만 사용.
3. form4_parser 로 거래 명세 파싱(거래코드/플래그 분류는 parser 담당).
4. accession_number / filing_date 를 각 거래 dict 에 부착해 반환.

계약 (FR-007): collector 는 **정규화 dict 리스트를 반환만** 하고, DB 저장은
호출 측(scripts/service)이 `crud.persist_form4_records` 로 수행한다.

주의 (FR-005): 모든 HTTP 는 `EdgarClient` 경유 → User-Agent 미설정 시 차단.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

from config.settings import settings
from src.collectors.base import BaseCollector
from src.parsers.form4_parser import parse_form4
from src.services import normalize

_FORM4_TYPES = {"4", "4/A"}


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
            insider_transactions 적재용 정규화 dict 리스트 (저장은 호출 측).
        """
        cik_norm = normalize.normalize_cik(cik)
        data = self.client.submissions(cik)  # UA 검증은 EdgarClient.get 에서 수행
        recent = data.get("filings", {}).get("recent", {})

        forms: list[str] = recent.get("form", [])
        accessions: list[str] = recent.get("accessionNumber", [])
        filing_dates: list[str] = recent.get("filingDate", [])
        primary_docs: list[str] = recent.get("primaryDocument", [])

        records: list[dict] = []
        collected = 0
        for i, form in enumerate(forms):
            if collected >= limit:
                break
            if form not in _FORM4_TYPES:
                continue

            accession = accessions[i]
            filing_date = normalize.parse_date(filing_dates[i]) if i < len(filing_dates) else None
            doc = primary_docs[i] if i < len(primary_docs) else ""
            # xsl 렌더러 경로(xslF345X05/...) → 원본 XML 파일명만 사용
            if "/" in doc and doc.lower().startswith("xsl"):
                doc = doc.split("/", 1)[1]

            url = (
                f"{settings.edgar_base_url}/Archives/edgar/data/"
                f"{int(cik_norm)}/{accession.replace('-', '')}/{doc}"
            )

            try:
                xml_text = self.client.get_text(url)
            except Exception:  # noqa: BLE001  네트워크/HTTP 오류는 해당 공시만 건너뜀
                continue

            # raw 보관 (재처리용, FR-006)
            self.save_raw(f"{accession}.xml", xml_text)

            try:
                recs = parse_form4(xml_text, source_url=url)
            except ET.ParseError:
                continue

            for rec in recs:
                rec["accession_number"] = accession
                if rec.get("filing_date") is None:
                    rec["filing_date"] = filing_date
            records.extend(recs)
            collected += 1

        return records
