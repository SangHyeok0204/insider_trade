"""대시보드 안내/설명 텍스트 (우측 상단 ⋮ 메뉴의 About 으로 노출). (Dashboard Form4 slice)

각 페이지의 `st.set_page_config(menu_items=MENU_ITEMS)` 로 주입한다.
화면 안내·도메인 주의사항을 홈 본문이 아니라 메뉴에 모아 홈을 깔끔하게 유지한다.
"""

from __future__ import annotations

ABOUT_MD = """
### 미국 기관보유·내부자거래 모니터링 대시보드
Global Ownership & Insider Flow Dashboard — Form 4 / 13F / 13D·13G

---

**화면 안내 (왼쪽 사이드바)**
- **01 Overview** — 전체 적재 요약
- **02 Stock View** — 종목별 상세 (내부자 거래 / 기관 보유 13F / 13D·G / Signal)
- **03 Investor View** — 기관별 포트폴리오 변화
- **04 Insider View** — 내부자 거래 중심
- **05 13D/13G Events** — 대량보유 이벤트
- **06 Theme View** — 테마별 수급

---

**도메인 주의사항**
- **13F** 는 분기 말 기준 보유 현황 → **분기 지연 데이터**입니다.
- **Form 4 매도(S)** 는 항상 부정 신호가 아닙니다. 거래 코드와 플래그(10b5-1 계획거래·옵션행사)를
  함께 확인하세요. 공개시장 매수/매도(P/S)가 신호로서 더 의미 있습니다.

---

현재: **Form 4(내부자)** 수집·표시 가능. 13F / 13D·G / Signal 은 이후 Phase 에서 추가됩니다.
"""

# 모든 페이지의 set_page_config(menu_items=...) 에 주입 → ⋮ 메뉴 > About 으로 노출
MENU_ITEMS = {"about": ABOUT_MD}
