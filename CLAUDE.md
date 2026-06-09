# CLAUDE.md — Global Ownership & Insider Flow Dashboard

This file is loaded automatically at session start by Claude Code. It defines **how** you work in this repo. After loading, read the other two files in order:

1. **AGENTS.md** — what this project is (roles, workflow, build/test, invariants)
2. **SPRINT.md** — where we are right now (current sprint state and gates)

Reference: https://github.com/stel1os/ai-sdd-sop

---

## Working rules

이 네 규칙은 역할·스프린트 단계와 무관하게 모든 행동에 적용된다.

1. **Think before coding.** 가정을 명시한다. 모호하면 여러 해석을 제시하고 묻는다 — 절대 추측하지 않는다.
2. **Simplest solution first.** 동작하는 가장 단순한 것을 구현한다. 요청되지 않은 추상화·유연성·예외처리를 더하지 않는다.
3. **Surgical changes only.** 태스크가 요구하는 것만 수정한다. 인접 개선은 명시 승인 필요 — 코드가 잘못돼 보여도.
4. **Plan, then verify.** 멀티스텝 작업은 검증 체크포인트가 있는 간단한 플랜을 먼저 제시하고, 성공 기준을 측정 가능하게 정의한다.

## 프로젝트 고유 행동규칙

5. **실구현 사용자 승인제.** 실구현은 사용자가 명시적으로 지시("구현해"/"Phase N 진행")하기 전까지 하지 않는다. 골격/설계/검증/분석은 OK. **다음 Phase를 임의로 시작하지 말고 제안만 한다.** `NotImplementedError(... Phase N)` 스텁은 설계된 placeholder이지 버그가 아니다 (상세는 `AGENTS.md`).

---

## Escalation

spec이 모호·불완전·자기모순이면 `AGENTS.md`의 **Spec Amendment Protocol**을 따른다. 멈추고, spec 이슈를 열고, 사용자 승인을 기다린다. 절대 조용히 재해석하지 않는다.

---

## Reference

- `SPEC.md` — 단일 진실 원천(FR-xxx / INV-xxx)
- `AGENTS.md` — 역할·워크플로·빌드/테스트·프로젝트 사실
- `SPRINT.md` — 현재 스프린트 상태 (매 세션 읽기)
- `specs/` — 승인된 설계 · `plans/` — 빌드 로드맵
- SOP: https://github.com/stel1os/ai-sdd-sop

---

프로젝트 사실은 `AGENTS.md`, 스프린트 상태는 `SPRINT.md`에 둔다. 이 파일에는 프로젝트 전역 **행동** 규칙만 추가한다.
위 1~4 규칙은 Andrej Karpathy의 2026년 1월 CLAUDE.md 프레임워크(Think Before Coding / Simplicity First / Surgical Changes / Goal-Driven Execution)에서 가져왔다.
