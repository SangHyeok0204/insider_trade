"""CUSIP↔ISIN 변환 및 유효성 검증 단위 테스트.

FR-016: CUSIP↔ISIN 변환은 ISO 6166 체크디짓(수식)으로 API 없이 계산한다.
FR-011: 정규화 헬퍼 확장.
모든 assertion에 # FR-016 주석을 부여한다 (Testing Contract).
"""

from __future__ import annotations

import pytest

from src.services.normalize import cusip_to_isin, validate_cusip


class TestCusipToIsin:
    """cusip_to_isin — ISO 6166 체크디짓 변환 검증."""

    def test_apple_known_value(self):
        # Apple CUSIP → ISIN 알려진 값 검증
        assert cusip_to_isin("037833100") == "US0378331005"  # FR-016

    def test_default_country_us(self):
        # country 인자 생략 시 기본값 "US" 적용
        result = cusip_to_isin("037833100")
        assert result.startswith("US")  # FR-016

    def test_country_gb(self):
        # 영국 국가코드 변환 — 체크디짓 포함 12자리 반환
        result = cusip_to_isin("037833100", country="GB")
        assert result.startswith("GB")  # FR-016
        assert len(result) == 12  # FR-016

    def test_output_length_12(self):
        # 결과는 항상 12자리 ISIN
        assert len(cusip_to_isin("037833100")) == 12  # FR-016

    def test_strips_and_upper(self):
        # 앞뒤 공백 · 소문자 허용
        assert cusip_to_isin("  037833100  ") == "US0378331005"  # FR-016

    def test_invalid_length_raises(self):
        # 9자리 미만/초과 CUSIP은 ValueError
        with pytest.raises(ValueError):
            cusip_to_isin("12345")  # FR-016
        with pytest.raises(ValueError):
            cusip_to_isin("1234567890")  # FR-016


class TestValidateCusip:
    """validate_cusip — CUSIP 8자리 + 체크디짓 검증."""

    def test_valid_apple(self):
        # Apple CUSIP — 체크디짓 일치
        assert validate_cusip("037833100") is True  # FR-016

    def test_invalid_check_digit(self):
        # 체크디짓 1 변조 → False
        assert validate_cusip("037833101") is False  # FR-016

    def test_invalid_check_digit_2(self):
        # 체크디짓 9 변조 → False
        assert validate_cusip("037833109") is False  # FR-016

    def test_wrong_length_short(self):
        # 8자리 (체크디짓 없음) → False
        assert validate_cusip("03783310") is False  # FR-016

    def test_wrong_length_long(self):
        # 10자리 → False
        assert validate_cusip("0378331001") is False  # FR-016

    def test_empty_string(self):
        # 빈 문자열 → False
        assert validate_cusip("") is False  # FR-016

    def test_strips_and_upper(self):
        # 앞뒤 공백 · 소문자 입력 허용
        assert validate_cusip("  037833100  ") is True  # FR-016

    def test_special_chars_star(self):
        # '*' 문자값 36 처리 — 길이 9 특수문자 CUSIP은 ValueError 없이 bool 반환
        result = validate_cusip("00000000*")  # FR-016
        assert isinstance(result, bool)  # FR-016

    def test_special_chars_at(self):
        # '@' 문자값 37 처리
        result = validate_cusip("00000000@")  # FR-016
        assert isinstance(result, bool)  # FR-016

    def test_special_chars_hash(self):
        # '#' 문자값 38 처리
        result = validate_cusip("00000000#")  # FR-016
        assert isinstance(result, bool)  # FR-016
