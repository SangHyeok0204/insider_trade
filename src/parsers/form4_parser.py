"""Form 4 XML 파서. (Phase 2)

SEC Form 4 는 네임스페이스 없는 ``ownershipDocument`` XML 구조를 가진다. 주요 노드:
- issuer: issuerCik, issuerName, issuerTradingSymbol
- reportingOwner: rptOwnerCik, rptOwnerName, reportingOwnerRelationship(isDirector/isOfficer/officerTitle...)
- nonDerivativeTransaction / derivativeTransaction:
    transactionDate, transactionCoding(transactionCode),
    transactionAmounts(transactionShares, transactionPricePerShare,
    transactionAcquiredDisposedCode = A/D),
    postTransactionAmounts(sharesOwnedFollowingTransaction),
    ownershipNature(directOrIndirectOwnership = D/I)
- footnotes: 10b5-1 계획거래 여부 추론에 사용

transaction_code 분류 (SPEC FR-010):
- P: open market purchase (매수)   S: open market sale (매도)
- A: grant/award (무상취득)         M: option exercise (옵션 행사)
- F: tax withholding (세금)         G: gift (증여)

이 모듈은 **순수 함수**다 (네트워크/DB 없음). 입력은 XML 문자열, 출력은
insider_transactions 적재용 정규화 dict 리스트. accession_number/filing_date 등
공시 메타는 collector(호출 측)가 채운다.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

from src.services import normalize

# 거래 코드 → (방향, 분류 플래그) 매핑. 파서 분류 로직의 기준표. (FR-010)
TRANSACTION_CODE_MAP: dict[str, dict] = {
    "P": {"buy_sell": "BUY", "is_open_market": True, "label": "공개시장 매수"},
    "S": {"buy_sell": "SELL", "is_open_market": True, "label": "공개시장 매도"},
    "A": {"buy_sell": "NEUTRAL", "is_open_market": False, "label": "무상취득(보상)"},
    "M": {"buy_sell": "NEUTRAL", "is_option_exercise": True, "label": "옵션 행사"},
    "F": {"buy_sell": "NEUTRAL", "is_open_market": False, "label": "세금 원천징수"},
    "G": {"buy_sell": "NEUTRAL", "is_open_market": False, "label": "증여"},
}

# 10b5-1 계획거래 footnote 판정 키워드
_PLANNED_KEYWORDS = ("10b5-1", "10b5–1", "rule 10b5")


def _to_float(value: str | None) -> float | None:
    if value is None:
        return None
    value = value.strip().replace(",", "")
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _build_insider_role(rel_el: ET.Element | None) -> str | None:
    """reportingOwnerRelationship → 사람이 읽는 역할 문자열."""
    if rel_el is None:
        return None
    roles: list[str] = []
    if (rel_el.findtext("isDirector") or "").strip() in ("1", "true"):
        roles.append("Director")
    if (rel_el.findtext("isOfficer") or "").strip() in ("1", "true"):
        title = (rel_el.findtext("officerTitle") or "").strip()
        roles.append(f"Officer ({title})" if title else "Officer")
    if (rel_el.findtext("isTenPercentOwner") or "").strip() in ("1", "true"):
        roles.append("10% Owner")
    if (rel_el.findtext("isOther") or "").strip() in ("1", "true"):
        other = (rel_el.findtext("otherText") or "").strip()
        roles.append(f"Other ({other})" if other else "Other")
    return ", ".join(roles) or None


def _planned_footnote_ids(root: ET.Element) -> set[str]:
    """텍스트에 10b5-1 이 언급된 footnote id 집합."""
    planned: set[str] = set()
    for fn in root.findall(".//footnotes/footnote"):
        text = (fn.text or "").lower()
        if any(kw in text for kw in _PLANNED_KEYWORDS):
            fid = fn.get("id")
            if fid:
                planned.add(fid)
    return planned


def _footnote_texts(root: ET.Element) -> dict[str, str]:
    return {
        fn.get("id", ""): (fn.text or "").strip()
        for fn in root.findall(".//footnotes/footnote")
    }


def _doc_level_planned(root: ET.Element) -> bool:
    """문서 수준 10b5-1 플래그(aff10b5One)."""
    el = root.find(".//aff10b5One")
    return el is not None and (el.text or "").strip() in ("1", "true")


def _parse_transaction(
    tx: ET.Element,
    *,
    is_derivative: bool,
    planned_ids: set[str],
    footnotes: dict[str, str],
    doc_planned: bool,
    context: dict,
) -> dict:
    code = (tx.findtext("transactionCoding/transactionCode") or "").strip()
    mapping = TRANSACTION_CODE_MAP.get(code, {})

    shares = _to_float(tx.findtext("transactionAmounts/transactionShares/value"))
    price = _to_float(tx.findtext("transactionAmounts/transactionPricePerShare/value"))
    transaction_value = (
        shares * price if shares is not None and price is not None else None
    )

    # 이 거래가 참조하는 footnote id
    ref_ids = {fid.get("id") for fid in tx.findall(".//footnoteId") if fid.get("id")}
    is_planned = doc_planned or bool(ref_ids & planned_ids)

    security_title = (tx.findtext("securityTitle/value") or "").strip()
    # FR-013: 매도가 항상 부정신호가 아니도록 코드/설명을 함께 보존
    desc_parts = [security_title] if security_title else []
    if mapping.get("label"):
        desc_parts.append(mapping["label"])
    for fid in ref_ids:
        if footnotes.get(fid):
            desc_parts.append(f"[{fid}] {footnotes[fid]}")
    description = " | ".join(desc_parts) or None

    return {
        **context,
        "transaction_date": normalize.parse_date(
            tx.findtext("transactionDate/value")
        ),
        "transaction_code": code or None,
        "transaction_description": description,
        "buy_sell": mapping.get("buy_sell", "NEUTRAL"),
        "shares": shares,
        "price": price,
        "transaction_value": transaction_value,
        "shares_owned_after": _to_float(
            tx.findtext("postTransactionAmounts/sharesOwnedFollowingTransaction/value")
        ),
        "ownership_type": (
            tx.findtext("ownershipNature/directOrIndirectOwnership/value") or ""
        ).strip()
        or None,
        "acquired_disposed": (
            tx.findtext("transactionAmounts/transactionAcquiredDisposedCode/value") or ""
        ).strip()
        or None,
        "is_derivative": is_derivative,
        "is_open_market": mapping.get("is_open_market", False),
        "is_option_exercise": mapping.get("is_option_exercise", False),
        "is_planned_trade": is_planned,
    }


def parse_form4(xml_text: str, *, source_url: str | None = None) -> list[dict]:
    """Form 4 XML 문자열을 insider_transactions 적재용 dict 리스트로 변환한다.

    Args:
        xml_text: ownershipDocument XML 원문.
        source_url: 원본 문서 URL (INV-002, 모든 행에 전파).

    Returns:
        거래별 정규화 dict 리스트 (nonDerivative + derivative).
    """
    root = ET.fromstring(xml_text)

    # 공시 단위 공통 컨텍스트 (issuer / reportingOwner)
    issuer_cik = normalize.normalize_cik(root.findtext("issuer/issuerCik"))
    issuer_name = (root.findtext("issuer/issuerName") or "").strip() or None
    ticker = normalize.normalize_ticker(root.findtext("issuer/issuerTradingSymbol"))

    owner_id = root.find(".//reportingOwner/reportingOwnerId")
    insider_cik = (
        normalize.normalize_cik(owner_id.findtext("rptOwnerCik"))
        if owner_id is not None
        else None
    )
    insider_name = (
        (owner_id.findtext("rptOwnerName") or "").strip() or None
        if owner_id is not None
        else None
    )
    insider_role = _build_insider_role(
        root.find(".//reportingOwner/reportingOwnerRelationship")
    )

    context = {
        "issuer_cik": issuer_cik,
        "issuer_name": issuer_name,
        "ticker": ticker,
        "insider_cik": insider_cik,
        "insider_name": insider_name,
        "insider_role": insider_role,
        "source_url": source_url,
    }

    planned_ids = _planned_footnote_ids(root)
    footnotes = _footnote_texts(root)
    doc_planned = _doc_level_planned(root)

    records: list[dict] = []
    for tx in root.findall(".//nonDerivativeTable/nonDerivativeTransaction"):
        records.append(
            _parse_transaction(
                tx,
                is_derivative=False,
                planned_ids=planned_ids,
                footnotes=footnotes,
                doc_planned=doc_planned,
                context=context,
            )
        )
    for tx in root.findall(".//derivativeTable/derivativeTransaction"):
        records.append(
            _parse_transaction(
                tx,
                is_derivative=True,
                planned_ids=planned_ids,
                footnotes=footnotes,
                doc_planned=doc_planned,
                context=context,
            )
        )
    return records
