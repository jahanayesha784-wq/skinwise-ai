"""Automated budget compliance and edge-case tests."""

from __future__ import annotations

import pytest

from src.recommendation_engine import RecommendationEngine


@pytest.fixture(scope="module")
def engine() -> RecommendationEngine:
    return RecommendationEngine()


def test_impossible_budget_returns_empty_with_clear_message(engine: RecommendationEngine) -> None:
    res = engine.recommend({
        "skin_type": "Oily",
        "skin_concerns": ["Acne / Pimples"],
        "budget_pkr": 150,
        "budget_mode": "Total skincare routine budget",
    })
    assert res.recommended_products.empty
    assert res.total_recommended_pkr == 0.0
    assert "no suitable verified products" in res.status_message.lower()


def test_routine_budget_mode_caps_combined_total(engine: RecommendationEngine) -> None:
    res = engine.recommend({
        "skin_type": "Combination",
        "skin_concerns": ["Acne / Pimples", "Dark Spots"],
        "budget_pkr": 2500,
        "budget_mode": "Total skincare routine budget",
    })
    assert not res.recommended_products.empty
    assert res.total_recommended_pkr <= 2500.0
    assert pytest.approx(res.recommended_products["price_pkr"].sum(), 0.01) == res.total_recommended_pkr


def test_product_purchase_budget_mode_caps_total_and_candidates(engine: RecommendationEngine) -> None:
    res = engine.recommend({
        "skin_type": "Dry",
        "skin_concerns": ["Dryness"],
        "budget_pkr": 1800,
        "budget_mode": "Total product purchase budget",
    })
    assert not res.recommended_products.empty
    assert res.total_recommended_pkr <= 1800.0
    assert (res.recommended_products["price_pkr"] <= 1800.0).all()
