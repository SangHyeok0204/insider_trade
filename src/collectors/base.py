"""수집기 공통 인터페이스.

모든 collector 는 BaseCollector 를 상속한다.
데이터 원천(EDGAR 등)이 바뀌어도 동일 인터페이스로 교체 가능하도록 추상화한다.

수집 흐름 (계획서 3장):
    collect() → raw 저장 → parser 로 정규화 → DB 저장
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from config.settings import settings
from src.collectors.edgar_client import EdgarClient


class BaseCollector(ABC):
    """수집기 추상 베이스."""

    #: 원천 식별자 (filing_events.source 에 기록)
    source: str = "EDGAR"
    #: data/raw 하위 폴더명 (예: form4, 13f, 13d_13g)
    raw_subdir: str = ""

    def __init__(self, client: EdgarClient | None = None) -> None:
        self.client = client or EdgarClient()

    @property
    def raw_dir(self) -> Path:
        """이 수집기의 raw 저장 디렉터리 (없으면 생성)."""
        path = settings.raw_data_dir / self.raw_subdir
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_raw(self, filename: str, content: str | bytes) -> Path:
        """원본 응답을 raw 폴더에 보관한다 (재처리 가능하도록)."""
        path = self.raw_dir / filename
        mode = "wb" if isinstance(content, bytes) else "w"
        encoding = None if isinstance(content, bytes) else "utf-8"
        with open(path, mode, encoding=encoding) as f:
            f.write(content)
        return path

    @abstractmethod
    def collect(self, *args: Any, **kwargs: Any) -> list[dict]:
        """원천에서 데이터를 수집해 정규화된 dict 리스트로 반환한다.

        구현체는 raw 보관 → 파싱 → 정규화 결과 반환까지 책임진다.
        DB 저장은 호출 측(scripts) 또는 별도 service 에서 수행한다.
        """
        raise NotImplementedError
