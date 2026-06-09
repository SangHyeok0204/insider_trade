"""Form 4 XML 파서.

상태: 스캐폴드. 실제 파싱은 Phase 2.

SEC Form 4 는 ownershipDocument XML 구조를 가진다. 주요 노드:
- issuer: issuerCik, issuerName, issuerTradingSymbol
- reportingOwner: rptOwnerName, reportingOwnerRelationship(isDirector/isOfficer/officerTitle...)
- nonDerivativeTransaction / derivativeTransaction:
    transactionDate, transactionCoding(transactionCode),
    transactionAmounts(transactionShares, transactionPricePerShare,
    transactionAcquiredDisposedCode = A/D),
    postTransactionAmounts(sharesOwnedFollowingTransaction),
    ownershipNature(directOrIndirectOwnership)

transaction_code 분류 (계획서 2.1):
- P: open market purchase (매수)
- S: open market sale (매도)
- A: grant/award (취득, 무상)
- M: option exercise (옵션 행사)
- F: tax withholding (RSU/세금 관련)
- G: gift
- 10b5-1 plan 여부: footnote / transactionTimeliness 등에서 추론
"""

from __future__ import annotations

# 거래 코드 → (방향, 분류 플래그) 매핑. Phase 2 분류 로직의 기준표.
TRANSACTION_CODE_MAP: dict[str, dict] = {
    "P": {"buy_sell": "BUY", "is_open_market": True},
    "S": {"buy_sell": "SELL", "is_open_market": True},
    "A": {"buy_sell": "NEUTRAL", "is_open_market": False},   # award/grant
    "M": {"buy_sell": "NEUTRAL", "is_option_exercise": True},  # option exercise
    "F": {"buy_sell": "NEUTRAL", "is_open_market": False},   # tax withholding
    "G": {"buy_sell": "NEUTRAL", "is_open_market": False},   # gift
}


def parse_form4(xml_text: str, *, source_url: str | None = None) -> list[dict]:
    """Form 4 XML 문자열을 insider_transactions 적재용 dict 리스트로 변환한다.

    TODO(Phase 2): lxml/ElementTree 로 ownershipDocument 파싱 구현.
    """
    raise NotImplementedError("parse_form4 는 Phase 2 에서 구현 예정입니다.")
