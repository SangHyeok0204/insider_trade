"""점수화 로직 테스트. 세부 점수는 Phase 5."""

from src.services.scoring import ScoreComponents, final_ownership_score


def test_final_ownership_score_weighted_sum():
    # FR-030: 기본 가중치(0.4/0.4/0.2) 기준 가중합 검증
    comp = ScoreComponents(
        insider_signal=10.0, institutional_accumulation=5.0, beneficial_ownership=2.0
    )
    score = final_ownership_score(comp)
    assert score == 0.4 * 10.0 + 0.4 * 5.0 + 0.2 * 2.0
