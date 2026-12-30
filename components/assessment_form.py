"""Reusable Manual Skin Assessment questionnaire component (Part 4 Page 4)."""

from __future__ import annotations

from typing import Any

import streamlit as st

from config.settings import BUDGET_MODES, SUPPORTED_CONCERNS, SUPPORTED_SKIN_TYPES
from src.validation import validate_budget_input


def render_manual_assessment_form(
    available_brands: list[str],
    available_ingredients: list[str],
    initial_data: dict[str, Any] | None = None,
    submit_label: str = "Analyze My Skin",
) -> tuple[bool, dict[str, Any] | None]:
    """Render the manual skin assessment form and return (submitted_valid, profile_dict)."""
    defaults = initial_data or {}
    default_skin = defaults.get("skin_type", "Not sure")
    if default_skin not in SUPPORTED_SKIN_TYPES:
        default_skin = "Not sure"

    default_concerns = [c for c in defaults.get("skin_concerns", []) if c in SUPPORTED_CONCERNS]
    default_budget = int(defaults.get("budget_pkr") or 3500)
    default_mode = defaults.get("budget_mode", BUDGET_MODES[0])
    if default_mode not in BUDGET_MODES:
        default_mode = BUDGET_MODES[0]

    with st.form("manual_skin_assessment_form"):
        st.markdown("#### 1. Skin Type")
        skin_type = st.radio(
            "Select the option that best describes your skin overall:",
            options=list(SUPPORTED_SKIN_TYPES),
            index=list(SUPPORTED_SKIN_TYPES).index(default_skin),
            horizontal=True,
            key="form_skin_type",
        )

        st.markdown("#### 2. Skin Concerns")
        skin_concerns = st.multiselect(
            "Select one or more skin concerns you would like to address:",
            options=list(SUPPORTED_CONCERNS),
            default=default_concerns,
            key="form_skin_concerns",
        )

        st.markdown("#### 3. Budget (PKR)")
        b_col1, b_col2 = st.columns([1, 1.4])
        with b_col1:
            budget_pkr = st.number_input(
                "Enter your budget in Pakistani Rupees (PKR):",
                min_value=100,
                max_value=250000,
                value=max(100, min(250000, default_budget)),
                step=100,
                key="form_budget_pkr",
            )
        with b_col2:
            budget_mode = st.radio(
                "What does this budget represent?",
                options=list(BUDGET_MODES),
                index=list(BUDGET_MODES).index(default_mode),
                key="form_budget_mode",
            )

        st.markdown("#### 4. Preferences & Known Sensitivities (Optional)")
        p_col1, p_col2 = st.columns(2)
        with p_col1:
            preferred_brands = st.multiselect(
                "Preferred Pakistani brands (optional):",
                options=available_brands,
                default=[b for b in defaults.get("preferred_brands", []) if b in available_brands],
                key="form_pref_brands",
            )
            preferred_ingredients = st.multiselect(
                "Preferred ingredients (optional):",
                options=available_ingredients,
                default=[i for i in defaults.get("preferred_ingredients", []) if i in available_ingredients],
                key="form_pref_ings",
            )
            fragrance_free_only = st.checkbox(
                "Prefer fragrance-free products only",
                value=bool(defaults.get("fragrance_free_only", False)),
                key="form_frag_free",
            )
        with p_col2:
            avoided_ingredients = st.multiselect(
                "Ingredients you prefer to avoid (optional):",
                options=available_ingredients,
                default=[i for i in defaults.get("avoided_ingredients", []) if i in available_ingredients],
                key="form_avoid_ings",
            )
            allergies = st.multiselect(
                "Confirmed ingredient sensitivities or allergies (strictly excluded):",
                options=available_ingredients,
                default=[i for i in defaults.get("allergies", []) if i in available_ingredients],
                help="Confirmed sensitivities strictly override recommendation similarity scores.",
                key="form_allergies",
            )
            extra_notes = st.text_input(
                "Other skincare preferences (optional):",
                value=str(defaults.get("extra_notes", "")),
                placeholder="e.g., lightweight gel textures, minimal routine",
                key="form_extra_notes",
            )

        submitted = st.form_submit_button(submit_label, type="primary", use_container_width=True)

    if not submitted:
        return False, None

    if not skin_concerns:
        st.error("Please select at least one skin concern (or 'Other / Not Sure').")
        return False, None

    ok_budget, budget_err = validate_budget_input(budget_pkr)
    if not ok_budget:
        st.error(budget_err)
        return False, None

    overlap = set(preferred_ingredients) & set(allergies)
    if overlap:
        st.error(f"Ingredient(s) {', '.join(sorted(overlap))} cannot be in both Preferred and Allergies.")
        return False, None

    return True, {
        "skin_type": skin_type,
        "skin_concerns": skin_concerns,
        "budget_pkr": float(budget_pkr),
        "budget_mode": budget_mode,
        "fragrance_free_only": fragrance_free_only,
        "preferred_brands": preferred_brands,
        "preferred_ingredients": preferred_ingredients,
        "avoided_ingredients": avoided_ingredients,
        "allergies": allergies,
        "extra_notes": extra_notes.strip(),
    }
