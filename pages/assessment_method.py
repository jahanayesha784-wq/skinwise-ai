"""Page 2: Get Started — Assessment Method Selection."""

from __future__ import annotations

from typing import Any

import streamlit as st

from components.navigation import clear_uploaded_image_state, navigate_to
from components.styling import (
    CARTOON_SVGS,
    render_cartoon_asset,
    render_disclaimer_banner,
    render_html,
    render_journey_stepper,
    render_page_header,
)


def render(services: dict[str, Any]) -> None:
    """Render assessment method selection without forcing login or image upload."""
    render_page_header(
        title="Choose Your Assessment Method",
        subtitle="Select how you would like to begin. No account registration is required.",
        badge="Step 1 of Assessment",
        cartoon="sparkle_serum",
    )
    render_journey_stepper("assessment_method")
    render_disclaimer_banner()

    col_a, col_b = st.columns(2, gap="large")
    with col_a:
        render_html(
            f"""
            <div class="sw-card sw-card-lavender">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.25rem;">
                    <span class="sw-badge sw-badge-lavender">Method A • Computer Vision</span>
                    {CARTOON_SVGS["happy_drop"]}
                </div>
                <h2>AI Skin Image Assessment</h2>
                <p>Upload a clear facial photo for automated quality validation and non-diagnostic visible blemish observation, then confirm findings and add your budget & preferences.</p>
                <ul>
                    <li>In-memory processing only (not saved on disk)</li>
                    <li>Checks lighting, resolution, blur, and framing</li>
                    <li>You always confirm or correct observations</li>
                </ul>
            </div>
            """
        )
        render_cartoon_asset("skin_check_cartoon.png", caption="Friendly mirror check (in-memory only)", max_width_px=210)
        if st.button("Start AI Image Assessment", type="primary", key="choose_image_method_btn", use_container_width=True):
            st.session_state["assessment_method"] = "image"
            st.session_state["disagreement_resolved"] = False
            st.session_state.pop("pending_manual_profile", None)
            navigate_to("image_assessment")

    with col_b:
        render_html(
            f"""
            <div class="sw-card sw-card-blush">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.25rem;">
                    <span class="sw-badge sw-badge-blush">Method B • Questionnaire</span>
                    {CARTOON_SVGS["cream_jar"]}
                </div>
                <h2>Manual Skin Assessment</h2>
                <p>Enter your skin type, multiple skin concerns, PKR budget, brand/fragrance preferences, and known ingredient allergies directly without uploading any photo.</p>
                <ul>
                    <li>Full recommendation & routine experience</li>
                    <li>Supports Routine Budget or Purchase Budget modes</li>
                    <li>Strictly excludes known ingredient sensitivities</li>
                </ul>
            </div>
            """
        )
        render_cartoon_asset("routine_sun_moon_cartoon.png", caption="Custom AM/PM plan in your PKR budget", max_width_px=210)
        if st.button("Start Manual Assessment", type="primary", key="choose_manual_method_btn", use_container_width=True):
            clear_uploaded_image_state()
            st.session_state["assessment_method"] = "manual"
            st.session_state["confirmed_image_findings"] = None
            st.session_state["disagreement_resolved"] = False
            st.session_state.pop("pending_manual_profile", None)
            navigate_to("manual_assessment")

    st.markdown("---")
    if st.button("← Back to Welcome", key="method_back_welcome"):
        navigate_to("welcome")
