"""Personalized Morning (AM) and Evening (PM) skincare routine generator.

Organizes verified recommended catalogue products into safe, step-ordered
routines while preventing potentially irritating active ingredient stacking.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from src.data_processing import INGREDIENT_ALIASES, is_unknown, parse_multilabel

PM_ONLY_ACTIVES: set[str] = {"Retinoids", "Glycolic Acid"}
STRONG_EXFOLIATING_ACTIVES: set[str] = {"Retinoids", "Salicylic Acid", "Glycolic Acid", "Benzoyl Peroxide"}
AM_PREFERRED_ACTIVES: set[str] = {"Vitamin C", "Broad-Spectrum UV Filters"}


@dataclass
class RoutineStep:
    """One ordered step inside a Morning or Evening routine."""

    step_number: int
    role: str
    product_id: str
    product_name: str
    brand: str
    category: str
    price_pkr: float
    product_url: str
    relevant_ingredients: str
    usage_instructions: str
    precautions: str


@dataclass
class PersonalizedRoutine:
    """Structured AM and PM skincare routine derived strictly from verified products."""

    am_steps: list[RoutineStep] = field(default_factory=list)
    pm_steps: list[RoutineStep] = field(default_factory=list)
    safety_notes: list[str] = field(default_factory=list)
    missing_essentials_notes: list[str] = field(default_factory=list)


def _has_active(row: dict[str, Any], active_set: set[str]) -> set[str]:
    ings = set(parse_multilabel(row.get("key_ingredients"), aliases=INGREDIENT_ALIASES))
    title = str(row.get("product_name", "")).lower()
    if "retinol" in title or "retinoid" in title:
        ings.add("Retinoids")
    if "glycolic" in title:
        ings.add("Glycolic Acid")
    if "salicylic" in title:
        ings.add("Salicylic Acid")
    return ings & active_set


def _usage_instruction_for_role(category: str, period: str, ings: list[str]) -> str:
    if category == "Cleanser":
        return f"Gently massage onto damp skin for 30–60 seconds and rinse with lukewarm water ({period})."
    if category == "Toner":
        return f"Pat a small amount onto clean skin before serums or moisturizer ({period})."
    if category in {"Serum", "Treatment"}:
        if "Retinoids" in ings or "Glycolic Acid" in ings:
            return "Apply a pea-sized/thin layer to dry skin 2–3 evenings per week initially; increase only as tolerated."
        return f"Apply 2–3 drops (or a thin layer) onto clean skin before moisturizing ({period})."
    if category == "Exfoliant":
        return "Use gently 1–2 evenings per week; avoid scrubbing harshly."
    if category == "Moisturizer":
        return f"Smooth an even layer over face and neck to lock in hydration ({period})."
    if category == "Sunscreen":
        return "Apply generously (two-finger rule) as the final morning step 15 minutes before sun exposure; reapply every 2 hours outdoors."
    return f"Use as directed on product packaging ({period})."


def generate_personalized_routine(
    recommended_df: pd.DataFrame,
    user_profile: dict[str, Any],
) -> PersonalizedRoutine:
    """Build Morning (AM) and Evening (PM) routines from verified recommended products."""
    if recommended_df is None or recommended_df.empty:
        return PersonalizedRoutine(
            safety_notes=["No recommended products were available to assemble a routine."],
        )

    records = recommended_df.to_dict(orient="records")
    safety_notes: list[str] = []
    missing_notes: list[str] = []
    skin_type = user_profile.get("skin_type", "Not sure")

    cleansers = [r for r in records if r.get("category") == "Cleanser"]
    moisturizers = [r for r in records if r.get("category") == "Moisturizer"]
    sunscreens = [r for r in records if r.get("category") == "Sunscreen"]
    treatments = [r for r in records if r.get("category") in {"Serum", "Treatment", "Toner", "Exfoliant"}]

    am_candidates: list[tuple[str, dict[str, Any]]] = []
    pm_candidates: list[tuple[str, dict[str, Any]]] = []

    # 1. Cleanser (AM & PM)
    if cleansers:
        am_candidates.append(("Cleanser", cleansers[0]))
        pm_candidates.append(("Cleanser", cleansers[0]))
    else:
        missing_notes.append("No dedicated Cleanser fell within the current selection; use a mild, non-stripping facial cleanser.")

    # 2. Treatment / Serum placement with conflict avoidance
    pm_strong_used = False
    am_treatment_used = False
    for tr in treatments:
        usage_time = str(tr.get("usage_time", "unknown"))
        pm_only_hits = _has_active(tr, PM_ONLY_ACTIVES)
        strong_hits = _has_active(tr, STRONG_EXFOLIATING_ACTIVES)
        am_pref_hits = _has_active(tr, AM_PREFERRED_ACTIVES)

        if pm_only_hits or usage_time == "PM":
            if pm_strong_used and strong_hits:
                safety_notes.append(
                    f"Irritation guard: Avoid layering {tr['product_name']} on the same evening as another exfoliating/retinoid treatment; alternate nights."
                )
            else:
                pm_candidates.append(("Targeted Treatment", tr))
                if strong_hits:
                    pm_strong_used = True
        elif usage_time == "AM" or (am_pref_hits and not strong_hits):
            if not am_treatment_used:
                am_candidates.append(("Targeted Treatment", tr))
                am_treatment_used = True
        else:
            # Gentle/versatile actives (e.g., Niacinamide, Hyaluronic Acid, Centella) can support AM or PM
            if strong_hits:
                if not pm_strong_used:
                    pm_candidates.append(("Targeted Treatment", tr))
                    pm_strong_used = True
                else:
                    safety_notes.append(
                        f"Irritation guard: {tr['product_name']} contains an active exfoliant; use on alternate nights rather than stacking."
                    )
            else:
                if not am_treatment_used:
                    am_candidates.append(("Targeted Treatment", tr))
                    am_treatment_used = True
                elif len([x for x in pm_candidates if x[0] == "Targeted Treatment"]) == 0:
                    pm_candidates.append(("Targeted Treatment", tr))

    # 3. Moisturizer (AM & PM unless specifically Night-only)
    if moisturizers:
        m = moisturizers[0]
        if "night" in str(m.get("product_name", "")).lower() or str(m.get("usage_time", "")) == "PM":
            pm_candidates.append(("Moisturizer", m))
        else:
            am_candidates.append(("Moisturizer", m))
            pm_candidates.append(("Moisturizer", m))
    else:
        missing_notes.append("No Moisturizer fell within the current selection; pair active treatments with a simple barrier moisturizer if skin feels dry.")

    # 4. Sunscreen (AM only)
    if sunscreens:
        am_candidates.append(("Sunscreen", sunscreens[0]))
    else:
        missing_notes.append(
            "Sun Protection Reminder: No Sunscreen fit inside this budget selection, but daily broad-spectrum SPF 30+ every morning is essential—especially when targeting acne marks or pigmentation."
        )

    if skin_type == "Sensitive":
        safety_notes.append("Sensitive skin routine note: Introduce only one new product at a time (every 5–7 days) after a patch test.")

    def _build_steps(items: list[tuple[str, dict[str, Any]]], period: str) -> list[RoutineStep]:
        steps: list[RoutineStep] = []
        for idx, (role, row) in enumerate(items, start=1):
            ings = parse_multilabel(row.get("key_ingredients"), aliases=INGREDIENT_ALIASES)
            ing_str = ", ".join(ings) if ings else "See full product packaging"
            precaution = str(row.get("precautions", "")).strip()
            if not precaution or is_unknown(precaution):
                precaution = "Patch-test before first use."
            steps.append(
                RoutineStep(
                    step_number=idx,
                    role=role,
                    product_id=str(row.get("product_id", "")),
                    product_name=str(row.get("product_name", "")),
                    brand=str(row.get("brand", "")),
                    category=str(row.get("category", "")),
                    price_pkr=float(row.get("price_pkr", 0.0)),
                    product_url=str(row.get("product_url", "")),
                    relevant_ingredients=ing_str,
                    usage_instructions=_usage_instruction_for_role(str(row.get("category", "")), period, ings),
                    precautions=precaution,
                )
            )
        return steps

    return PersonalizedRoutine(
        am_steps=_build_steps(am_candidates, "AM"),
        pm_steps=_build_steps(pm_candidates, "PM"),
        safety_notes=safety_notes,
        missing_essentials_notes=missing_notes,
    )
