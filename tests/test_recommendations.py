"""Automated tests for RecommendationEngine, safety exclusions, ranking, and catalogue filters."""

from __future__ import annotations

import pytest

from src.product_catalogue import ProductCatalogue
from src.recommendation_engine import RecommendationEngine


@pytest.fixture(scope="module")
def engine() -> RecommendationEngine:
    return RecommendationEngine()


@pytest.mark.parametrize(
    "profile",
    [
        {"skin_type": "Oily", "skin_concerns": ["Acne / Pimples", "Excess Oil"], "budget_pkr": 3000},
        {"skin_type": "Dry", "skin_concerns": ["Dryness", "Uneven Skin Tone"], "budget_pkr": 5000},
        {"skin_type": "Combination", "skin_concerns": ["Dark Spots", "Acne Marks"], "budget_pkr": 4000},
        {"skin_type": "Sensitive", "skin_concerns": ["Redness", "Dryness"], "budget_pkr": 2500},
    ],
)
def test_part17_core_scenarios_succeed_and_respect_budget(engine: RecommendationEngine, profile: dict) -> None:
    res = engine.recommend(profile)
    assert not res.recommended_products.empty
    assert res.total_recommended_pkr <= profile["budget_pkr"]
    assert all(res.recommended_products["availability_status"] != "Out of Stock")
    assert all(res.recommended_products["recommendation_reason"].str.len() > 5)


def test_sensitivity_and_allergy_exclusions_override_similarity(engine: RecommendationEngine) -> None:
    res = engine.recommend({
        "skin_type": "Oily",
        "skin_concerns": ["Acne / Pimples", "Excess Oil"],
        "budget_pkr": 5000,
        "allergies": ["Salicylic Acid", "Niacinamide"],
    })
    assert res.excluded_safety_count > 0
    if not res.recommended_products.empty:
        combined_text = (
            res.recommended_products["key_ingredients"].fillna("")
            + " "
            + res.recommended_products["ingredients"].fillna("")
            + " "
            + res.recommended_products["product_name"].fillna("")
        ).str.lower()
        assert not combined_text.str.contains("salicylic acid").any()
        assert not combined_text.str.contains("niacinamide").any()


def test_fragrance_free_preference_excludes_known_fragranced(engine: RecommendationEngine) -> None:
    res = engine.recommend({
        "skin_type": "Sensitive",
        "skin_concerns": ["Redness", "Irritation"],
        "budget_pkr": 5000,
        "fragrance_free_only": True,
    })
    assert res.excluded_safety_count > 0
    if not res.recommended_products.empty:
        assert not (res.recommended_products["fragrance_free"] == "No").any()


def test_single_concern_and_concise_category_selection(engine: RecommendationEngine) -> None:
    res = engine.recommend({
        "skin_type": "Normal",
        "skin_concerns": ["Dark Spots"],
        "budget_pkr": 6000,
    })
    assert not res.recommended_products.empty
    assert len(res.recommended_products) <= 4
    # No duplicate cleansers/moisturizers/sunscreens
    for core_cat in ("Cleanser", "Moisturizer", "Sunscreen"):
        assert (res.recommended_products["category"] == core_cat).sum() <= 1


def test_catalogue_filter_and_similar_products() -> None:
    cat = ProductCatalogue()
    filtered = cat.filter_products(categories=["Sunscreen"], max_price=2000)
    assert not filtered.empty
    assert (filtered["category"] == "Sunscreen").all()
    assert (filtered["price_pkr"] <= 2000).all()

    first_id = str(filtered.iloc[0]["product_id"])
    sims = cat.get_similar_products(first_id, top_k=3)
    assert len(sims) == 3
    assert first_id not in set(sims["product_id"])


def test_routine_generator_orders_am_pm_and_avoids_stacking_strong_actives(engine: RecommendationEngine) -> None:
    import pandas as pd
    from src.routine_generator import generate_personalized_routine

    res = engine.recommend({
        "skin_type": "Combination",
        "skin_concerns": ["Dark Spots", "Acne Marks"],
        "budget_pkr": 5000,
    })
    routine = generate_personalized_routine(res.recommended_products, res.normalized_profile)
    assert len(routine.am_steps) >= 1
    assert len(routine.pm_steps) >= 1
    assert all(s.category != "Sunscreen" for s in routine.pm_steps)

    # Verify Retinoid + Glycolic Acid conflict prevention on synthetic recommended rows
    conflict_df = pd.DataFrame([
        {"product_id": "PRD-A", "product_name": "Gentle Cleanser", "brand": "B", "category": "Cleanser", "price_pkr": 900.0, "product_url": "https://example.com/a", "key_ingredients": "Glycerin", "usage_time": "AM & PM", "precautions": "None"},
        {"product_id": "PRD-B", "product_name": "Retinol Night Serum", "brand": "B", "category": "Serum", "price_pkr": 1500.0, "product_url": "https://example.com/b", "key_ingredients": "Retinoids", "usage_time": "PM", "precautions": "PM only"},
        {"product_id": "PRD-C", "product_name": "Glycolic Acid Peel", "brand": "B", "category": "Exfoliant", "price_pkr": 1200.0, "product_url": "https://example.com/c", "key_ingredients": "Glycolic Acid", "usage_time": "PM", "precautions": "PM only"},
    ])
    conflict_routine = generate_personalized_routine(conflict_df, {"skin_type": "Oily"})
    assert all("Retinoids" not in s.relevant_ingredients for s in conflict_routine.am_steps)
    assert any("alternate nights" in n.lower() for n in conflict_routine.safety_notes)
    pm_treatments = [s for s in conflict_routine.pm_steps if s.role == "Targeted Treatment"]
    assert len(pm_treatments) == 1

