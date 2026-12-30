"""Page 3: AI Facial Image Upload, Quality Validation & Observation Review."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from components.image_upload import render_image_upload_widget
from components.navigation import clear_uploaded_image_state, navigate_to
from components.styling import (
    render_cartoon_asset,
    render_disclaimer_banner,
    render_html,
    render_journey_stepper,
    render_kpi_cards,
    render_page_header,
)
from src.skin_image_analyzer import SkinImageAnalyzer


def render(services: dict[str, Any]) -> None:
    """Render image upload, validation, CNN inference, and confirmation/correction UI."""
    render_page_header(
        title="AI Skin Image Assessment",
        subtitle="Upload a well-lit facial photo for non-diagnostic visible blemish observation.",
        badge="Computer Vision • ACNE04 Observation",
        cartoon="happy_drop",
    )
    render_journey_stepper("assessment_input")
    render_disclaimer_banner(
        "<strong>Important Limitations:</strong> A facial photograph cannot reliably determine your skin type (oily/dry), "
        "allergies, ingredient sensitivities, dehydration, or medical conditions. Always review and confirm observations below."
    )

    intro_l, intro_r = st.columns([2.2, 1.0], vertical_alignment="center")
    with intro_l:
        consent, validation, analyze_clicked = render_image_upload_widget()
    with intro_r:
        render_cartoon_asset(
            "skin_check_cartoon.png",
            caption="Bright lighting & front framing give clearer quality checks",
            max_width_px=250,
        )

    if analyze_clicked and validation is not None and validation.rgb_array is not None:
        with st.spinner("Analyzing facial image on CPU..."):
            analyzer: SkinImageAnalyzer = services["image_analyzer"]
            face_box = validation.face_boxes[0] if validation.face_boxes else None
            cv_res = analyzer.analyze_rgb(validation.rgb_array, face_box=face_box)
            st.session_state["image_analysis_result"] = cv_res

    cv_res = st.session_state.get("image_analysis_result")
    if cv_res is not None:
        st.divider()
        if not cv_res.success:
            st.error(cv_res.error_message)
            if st.button("Continue with Manual Assessment Instead", type="primary", key="cv_fallback_manual"):
                clear_uploaded_image_state()
                navigate_to("manual_assessment")
            return

        st.markdown("### Visual Observation Results")
        render_kpi_cards([
            {"label": "Observed Category", "value": cv_res.predicted_observation, "accent": "blush"},
            {"label": "Model Probability", "value": f"{cv_res.confidence * 100:.1f}%", "accent": "lavender"},
            {"label": "Uncertainty Note", "value": cv_res.uncertainty_level, "accent": "amber"},
        ])

        r_col1, r_col2 = st.columns([1.05, 1.35])
        with r_col1:
            render_html(
                f"""
                <div class="sw-card sw-card-lavender">
                    <span class="sw-badge sw-badge-lavender">Observation Summary</span>
                    <p style="margin-top:0.5rem;margin-bottom:0;">{cv_res.explanation}</p>
                </div>
                """
            )
            with st.expander("View Model Limitations & Scope", expanded=True):
                for lim in cv_res.limitations:
                    st.write(f"- {lim}")
                st.caption(cv_res.disclaimer)

        with r_col2:
            if cv_res.class_probabilities:
                prob_df = pd.DataFrame({
                    "Observation": list(cv_res.class_probabilities.keys()),
                    "Probability": [round(v * 100, 1) for v in cv_res.class_probabilities.values()],
                })
                color_map = {
                    "Minimal / Clear": "#6BB38E",
                    "Mild Visible Blemishes": "#F2C94C",
                    "Moderate-to-Severe Visible Blemishes": "#F07CA8",
                }
                fig = px.bar(
                    prob_df,
                    x="Probability",
                    y="Observation",
                    orientation="h",
                    range_x=[0, 100],
                    color="Observation",
                    color_discrete_map=color_map,
                    title="Model Class Probabilities (%)",
                )
                fig.update_layout(
                    height=260,
                    showlegend=False,
                    margin=dict(l=10, r=15, t=40, b=10),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(255,253,249,0.85)",
                )
                st.plotly_chart(fig, use_container_width=True)

        st.markdown("### Confirm or Correct Visual Findings")
        confirm_options = [
            f"Confirm observation: {cv_res.predicted_observation}",
            "Adjust to: Minimal / Clear",
            "Adjust to: Mild Visible Blemishes",
            "Adjust to: Moderate-to-Severe Visible Blemishes",
            "Dismiss visual observation (rely on manual answers only)",
        ]
        choice = st.radio("How would you like to confirm this observation?", options=confirm_options, key="cv_confirm_radio")

        if choice.startswith("Dismiss"):
            confirmed_label = "Dismissed by user"
            suggest_acne = False
        elif choice.startswith("Confirm"):
            confirmed_label = cv_res.predicted_observation
            suggest_acne = confirmed_label != "Minimal / Clear"
        else:
            confirmed_label = choice.replace("Adjust to: ", "").strip()
            suggest_acne = confirmed_label != "Minimal / Clear"

        include_acne_concern = st.checkbox(
            "Include 'Acne / Pimples' in my skin concerns based on this confirmed visual check",
            value=suggest_acne,
            disabled=(confirmed_label == "Dismissed by user"),
            key="cv_include_acne_chk",
        )

        nav_c1, nav_c2 = st.columns([1.4, 2])
        with nav_c1:
            if st.button("Continue to Profile & Preferences →", type="primary", key="cv_continue_btn", use_container_width=True):
                st.session_state["confirmed_image_findings"] = {
                    "success": True,
                    "predicted_observation": cv_res.predicted_observation,
                    "confidence": cv_res.confidence,
                    "uncertainty_level": cv_res.uncertainty_level,
                    "class_probabilities": cv_res.class_probabilities,
                    "user_confirmed_observation": confirmed_label,
                    "suggested_concerns": ["Acne / Pimples"] if include_acne_concern else [],
                    "consent_given": bool(consent),
                }
                st.session_state["disagreement_resolved"] = False
                st.session_state.pop("pending_manual_profile", None)
                clear_uploaded_image_state()
                navigate_to("manual_assessment")
        with nav_c2:
            if st.button("Switch to Manual Assessment Only", key="cv_switch_manual_btn"):
                clear_uploaded_image_state()
                st.session_state["confirmed_image_findings"] = None
                st.session_state["disagreement_resolved"] = False
                st.session_state.pop("pending_manual_profile", None)
                navigate_to("manual_assessment")
    else:
        st.markdown("---")
        if st.button("← Back to Assessment Method", key="img_back_method"):
            navigate_to("assessment_method")
