"""전체 스케줄러 실행 스크립트 (계획서 16장). 스캐폴드 — Phase 7.

실행:
    python scripts/run_all_jobs.py

APScheduler 로 Form 4 / 13D·13G / 13F / aggregation 을 주기 실행한다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.scheduler.jobs import build_scheduler  # noqa: E402


def main() -> None:
    try:
        scheduler = build_scheduler()
    except NotImplementedError as exc:
        print(f"[scheduler] 아직 미구현(Phase 7): {exc}")
        return
    scheduler.start()
    print("[scheduler] 시작됨. Ctrl+C 로 종료.")


if __name__ == "__main__":
    main()
