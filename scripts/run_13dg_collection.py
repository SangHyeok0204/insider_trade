"""13D/13G 수집 실행 스크립트. 스캐폴드 — Phase 4.

실행:
    python scripts/run_13dg_collection.py --cik <cik>
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.collectors.thirteen_dg_collector import ThirteenDGCollector  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="13D/13G 대량보유 이벤트 수집")
    parser.add_argument("--cik", default=None, help="발행사 또는 투자자 CIK")
    parser.add_argument("--since", default=None, help="수집 시작일 (YYYY-MM-DD)")
    args = parser.parse_args()

    collector = ThirteenDGCollector()
    print(f"[13dg] 수집 시작 (cik={args.cik}, since={args.since})")
    try:
        records = collector.collect(cik=args.cik, since=args.since)
    except NotImplementedError as exc:
        print(f"[13dg] 아직 미구현(Phase 4): {exc}")
        return
    print(f"[13dg] 수집 완료: {len(records)}건")


if __name__ == "__main__":
    main()
