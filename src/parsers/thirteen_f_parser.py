"""13F INFORMATION TABLE 파서.

상태: 스캐폴드. 실제 파싱은 Phase 3.

13F information table XML 의 각 infoTable 노드:
- nameOfIssuer, titleOfClass, cusip
- value (천 달러 또는 달러 — 제출 연도에 따라 단위 주의)
- shrsOrPrnAmt(sshPrnamt, sshPrnamtType)
- putCall, investmentDiscretion, votingAuthority(Sole/Shared/None)
"""

from __future__ import annotations


def parse_13f(xml_text: str, *, source_url: str | None = None) -> list[dict]:
    """13F information table XML 을 holdings_13f 적재용 dict 리스트로 변환한다.

    TODO(Phase 3): infoTable 파싱 및 value 단위 정규화 구현.
    """
    raise NotImplementedError("parse_13f 는 Phase 3 에서 구현 예정입니다.")
