"""13D / 13G 공시 파서.

상태: 스캐폴드. 실제 파싱은 Phase 4.

13D/13G 는 표준화된 XML 이 아니라 HTML/TXT 본문 위주이므로,
정규식 + 휴리스틱으로 다음 항목을 추출한다:
- 발행사명/CIK, CUSIP
- 보유자명/CIK
- Aggregate amount beneficially owned (shares_owned)
- Percent of class (ownership_percent)
- event_date (Date of Event Which Requires Filing)
- amendment 여부(/A), activist 성향(13D)
"""

from __future__ import annotations


def parse_13dg(
    raw_text: str, *, form_type: str | None = None, source_url: str | None = None
) -> dict:
    """13D/13G 본문을 beneficial_ownership_events 적재용 dict 로 변환한다.

    TODO(Phase 4): 본문 휴리스틱 파싱 구현.
    """
    raise NotImplementedError("parse_13dg 는 Phase 4 에서 구현 예정입니다.")
