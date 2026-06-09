"""Form 4 수집 실행 스크립트 (계획서 16장).

실행:
    python scripts/run_form4_collection.py --cik 1318605

상태: 스캐폴드. collector 호출 wiring 만 되어 있으며 실제 수집은 Phase 2.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.collectors.form4_collector import Form4Collector  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Form 4 내부자 거래 수집")
    parser.add_argument("--cik", required=True, help="발행사 CIK (예: 1318605 = Tesla)")
    parser.add_argument("--limit", type=int, default=50, help="가져올 최근 Form 4 수")
    args = parser.parse_args()

    collector = Form4Collector()
    print(f"[form4] CIK={args.cik} 수집 시작 (limit={args.limit})")
    try:
        records = collector.collect(args.cik, limit=args.limit)
    except NotImplementedError as exc:
        print(f"[form4] 아직 미구현(Phase 2): {exc}")
        return

    # TODO(Phase 2): records 를 DB(insider_transactions) 에 중복 방지 저장
    print(f"[form4] 수집 완료: {len(records)}건")


if __name__ == "__main__":
    main()
