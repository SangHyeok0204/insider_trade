"""정규화 / 표준화 유틸.

ticker, CIK, CUSIP, 회사명, 기관명, 날짜, 금액 단위, 매수/매도 방향을 통일한다.
스캐폴드 단계에서 가벼운 표준화 헬퍼만 제공하고, 파서 구현 시 확장한다.

FR-016: CUSIP↔ISIN 변환은 ISO 6166 체크디짓(수식)으로 API 없이 계산한다.
  - cusip_to_isin : CUSIP(9) → ISIN(12), 예: "037833100" → "US0378331005"
  - validate_cusip : CUSIP 체크디짓 검증 (*, @, # 특수문자 처리 포함)
"""

from __future__ import annotations

import datetime as dt


def normalize_cik(cik: str | int | None) -> str | None:
    """CIK 를 앞자리 0 제거한 문자열로 표준화한다 (예: '0001318605' → '1318605')."""
    if cik is None:
        return None
    s = str(cik).strip().lstrip("0")
    return s or "0"


def pad_cik(cik: str | int | None) -> str | None:
    """EDGAR 경로용 10자리 zero-padded CIK ('1318605' → '0001318605')."""
    if cik is None:
        return None
    return str(cik).strip().zfill(10)


def normalize_ticker(ticker: str | None) -> str | None:
    """ticker 를 대문자/공백 제거로 표준화한다."""
    if not ticker:
        return None
    return ticker.strip().upper()


def normalize_cusip(cusip: str | None) -> str | None:
    if not cusip:
        return None
    return cusip.strip().upper()


def parse_date(value: str | None) -> dt.date | None:
    """다양한 형식의 날짜 문자열을 date 로 변환한다 (실패 시 None)."""
    if not value:
        return None
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y%m%d", "%d-%b-%Y"):
        try:
            return dt.datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------------------
# FR-016: CUSIP↔ISIN 변환 (ISO 6166 체크디짓, API 불필요)
# 수식 출처: sec_13f/mappers/cusip_isin.py 로직을 본 프로젝트 스타일로 이식.
# ---------------------------------------------------------------------------

def _isin_check_digit(isin_without_check: str) -> int:
    """ISO 6166 check digit 계산 (Luhn 알고리즘 변형).

    문자를 숫자로 변환 후 처리 (A=10, B=11, ..., Z=35).
    """
    digits = ""
    for ch in isin_without_check:
        if ch.isdigit():
            digits += ch
        elif ch.isalpha():
            digits += str(ord(ch) - ord("A") + 10)
        else:
            raise ValueError(f"Unexpected character in ISIN: {ch!r}")

    # Luhn: 오른쪽 끝(0-indexed 짝수 위치)부터 2배
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d)
        if i % 2 == 0:
            n *= 2
            if n > 9:
                n -= 9
        total += n

    return (10 - (total % 10)) % 10


def cusip_to_isin(cusip: str, country: str = "US") -> str:
    """CUSIP → ISIN 변환 (ISO 6166, FR-016).

    Args:
        cusip:   9자리 CUSIP 문자열 (앞뒤 공백 허용, 대소문자 무관).
        country: 2자리 국가코드, 기본값 "US".

    Returns:
        12자리 ISIN 문자열, 예: "037833100" → "US0378331005".

    Raises:
        ValueError: CUSIP 길이가 9가 아닌 경우.
    """
    cusip = cusip.strip().upper()
    if len(cusip) != 9:
        raise ValueError(f"CUSIP must be 9 characters, got: {cusip!r}")

    raw = country.upper() + cusip          # 예: "US037833100"
    check = _isin_check_digit(raw)
    return raw + str(check)


def validate_cusip(cusip: str) -> bool:
    """CUSIP 체크디짓 검증 (FR-016).

    마지막 자리(9번째)가 앞 8자리에 대한 CUSIP 체크디짓과 일치하는지 확인한다.
    *, @, # 특수문자는 각각 36, 37, 38로 처리한다.

    Args:
        cusip: 9자리 CUSIP 문자열 (앞뒤 공백 허용, 대소문자 무관).

    Returns:
        True if valid, False otherwise (길이 오류 포함).
    """
    cusip = cusip.strip().upper()
    if len(cusip) != 9:
        return False

    def _char_val(ch: str) -> int:
        """CUSIP 문자를 숫자값으로 변환. 유효하지 않으면 -1 반환."""
        if ch.isdigit():
            return int(ch)
        if ch.isalpha():
            return ord(ch) - ord("A") + 10
        if ch == "*":
            return 36
        if ch == "@":
            return 37
        if ch == "#":
            return 38
        return -1

    total = 0
    for i, ch in enumerate(cusip[:8]):
        v = _char_val(ch)
        if v < 0:
            return False
        if i % 2 == 1:   # 홀수 위치(0-indexed)는 2배
            v *= 2
        total += (v // 10) + (v % 10)

    expected_check = (10 - (total % 10)) % 10

    # 체크디짓 자리는 숫자여야 함
    if not cusip[8].isdigit():
        return False
    return expected_check == int(cusip[8])
