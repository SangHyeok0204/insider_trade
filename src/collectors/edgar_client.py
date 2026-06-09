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

    #: 재시도 대상 HTTP 상태 (SEC Akamai 의 간헐적 봇/rate 차단·일시 5xx)
    _RETRY_STATUS = frozenset({403, 429, 500, 502, 503, 504})

    def __init__(
        self,
        user_agent: str | None = None,
        request_delay: float | None = None,
        timeout: float = 30.0,
        max_retries: int = 4,
        backoff_base: float = 2.0,
        backoff_max: float = 30.0,
    ) -> None:
        self.user_agent = user_agent or settings.sec_user_agent
        self.request_delay = (
            request_delay if request_delay is not None else settings.sec_request_delay
        )
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max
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

    #: 미변경 기본 플레이스홀더(이대로면 라이브 차단). settings.py 기본값 / .env.example 값.
    _PLACEHOLDER_UAS = frozenset(
        {
            "ownership dashboard admin example@example.com",
            "ownership dashboard your_name your_email@example.com",
        }
    )

    def _ensure_valid_user_agent(self) -> None:
        """FR-005: 식별 가능한 User-Agent 강제.

        이메일이 없거나(@ 누락) **미변경 기본 플레이스홀더**면 라이브 호출 전에 차단한다.
        의도적으로 설정한 값은 통과시킨다 (운영자가 SEC_USER_AGENT 를 명시 설정한 경우).

        참고(2026-06): 사내망 IP 에서는 SEC Akamai 가 UA 문자열 단위 평판으로 신규 UA 를
        403 차단하며, 검증된 기존 UA(`13F-Collector research@example.com`)만 통과한다.
        그 값은 더미 이메일이라 SEC Fair-Access 권장(실연락처)과 어긋난다 →
        **SPEC 보정 후보(FR-005 주석)**: "사내망에서는 검증된 차용 UA 허용, 실연락처는 향후 전환".
        """
        ua = (self.user_agent or "").strip()
        if "@" not in ua or "your_email" in ua.lower() or ua.lower() in self._PLACEHOLDER_UAS:
            raise RuntimeError(
                "SEC_USER_AGENT 가 미설정(기본 플레이스홀더)입니다. .env 의 SEC_USER_AGENT 를 "
                "식별 가능한 값으로 설정하세요. SEC EDGAR 는 식별 가능한 User-Agent 를 요구합니다. (FR-005)"
            )

    def get(self, url: str, **kwargs) -> requests.Response:
        """rate-limit + 지수 백오프 재시도를 적용해 GET 요청을 보낸다.

        SEC Akamai 는 평판/순간부하 기반으로 403·429 를 **간헐적으로** 반환하므로
        재시도(지수 백오프)로 흡수한다. UA 미설정 시 첫 호출 전 차단. (FR-005)
        영구 4xx(404 등)는 재시도하지 않고 즉시 올린다.
        """
        self._ensure_valid_user_agent()
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            self._throttle()
            try:
                resp = self._session.get(url, timeout=self.timeout, **kwargs)
                resp.raise_for_status()
                return resp
            except requests.HTTPError as exc:
                status = getattr(exc.response, "status_code", None)
                if status not in self._RETRY_STATUS:
                    raise  # 영구 오류(404 등)는 재시도 안 함
                last_exc = exc
            except (requests.ConnectionError, requests.Timeout) as exc:
                last_exc = exc

            if attempt < self.max_retries:
                time.sleep(min(self.backoff_base * (2 ** attempt), self.backoff_max))

        assert last_exc is not None
        raise last_exc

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
