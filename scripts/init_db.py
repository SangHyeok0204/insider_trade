"""DB 초기화 스크립트.

- data/raw, data/processed 디렉터리 생성
- 모든 테이블 생성 (이미 있으면 건너뜀)
- theme_master 에 예시 테마 시드 (없을 때만)

실행 (프로젝트 루트에서):
    python scripts/init_db.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# 프로젝트 루트를 import 경로에 추가
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from sqlalchemy import select  # noqa: E402

from config.settings import settings  # noqa: E402
from src.db.database import SessionLocal, engine, init_db  # noqa: E402
from src.db.models import ThemeMaster  # noqa: E402

EXAMPLE_THEMES = [
    ("Magnificent 7", "Apple, Microsoft, Alphabet, Amazon, Nvidia, Meta, Tesla"),
    ("AI Semiconductor", "AI 반도체 (GPU/HBM/파운드리 등)"),
    ("AI Software", "AI 소프트웨어/플랫폼"),
    ("Cloud", "클라우드 인프라/서비스"),
    ("Data Center", "데이터센터"),
    ("Power Infrastructure", "전력 인프라"),
    ("Cybersecurity", "사이버보안"),
    ("Aerospace & Defense", "항공우주·방산"),
    ("Big Pharma", "대형 제약"),
    ("Obesity Drug", "비만 치료제"),
]


def ensure_dirs() -> None:
    settings.raw_data_dir.mkdir(parents=True, exist_ok=True)
    settings.processed_data_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("form4", "13f", "13d_13g"):
        (settings.raw_data_dir / sub).mkdir(parents=True, exist_ok=True)


def seed_themes() -> int:
    """예시 테마를 시드한다 (중복 없이). 생성된 수 반환."""
    created = 0
    with SessionLocal() as db:
        for name, desc in EXAMPLE_THEMES:
            exists = db.scalar(select(ThemeMaster).where(ThemeMaster.theme_name == name))
            if not exists:
                db.add(ThemeMaster(theme_name=name, description=desc))
                created += 1
        db.commit()
    return created


def main() -> None:
    print(f"[init_db] DB: {engine.url.render_as_string(hide_password=True)}")
    ensure_dirs()
    print("[init_db] data 디렉터리 준비 완료")
    init_db()
    print("[init_db] 테이블 생성 완료")
    created = seed_themes()
    print(f"[init_db] 테마 시드: {created}건 신규 생성")
    print("[init_db] 완료")


if __name__ == "__main__":
    main()
