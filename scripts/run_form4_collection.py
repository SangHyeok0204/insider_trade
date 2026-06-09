"""Form 4 수집 실행 스크립트 (계획서 16장). (Phase 2)

실행 (프로젝트 루트에서, .env 의 SEC_USER_AGENT 설정 필수):
    python scripts/run_form4_collection.py --cik 1318605

흐름: Form4Collector.collect → 정규화 dict → crud.persist_form4_records 로 적재.
중복(accession) 은 자동 스킵된다 (INV-004). 재실행해도 안전(멱등).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.collectors.form4_collector import Form4Collector  # noqa: E402
from src.db import crud  # noqa: E402
from src.db.database import SessionLocal  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Form 4 내부자 거래 수집")
    parser.add_argument("--cik", required=True, help="발행사 CIK (예: 1318605 = Tesla)")
    parser.add_argument("--limit", type=int, default=50, help="가져올 최근 Form 4 공시 수")
    args = parser.parse_args()

    collector = Form4Collector()
    print(f"[form4] CIK={args.cik} 수집 시작 (limit={args.limit})")
    try:
        records = collector.collect(args.cik, limit=args.limit)
    except RuntimeError as exc:  # SEC_USER_AGENT 미설정 등 (FR-005)
        print(f"[form4] 수집 불가: {exc}")
        return

    print(f"[form4] 파싱 완료: 거래 {len(records)}건")

    with SessionLocal() as db:
        result = crud.persist_form4_records(db, records)
    print(
        f"[form4] 적재 완료: 신규공시 {result['filings']}건 / "
        f"중복스킵 {result['skipped_filings']}건 / 거래 {result['transactions']}건"
    )


if __name__ == "__main__":
    main()
