"""OpenFIGI API 클라이언트 (FR-014).

CUSIP → (ticker, figi, exchange, security_type, name, market_sector) 매핑.

API 문서: https://www.openfigi.com/api
- 키 없음: 25 req / 10초, 배치당 10건 (ID_CUSIP)
- 키 있음: 250 req / 10초, 배치당 100건

설계 원칙:
- tenacity 미사용 — edgar_client.py 와 동일한 수동 지수 백오프 패턴.
- SSL verify=True 고정 (pip_system_certs 가 사내 CA 를 시스템 저장소에 등록).
- 429 응답은 Retry-After 헤더를 읽어 해당 시간만큼 대기 후 즉시 재시도.
"""

from __future__ import annotations

import logging
import time
from typing import Optional

import requests

from config.settings import settings

logger = logging.getLogger(__name__)

# 키 유무에 따른 배치 한도 (FR-014)
_MAX_BATCH_NO_KEY = 10
_MAX_BATCH_WITH_KEY = 100

# 재시도 대상 HTTP 상태
_RETRY_STATUS = frozenset({429, 500, 502, 503, 504})


class OpenFigiClient:
    """OpenFIGI /v3/mapping 엔드포인트 래퍼.

    수동 지수 백오프를 적용하며, tenacity 에 의존하지 않는다 (FR-014).
    """

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        request_delay: float | None = None,
        max_retries: int | None = None,
        backoff_base: float = 2.0,
        backoff_max: float = 60.0,
        timeout: float = 30.0,
    ) -> None:
        self._base_url = (base_url or settings.openfigi_base_url).rstrip("/")
        self._api_key = api_key if api_key is not None else settings.openfigi_api_key
        self._request_delay = (
            request_delay if request_delay is not None else settings.openfigi_request_delay
        )
        self._max_retries = (
            max_retries if max_retries is not None else settings.openfigi_max_retries
        )
        self._backoff_base = backoff_base
        self._backoff_max = backoff_max
        self._timeout = timeout

        self._session = requests.Session()
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["X-OPENFIGI-APIKEY"] = self._api_key
        self._session.headers.update(headers)

        self._last_request_time: float = 0.0

    # ------------------------------------------------------------------
    # 내부 헬퍼
    # ------------------------------------------------------------------

    def _max_batch_size(self) -> int:
        return _MAX_BATCH_WITH_KEY if self._api_key else _MAX_BATCH_NO_KEY

    def _throttle(self) -> None:
        """요청 간 최소 대기 (rate-limit 준수)."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self._request_delay:
            time.sleep(self._request_delay - elapsed)
        self._last_request_time = time.time()

    def _post_mapping(self, payload: list[dict]) -> list[dict]:
        """단일 배치를 POST 하고 응답 리스트를 반환한다.

        429 응답은 Retry-After 대기 후 1회 즉시 재시도.
        나머지 재시도 대상 상태는 지수 백오프(edgar_client.py 패턴).
        """
        url = f"{self._base_url}/mapping"
        last_exc: Exception | None = None

        for attempt in range(self._max_retries + 1):
            self._throttle()
            try:
                resp = self._session.post(url, json=payload, timeout=self._timeout, verify=True)

                if resp.status_code == 429:
                    retry_after = int(resp.headers.get("Retry-After", 10))
                    logger.warning("OpenFIGI 429 rate limit — %d초 대기 후 재시도", retry_after)
                    time.sleep(retry_after)
                    # 429 는 즉시 1회 재시도 (backoff 루프와 별개)
                    self._throttle()
                    resp = self._session.post(url, json=payload, timeout=self._timeout, verify=True)

                resp.raise_for_status()
                return resp.json()

            except requests.HTTPError as exc:
                status = getattr(exc.response, "status_code", None)
                if status not in _RETRY_STATUS:
                    raise  # 영구 오류(400, 404 등)는 즉시 올림
                last_exc = exc
            except (requests.ConnectionError, requests.Timeout) as exc:
                last_exc = exc

            if attempt < self._max_retries:
                wait = min(self._backoff_base * (2 ** attempt), self._backoff_max)
                logger.debug("OpenFIGI 배치 재시도 %d/%d — %.1f초 대기", attempt + 1, self._max_retries, wait)
                time.sleep(wait)

        assert last_exc is not None
        raise last_exc

    # ------------------------------------------------------------------
    # 공개 인터페이스
    # ------------------------------------------------------------------

    @staticmethod
    def _best_result(results: list[dict]) -> Optional[dict]:
        """다중 결과 중 우선순위 1건을 선택한다 (FR-014).

        우선순위:
          1. exchCode == "US"  AND  marketSector == "Equity"
          2. marketSector == "Equity"
          3. 첫 번째 결과
        """
        if not results:
            return None
        for r in results:
            if r.get("exchCode") == "US" and r.get("marketSector") == "Equity":
                return r
        for r in results:
            if r.get("marketSector") == "Equity":
                return r
        return results[0]

    def map_cusips(self, cusip_list: list[str]) -> dict[str, dict]:
        """CUSIP 목록을 OpenFIGI 로 매핑하고 결과 dict 를 반환한다 (FR-014).

        Args:
            cusip_list: 매핑할 CUSIP 문자열 목록.

        Returns:
            성공한 CUSIP 만 포함하는 dict.
            값 구조: {ticker, figi, exchange, security_type, name, market_sector}
            매핑 실패(error / data 없음) CUSIP 은 결과에서 제외된다.
        """
        results: dict[str, dict] = {}
        batch_size = self._max_batch_size()

        for batch_start in range(0, len(cusip_list), batch_size):
            batch = cusip_list[batch_start : batch_start + batch_size]
            payload = [{"idType": "ID_CUSIP", "idValue": c} for c in batch]

            try:
                response = self._post_mapping(payload)
            except Exception as exc:
                logger.warning("OpenFIGI 배치 실패 (시작 인덱스=%d): %s", batch_start, exc)
                continue

            for cusip, item in zip(batch, response):
                if "error" in item:
                    logger.debug("OpenFIGI error for CUSIP %s: %s", cusip, item["error"])
                    continue
                data = item.get("data", [])
                if not data:
                    continue
                best = self._best_result(data)
                if best:
                    results[cusip] = {
                        "ticker":        best.get("ticker") or None,
                        "figi":          best.get("figi") or None,
                        "exchange":      best.get("exchCode") or None,
                        "security_type": best.get("securityType") or None,
                        "name":          best.get("name") or None,
                        "market_sector": best.get("marketSector") or None,
                    }

            logger.debug("OpenFIGI 누적 매핑: %d / %d", len(results), len(cusip_list))

        return results
