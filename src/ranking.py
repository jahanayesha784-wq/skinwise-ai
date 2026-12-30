"""Transparent configurable weighted ranking for product recommendations."""

from __future__ import annotations

from typing import Any

import pandas as pd

from config.settings import DEFAULT_RANKING_WEIGHTS
from src.data_processing import INGREDIENT_ALIASES, SKIN_TYPE_ALIASES, parse_multilabel


def validate_weights(weights: dict[str, float] | None) -> dict[str, float]:
    """Validate and normalize ranking weights so they sum to 1.0."""
    w = dict(DEFAULT_RANKING_WEIGHTS if weights is None else weights)
    total = sum(max(0.0, float(v)) for v in w.values())
    if total <= 0:
        return dict(DEFAULT_RANKING_WEIGHTS)
    return {k: max(0.0, float(v)) / total for k, v in w.items()}


def compute_product_subscores(
    row: pd.Series,
    user_profile: dict[str, Any],
    relevant_ingredients: list[str],
    relevant_categories: list[str],
    cosine_sim: float,
) -> dict[str, Any]:
    """Compute interpretable [0, 1] component scores and explanation strings."""
    user_skin = user_profile.get("skin_type", "Not sure")
    user_concerns = [c for c in user_profile.get("skin_concerns", []) if c != "Other / Not Sure"]
    pref_brands = {b.lower() for b in user_profile.get("preferred_brands", [])}
    pref_ings = {i.lower() for i in user_profile.get("preferred_ingredients", [])}
    rel_ings_low = {i.lower() for i in relevant_ingredients}

    prod_skins = parse_multilabel(row.get("skin_types"), aliases=SKIN_TYPE_ALIASES)
    prod_concerns = parse_multilabel(row.get("skin_concerns"))
    prod_ings = parse_multilabel(row.get("key_ingredients"), aliases=INGREDIENT_ALIASES)

    # 1. Concern relevance
    matched_concerns = [c for c in user_concerns if c in prod_concerns]
    if user_concerns:
        concern_score = len(matched_concerns) / len(user_concerns)
    else:
        concern_score = 0.5 if row.get("category") in {"Cleanser", "Moisturizer", "Sunscreen"} else 0.3

    # 2. Ingredient relevance
    matched_ings = [i for i in prod_ings if i.lower() in rel_ings_low]
    if rel_ings_low:
        # Saturate nicely when a product delivers >=2 evidence-mapped actives
        ing_score = min(1.0, len(matched_ings) / min(3, len(rel_ings_low)))
    else:
        ing_score = 0.4 if prod_ings else 0.2

    # 3. Skin-type compatibility (never punish unknown skin_types as incompatible)
    if user_skin == "Not sure" or not prod_skins:
        skin_score = 0.6
        skin_label = "General / Unspecified"
    elif user_skin in prod_skins:
        skin_score = 1.0
        skin_label = f"Suitable for {user_skin}"
    else:
        skin_score = 0.15
        skin_label = f"Formulated for {', '.join(prod_skins)}"

    # 4. Content similarity (TF-IDF cosine clamped to [0, 1])
    sim_score = float(max(0.0, min(1.0, cosine_sim)))

    # 5. Preference match (brand, preferred ingredients, verified fragrance-free, category fit)
    pref_points = 0.0
    if pref_brands and str(row.get("brand", "")).lower() in pref_brands:
        pref_points += 0.45
    if pref_ings and ({i.lower() for i in prod_ings} & pref_ings):
        pref_points += 0.35
    if user_profile.get("fragrance_free_only") and str(row.get("fragrance_free", "")) == "Yes":
        pref_points += 0.35
    if str(row.get("category", "")) in relevant_categories:
        pref_points += 0.20
    pref_score = min(1.0, pref_points)

    return {
        "concern_relevance": round(concern_score, 4),
        "ingredient_relevance": round(ing_score, 4),
        "skin_type_compatibility": round(skin_score, 4),
        "content_similarity": round(sim_score, 4),
        "preference_match": round(pref_score, 4),
        "matched_concerns": matched_concerns,
        "matched_ingredients": matched_ings,
        "compatibility_label": skin_label,
    }


def score_and_rank_candidates(
    candidates_df: pd.DataFrame,
    cosine_sims: list[float] | Any,
    user_profile: dict[str, Any],
    relevant_ingredients: list[str],
    relevant_categories: list[str],
    weights: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Apply transparent weighted ranking to safety-cleared, budget-eligible candidates."""
    if candidates_df.empty:
        return candidates_df.copy()

    w = validate_weights(weights)
    rows = []
    for pos, (_, row) in enumerate(candidates_df.iterrows()):
        sub = compute_product_subscores(
            row=row,
            user_profile=user_profile,
            relevant_ingredients=relevant_ingredients,
            relevant_categories=relevant_categories,
            cosine_sim=float(cosine_sims[pos]),
        )
        total_score = (
            w["concern_relevance"] * sub["concern_relevance"]
            + w["ingredient_relevance"] * sub["ingredient_relevance"]
            + w["skin_type_compatibility"] * sub["skin_type_compatibility"]
            + w["content_similarity"] * sub["content_similarity"]
            + w["preference_match"] * sub["preference_match"]
        )
        # Mild tie-breaker boost for explicitly compatible skin type + in-stock verification
        if str(row.get("availability_status", "")) == "In Stock":
            total_score += 0.01

        reason_parts: list[str] = []
        if sub["matched_concerns"]:
            reason_parts.append(f"Addresses {', '.join(sub['matched_concerns'])}")
        if sub["matched_ingredients"]:
            reason_parts.append(f"contains {', '.join(sub['matched_ingredients'][:3])}")
        if sub["compatibility_label"].startswith("Suitable"):
            reason_parts.append(sub["compatibility_label"].lower())
        if not reason_parts:
            reason_parts.append(f"Matches your {row.get('category', 'skincare')} profile via text similarity")

        enriched = row.to_dict()
        enriched.update({
            "final_score": round(float(total_score), 4),
            "concern_score": sub["concern_relevance"],
            "ingredient_score": sub["ingredient_relevance"],
            "compatibility_score": sub["skin_type_compatibility"],
            "similarity_score": sub["content_similarity"],
            "preference_score": sub["preference_match"],
            "compatibility_label": sub["compatibility_label"],
            "matched_concerns": "; ".join(sub["matched_concerns"]) if sub["matched_concerns"] else "General support",
            "matched_ingredients": "; ".join(sub["matched_ingredients"]),
            "recommendation_reason": "; ".join(reason_parts).capitalize() + ".",
        })
        rows.append(enriched)

    ranked_df = pd.DataFrame(rows).sort_values(
        by=["final_score", "price_pkr"],
        ascending=[False, True],
    ).reset_index(drop=True)
    return ranked_df
