"""Page 6: Skin Analysis Report (Explicit Source Attribution)."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import streamlit as st

from components.navigation import navigate_to, set_page
from components.styling import (
    render_disclaimer_banner,
    render_html,
    render_journey_stepper,
    render_moving_stickers_bar,
    render_page_header,
)


def render(services: dict[str, Any]) -> None:
    """Render the unified Skin Analysis Report distinguishing user, CV, ML, and evidence layers."""
    render_page_header(
        title="Your Skin Analysis Report",
        subtitle="Transparent breakdown separating your inputs, AI observations, and evidence-informed ingredients.",
        badge="Unified Skin Profile",
        cartoon="sparkle_serum",
    )
    render_journey_stepper("skin_analysis")
    render_moving_stickers_bar("Your Floral Skin Insights")
    render_disclaimer_banner()

    unified = st.session_state.get("unified_profile")
    rec_res = st.session_state.get("recommendation_result")
    if not unified or rec_res is None:
        st.info("You haven't completed a skin assessment yet.")
        if st.button("Start Your Skin Assessment", type="primary", key="report_start_btn"):
            navigate_to("assessment_method")
        return

    norm = rec_res.normalized_profile
    guidance = rec_res.ingredient_guidance

    skin_type_esc = html.escape(str(norm["skin_type"]))
    concerns_esc = html.escape(", ".join(norm["skin_concerns"]))
    budget_mode_esc = html.escape(str(norm["budget_mode"]))
    allergies_esc = html.escape(", ".join(norm["allergies"])) if norm["allergies"] else "None specified"
    avoided_esc = html.escape(", ".join(norm["avoided_ingredients"])) if norm["avoided_ingredients"] else "None specified"
    notes_raw = str(unified.get("extra_notes", "")).strip()
    notes_html = f"<p><strong>Preferences Note:</strong> {html.escape(notes_raw)}</p>" if notes_raw else ""

    col1, col2 = st.columns(2)
    with col1:
        render_html(
            f"""
            <div class="sw-card sw-card-sage">
                <span class="sw-badge sw-badge-sage">1. User-Provided Profile</span>
                <h3>Your Confirmed Inputs</h3>
                <p><strong>Skin Type:</strong> {skin_type_esc}</p>
                <p><strong>Selected Concerns:</strong> {concerns_esc}</p>
                <p><strong>Budget:</strong> PKR {norm['budget_pkr']:,.0f} ({budget_mode_esc})</p>
                <p><strong>Fragrance-Free Only:</strong> {'Yes' if norm['fragrance_free_only'] else 'No preference'}</p>
                <p><strong>Confirmed Allergies / Sensitivities:</strong> {allergies_esc}</p>
                <p><strong>Ingredients to Avoid:</strong> {avoided_esc}</p>
                {notes_html}
            </div>
            """
        )

    with col2:
        img_obs = unified.get("confirmed_image_observation")
        confirmed_img = st.session_state.get("confirmed_image_findings")
        if confirmed_img and img_obs:
            pred_esc = html.escape(str(confirmed_img.get("predicted_observation", "")))
            obs_esc = html.escape(str(img_obs))
            cv_body = (
                f"<p><strong>Model Output:</strong> {pred_esc} "
                f"({confirmed_img.get('confidence', 0) * 100:.1f}% probability)</p>"
                f"<p><strong>User Confirmation:</strong> {obs_esc}</p>"
                f"<p><strong>Scope Limit:</strong> Visual model checks visible acne-like lesions only; "
                f"skin type and allergies come strictly from your inputs.</p>"
            )
        else:
            cv_body = (
                "<p><strong>No Facial Image Analyzed:</strong> This report uses your Manual Skin Assessment inputs "
                "(no Computer Vision image inference was run).</p>"
            )

        render_html(
            f"""
            <div class="sw-card sw-card-lavender">
                <span class="sw-badge sw-badge-lavender">2. Computer Vision & 3. ML Matching</span>
                <h3>AI Observations & Retrieval</h3>
                {cv_body}
                <p style="margin-bottom:0;"><strong>ML Content Similarity:</strong> TF-IDF (1,200 terms) + Cosine Similarity matched your profile against 145 verified Pakistani skincare products, with hard safety & budget rules applied first.</p>
            </div>
            """
        )

    # Layer 4: Evidence-Informed Ingredients & Categories
    st.markdown("### 4. Evidence-Informed Ingredients & Categories")
    cat_pills = "".join(f'<span class="sw-badge sw-badge-teal">{html.escape(c)}</span>' for c in guidance.relevant_categories)
    render_html(f"<div style='margin-bottom:0.6rem;'><strong>Recommended Focus Categories:</strong> {cat_pills}</div>")

    if guidance.relevant_ingredients:
        ing_rows = []
        for item in guidance.relevant_ingredients:
            ing_rows.append({
                "Ingredient": item.get("ingredient_name", ""),
                "Category": item.get("ingredient_category", "Active"),
                "Potential Benefits": item.get("potential_benefits", ""),
                "Irritation Risk": item.get("possible_irritation_risk", "Check sensitivity"),
                "Evidence Source": item.get("evidence_source", "AAD / DermNet NZ / NCBI"),
            })
        st.dataframe(pd.DataFrame(ing_rows), use_container_width=True, hide_index=True)

    m_col, p_col = st.columns(2)
    with m_col:
        missing_items = []
        if norm["skin_type"] == "Not sure":
            missing_items.append("Exact skin type marked as 'Not sure'—compatibility leans toward gentle universal formulas.")
        if not unified.get("confirmed_image_observation"):
            missing_items.append("No facial photograph provided (optional).")
        if not norm["allergies"]:
            missing_items.append("No known ingredient allergies listed; always patch-test new products.")
        if not missing_items:
            missing_items.append("All core profile inputs were provided.")
        missing_li = "".join(f"<li>{html.escape(m)}</li>" for m in missing_items)
        render_html(
            f"""
            <div class="sw-card sw-card-amber">
                <span class="sw-badge sw-badge-amber">Profile Completeness</span>
                <h4 style="margin-top:0.3rem;">Missing or Unverified Information</h4>
                <ul style="margin-bottom:0;">{missing_li}</ul>
            </div>
            """
        )

    with p_col:
        prec_li = "".join(f"<li>{html.escape(p)}</li>" for p in guidance.precautions)
        render_html(
            f"""
            <div class="sw-card sw-card-blush">
                <span class="sw-badge sw-badge-blush">Safety Guidance</span>
                <h4 style="margin-top:0.3rem;">Key Precautions</h4>
                <ul style="margin-bottom:0;">{prec_li}</ul>
            </div>
            """
        )

    st.divider()
    b1, b2, b3 = st.columns([1.6, 1.4, 1.2])
    with b1:
        st.button("View Product Recommendations →", type="primary", key="report_to_recs", use_container_width=True, on_click=set_page, args=("recommendations",))
    with b2:
        st.button("View AM/PM Routine", key="report_to_routine", use_container_width=True, on_click=set_page, args=("routine",))
    with b3:
        st.button("Edit Assessment", key="report_edit_btn", use_container_width=True, on_click=set_page, args=("manual_assessment",))
