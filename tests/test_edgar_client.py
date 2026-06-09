"""EdgarClient User-Agent 강제 테스트. (Phase 2)

FR-005: 식별 가능한 User-Agent 가 없으면 라이브 호출 전에 차단한다.
네트워크 없이 검증한다 (검증이 requests 호출보다 먼저 일어남).
"""

from __future__ import annotations

import pytest

from src.collectors.edgar_client import EdgarClient


@pytest.mark.parametrize(
    "bad_ua",
    [
        "Ownership Dashboard admin example@example.com",  # settings 기본값
        "Ownership Dashboard your_name your_email@example.com",  # .env.example 값
        "no-email-here",  # @ 없음
    ],
)
def test_default_or_missing_user_agent_blocks_request(bad_ua):
    # FR-005: 기본/누락 UA → 라이브 호출 차단 (RuntimeError)
    client = EdgarClient(user_agent=bad_ua, request_delay=0)
    with pytest.raises(RuntimeError):
        client.get("https://data.sec.gov/submissions/CIK0001318605.json")


def test_valid_user_agent_passes_validation(monkeypatch):
    # FR-005: 유효 UA 면 검증 통과 (네트워크는 모킹으로 차단)
    client = EdgarClient(user_agent="Ownership Dashboard dev dev@myfirm.com", request_delay=0)

    class _Resp:
        def raise_for_status(self):
            return None

    monkeypatch.setattr(client._session, "get", lambda *a, **k: _Resp())
    # 검증을 통과하고 모킹된 응답을 반환해야 한다 (RuntimeError 안 남)
    assert client.get("https://data.sec.gov/x") is not None
