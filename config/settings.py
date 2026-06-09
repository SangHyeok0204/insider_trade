"""애플리케이션 전역 설정.

pydantic-settings 기반으로 .env 파일과 환경변수에서 값을 읽는다.
모든 모듈은 ``from config.settings import settings`` 로 단일 인스턴스를 공유한다.

설계 원칙
---------
- DB 는 비종속적으로 다룬다. 기본값은 SQLite 이며, ``DATABASE_URL`` 만 바꾸면
  PostgreSQL 등으로 전환된다 (SQLAlchemy 모델은 그대로 사용).
- SEC EDGAR 는 식별 가능한 User-Agent 를 요구하므로 ``SEC_USER_AGENT`` 를
  반드시 본인/회사 연락처로 설정해야 한다.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# 프로젝트 루트 (config/ 의 부모)
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


class Settings(BaseSettings):
    """환경변수 / .env 로부터 로드되는 설정값."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- Database ----
    # 기본값: 프로젝트 루트의 ownership.db (SQLite). PostgreSQL 전환은 .env 만 수정.
    database_url: str = Field(default=f"sqlite:///{(BASE_DIR / 'ownership.db').as_posix()}")

    # ---- SEC EDGAR ----
    # SEC 는 연락처가 포함된 User-Agent 를 요구한다. 미설정 시 차단될 수 있다.
    # 참고: https://www.sec.gov/os/accessing-edgar-data
    sec_user_agent: str = Field(default="Ownership Dashboard admin example@example.com")
    sec_request_delay: float = Field(default=0.5)  # 요청 간 최소 대기(초)
    edgar_base_url: str = Field(default="https://www.sec.gov")
    edgar_data_url: str = Field(default="https://data.sec.gov")

    # ---- Paths ----
    raw_data_dir: Path = Field(default=DATA_DIR / "raw")
    processed_data_dir: Path = Field(default=DATA_DIR / "processed")

    # ---- Timezone ----
    # 수집/저장은 UTC 기준, 화면 표시는 KST(Asia/Seoul) 기준으로 구분한다.
    display_timezone: str = Field(default="Asia/Seoul")

    # ---- Scoring weights (Final Ownership Event Score) ----
    weight_insider: float = Field(default=0.4)
    weight_institutional: float = Field(default=0.4)
    weight_beneficial: float = Field(default=0.2)

    # ---- API ----
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)

    # ---- OpenFIGI (CUSIP→ticker 매핑, FR-014/015) ----
    # API 키 미설정 시 배치 10건·25 req/10s 한도 적용. 키 있으면 배치 100·250 req/10s.
    openfigi_base_url: str = Field(default="https://api.openfigi.com/v3")
    openfigi_api_key: str = Field(default="")       # 있으면 배치 100·250req/10s
    openfigi_request_delay: float = Field(default=0.25)  # 키 없음 보수값
    openfigi_max_retries: int = Field(default=4)

    # ---- Logging ----
    log_level: str = Field(default="INFO")

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    """캐싱된 단일 Settings 인스턴스를 반환한다."""
    return Settings()


# 모듈 수준 단일 인스턴스
settings = get_settings()
