from __future__ import annotations

from vcelltcm.tools.scoring import compute_damage_score, compute_rescue_score, vector_distance


def test_vector_distance_euclidean() -> None:
    assert vector_distance({"a": 0.0}, {"a": 3.0}) == 3.0


def test_damage_score_positive_when_perturbed_is_farther() -> None:
    score = compute_damage_score({"a": 1.0}, {"a": 0.0}, {"a": 3.0})
    assert score > 0


def test_rescue_score_positive_when_treated_is_closer() -> None:
    score = compute_rescue_score({"a": 3.0}, {"a": 0.0}, {"a": 1.0})
    assert score > 0
