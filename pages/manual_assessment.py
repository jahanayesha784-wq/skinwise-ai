"""Page 4 & 5 Bridge: Manual Skin Assessment & Unified Skin Profile Builder."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from components.assessment_form import render_manual_assessment_form
from components.navigation import navigate_to
from components.styling import render_disclaimer_banner, render_html, render_journey_stepper, render_page_header
from src.recommendation_engine import RecommendationEngine
from src.routine_generator import generate_personalized_routine
from src.user_service import UserService


def render(services: dict[str, Any]) -> None:
    """Render manual skin assessment, resolve any image/manual disagreements, and generate results."""
    render_page_header(
        title="Skin Profile & Preferences",
        subtitle="Tell us about your skin type, concerns, PKR budget, and any sensitivities.",
        badge="Step 2 of Assessment",
        cartoon="cream_jar",
    )
    render_journey_stepper("assessment_input")
    render_disclaimer_banner()

    confirmed_img = st.session_state.get("confirmed_image_findings")
    if confirmed_img:
        obs = html.escape(str(confirmed_img.get("user_confirmed_observation", "")))
        pred_obs = html.escape(str(confirmed_img.get("predicted_observation", "")))
        conf_pct = confirmed_img.get("confidence", 0) * 100
        render_html(
            f"""
            <div class="sw-soft-panel sw-soft-lavender">
                <span class="sw-badge sw-badge-lavender">Confirmed Image Input</span>
                <p style="margin:0.35rem 0 0 0;">
                    <strong>Visual Observation:</strong> <code>{obs}</code>
                    (Model output: <code>{pred_obs}</code>, {conf_pct:.1f}% probability).
                    Complete the questions below to combine this with your skin type, budget, and allergies.
                </p>
            </div>
            """
        )

    engine: RecommendationEngine = services["recommendation_engine"]
    available_brands = sorted(engine.df_all["brand"].dropna().unique().tolist())
    available_ingredients = sorted(engine.ingredient_analyzer.ingredients_df["ingredient_name"].dropna().unique().tolist())

    initial_data = dict(st.session_state.get("manual_profile") or {})
    auth_user = st.session_state.get("auth_user")
    if not initial_data and auth_user:
        user_svc: UserService = services["user_service"]
        initial_data = user_svc.get_user_profile(auth_user["user_id"])

    if confirmed_img and confirmed_img.get("suggested_concerns"):
        existing_concerns = list(initial_data.get("skin_concerns") or [])
        for c in confirmed_img["suggested_concerns"]:
            if c not in existing_concerns:
                existing_concerns.append(c)
        initial_data["skin_concerns"] = existing_concerns

    submitted, form_profile = render_manual_assessment_form(
        available_brands=available_brands,
        available_ingredients=available_ingredients,
        initial_data=initial_data,
        submit_label="Analyze My Skin & Generate Recommendations",
    )

    if submitted and form_profile is not None:
        if (
            confirmed_img
            and confirmed_img.get("user_confirmed_observation") in {"Mild Visible Blemishes", "Moderate-to-Severe Visible Blemishes"}
            and "Acne / Pimples" not in form_profile["skin_concerns"]
            and not st.session_state.get("disagreement_resolved", False)
        ):
            st.session_state["pending_manual_profile"] = form_profile
            st.warning(
                "Your confirmed image observation noted visible blemishes, while your manual selection did not include 'Acne / Pimples'. "
                "Please confirm how you want your Unified Skin Profile to proceed:"
            )
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Keep My Manual Concerns Only", key="keep_manual_only_btn", use_container_width=True):
                    st.session_state["disagreement_resolved"] = True
                    _finalize_profile_and_run(services, form_profile, confirmed_img)
            with c2:
                if st.button("Add 'Acne / Pimples' from Image Observation", type="primary", key="merge_img_concern_btn", use_container_width=True):
                    merged = dict(form_profile)
                    merged["skin_concerns"] = list(dict.fromkeys(merged["skin_concerns"] + ["Acne / Pimples"]))
                    st.session_state["disagreement_resolved"] = True
                    _finalize_profile_and_run(services, merged, confirmed_img)
            return

        _finalize_profile_and_run(services, form_profile, confirmed_img)

    pending = st.session_state.get("pending_manual_profile")
    if pending and not submitted:
        st.warning("Pending confirmation between your image observation and manual concern selection:")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Keep Manual Concerns Only", key="pending_keep_manual"):
                st.session_state.pop("pending_manual_profile", None)
                _finalize_profile_and_run(services, pending, confirmed_img)
        with c2:
            if st.button("Include 'Acne / Pimples' & Continue", type="primary", key="pending_add_acne"):
                merged = dict(pending)
                merged["skin_concerns"] = list(dict.fromkeys(merged["skin_concerns"] + ["Acne / Pimples"]))
                st.session_state.pop("pending_manual_profile", None)
                _finalize_profile_and_run(services, merged, confirmed_img)

    st.markdown("---")
    if st.button("← Back to Assessment Method", key="manual_back_method"):
        navigate_to("assessment_method")


def _finalize_profile_and_run(
    services: dict[str, Any],
    manual_profile: dict[str, Any],
    confirmed_img: dict[str, Any] | None,
) -> None:
    """Build Unified Skin Profile, run recommendation & routine pipelines, and persist safely."""
    engine: RecommendationEngine = services["recommendation_engine"]
    user_svc: UserService = services["user_service"]

    st.session_state["manual_profile"] = manual_profile
    st.session_state["disagreement_resolved"] = False
    st.session_state.pop("pending_manual_profile", None)

    unified = dict(manual_profile)
    unified["assessment_method"] = "image_and_manual" if confirmed_img else "manual"
    unified["confirmed_image_observation"] = (
        confirmed_img.get("user_confirmed_observation") if confirmed_img else None
    )
    st.session_state["unified_profile"] = unified

    rec_res = engine.recommend(unified, max_items=4)
    routine = generate_personalized_routine(rec_res.recommended_products, rec_res.normalized_profile)

    st.session_state["recommendation_result"] = rec_res
    st.session_state["personalized_routine"] = routine

    auth_user = st.session_state.get("auth_user")
    uid = auth_user["user_id"] if auth_user else None
    assessment_id = user_svc.record_assessment(
        user_id=uid,
        assessment_method=unified["assessment_method"],
        raw_profile=unified,
        recommended_df=rec_res.recommended_products,
        image_analysis=confirmed_img,
    )
    st.session_state["last_saved_assessment_id"] = assessment_id
    navigate_to("skin_analysis")
