"""SEC EDGAR HTTP 클라이언트 (공통).

SEC EDGAR 접근 규칙 (https://www.sec.gov/os/accessing-edgar-data):
- 모든 요청에 식별 가능한 User-Agent (연락 이메일 포함) 를 보내야 한다.
- 초당 10회 이하로 요청해야 한다. (본 클라이언트는 settings.sec_request_delay 로 제어)
- robots.txt / Fair Access 정책을 준수한다.

이 모듈은 raw 응답을 그대로 반환만 하고, 파싱은 parsers 계층에서 수행한다.
원본 raw 보관(계획서 13장)은 collector 가 담당한다.

상태: 스캐폴드. 기본 GET/JSON 헬퍼만 구현되어 있으며,
실제 엔드포인트 호출 로직은 각 collector 구현 단계에서 사용된다.
"""

from __future__ import annotations

import time

import requests

from config.settings import settings


class EdgarClient:
    """SEC EDGAR 요청용 얇은 래퍼 (rate-limit + User-Agent 강제)."""

    def __init__(
        self,
        user_agent: str | None = None,
        request_delay: float | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.user_agent = user_agent or settings.sec_user_agent
        self.request_delay = (
            request_delay if request_delay is not None else settings.sec_request_delay
        )
        self.timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "User-Agent": self.user_agent,
                "Accept-Encoding": "gzip, deflate",
            }
        )

    def _throttle(self) -> None:
        """SEC rate limit 준수를 위한 요청 간 대기."""
        if self.request_delay > 0:
            time.sleep(self.request_delay)

    def _ensure_valid_user_agent(self) -> None:
        """FR-005: 식별 가능한 User-Agent 강제.

        기본값/예시 연락처(example.com)나 이메일 누락 시 라이브 호출 전에 차단한다.
        (SEC 는 미설정 UA 요청을 403 으로 거부한다.)
        """
        ua = (self.user_agent or "").strip()
        if "@" not in ua or "example.com" in ua.lower() or "your_email" in ua.lower():
            raise RuntimeError(
                "SEC_USER_AGENT 가 설정되지 않았습니다. .env 의 SEC_USER_AGENT 를 "
                "실제 연락 가능한 이메일이 포함된 값으로 변경하세요 "
                "(예: 'Ownership Dashboard you you@yourfirm.com'). "
                "SEC EDGAR 는 식별 가능한 User-Agent 를 요구합니다. (FR-005)"
            )

    def get(self, url: str, **kwargs) -> requests.Response:
        """rate-limit 을 적용해 GET 요청을 보낸다. (UA 미설정 시 즉시 차단)"""
        self._ensure_valid_user_agent()
        self._throttle()
        resp = self._session.get(url, timeout=self.timeout, **kwargs)
        resp.raise_for_status()
        return resp

    def get_text(self, url: str, **kwargs) -> str:
        return self.get(url, **kwargs).text

    def get_json(self, url: str, **kwargs) -> dict:
        return self.get(url, **kwargs).json()

    # --- 자주 쓰는 EDGAR 엔드포인트 헬퍼 (구현 단계에서 사용) ---
    def submissions(self, cik: str) -> dict:
        """기업/리포터의 제출 이력 JSON.

        예: https://data.sec.gov/submissions/CIK0001318605.json
        """
        cik10 = str(cik).zfill(10)
        url = f"{settings.edgar_data_url}/submissions/CIK{cik10}.json"
        return self.get_json(url)
