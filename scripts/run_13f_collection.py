"""13F 수집 실행 스크립트. 스캐폴드 — Phase 3.

실행:
    python scripts/run_13f_collection.py --cik <investor_cik>
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.collectors.thirteen_f_collector import ThirteenFCollector  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="13F 기관 보유 현황 수집")
    parser.add_argument("--cik", required=True, help="기관(투자자) CIK")
    parser.add_argument("--limit", type=int, default=4, help="가져올 최근 분기 수")
    args = parser.parse_args()

    collector = ThirteenFCollector()
    print(f"[13f] investor CIK={args.cik} 수집 시작")
    try:
        records = collector.collect(args.cik, limit=args.limit)
    except NotImplementedError as exc:
        print(f"[13f] 아직 미구현(Phase 3): {exc}")
        return
    print(f"[13f] 수집 완료: {len(records)}건")


if __name__ == "__main__":
    main()
