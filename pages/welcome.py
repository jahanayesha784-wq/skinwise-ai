"""Page 1: Public Welcome Page (Landing Page) with Pastel Skincare Palette & Cartoons."""

from __future__ import annotations

from typing import Any

import streamlit as st

from components.navigation import navigate_to
from components.styling import (
    CARTOON_SVGS,
    render_disclaimer_banner,
    render_hero_cartoon_stack,
    render_html,
    render_kpi_cards,
    render_moving_stickers_bar,
)
from config.settings import ASSETS_DIR


def render(services: dict[str, Any]) -> None:
    """Render the public SkinWise AI landing page."""
    logo_path = ASSETS_DIR / "logo.png"
    df_all = services["catalogue"].get_all()
    n_products = len(df_all)
    n_brands = int(df_all["brand"].nunique()) if not df_all.empty else 9
    n_ingredients = len(services["recommendation_engine"].ingredient_analyzer.ingredients_df)

    # Top brand & auth bar
    top_l, top_r1, top_r2 = st.columns([5, 1.1, 1.1], vertical_alignment="center")
    with top_l:
        c_logo, c_title = st.columns([0.55, 6], vertical_alignment="center")
        with c_logo:
            if logo_path.exists():
                st.image(str(logo_path), width=52)
        with c_title:
            render_html("<h2 style='margin:0;'>SkinWise AI</h2>")
    with top_r1:
        if not st.session_state.get("auth_user"):
            if st.button("Login", key="welcome_login_btn", use_container_width=True):
                st.session_state["auth_tab"] = "Login"
                navigate_to("account_settings")
        else:
            if st.button("Saved", key="welcome_saved_btn", use_container_width=True):
                navigate_to("saved_products")
    with top_r2:
        if not st.session_state.get("auth_user"):
            if st.button("Sign Up", key="welcome_signup_btn", use_container_width=True):
                st.session_state["auth_tab"] = "Sign Up"
                navigate_to("account_settings")
        else:
            if st.button("Profile", key="welcome_profile_btn", use_container_width=True):
                navigate_to("account_settings")

    # Hero Section: Wide Heading Box (Left) + Stacked Chibi Above & SPF Below (Right)
    hero_l, hero_r = st.columns([1.62, 1.0], vertical_alignment="top", gap="medium")
    with hero_l:
        render_html(
            f"""
            <div class="sw-hero" style="min-height:472px;padding:2.0rem 2.15rem;margin-bottom:0.5rem;display:flex;flex-direction:column;justify-content:space-between;">
                <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:0.5rem;">
                    <div class="sw-pill" style="margin-bottom:0;">✨ Evidence-Informed Skincare • Pastel Edition</div>
                    <div style="display:flex;align-items:center;gap:0.35rem;">
                        {CARTOON_SVGS["pink_blossom"]}{CARTOON_SVGS["lavender_daisy"]}{CARTOON_SVGS["yellow_tulip"]}
                    </div>
                </div>
                <div>
                    <h1 style="font-size: 3.1rem; margin-top: 0.55rem; margin-bottom: 0.75rem; line-height: 1.1;">
                        Thoughtful Skin Analysis & Personalized Pakistani Skincare Recommendations
                    </h1>
                    <p style="font-size: 1.08rem; color: #403652; line-height: 1.65; margin-bottom: 0;">
                        SkinWise AI combines computer vision visual observation, dermatology-referenced ingredient science,
                        content-based machine learning, and verified Pakistani skincare product data (in PKR) to help you
                        build a gentle, safe routine—without guesswork or hype.
                    </p>
                </div>
                <div class="sw-hero-tags">
                    <span class="sw-badge sw-badge-blush">🌸 Allergy-Safe Rules</span>
                    <span class="sw-badge sw-badge-lavender">💜 AI Visual Check</span>
                    <span class="sw-badge sw-badge-amber">🌼 PKR Budget Fit</span>
                    <span class="sw-badge sw-badge-sage">🌿 AM & PM Steps</span>
                </div>
            </div>
            """
        )
    with hero_r:
        render_hero_cartoon_stack(
            top_file="pastel_chibi_skincare_garden.png",
            top_caption="Cute chibi skincare buddy",
            top_bg="#FBF2E1",
            bottom_file="skincare_hero_cartoon.png",
            bottom_caption="Serum, cream & SPF friends",
            bottom_bg="#FCF4E9",
            top_height_px=205,
            bottom_height_px=195,
        )

    render_moving_stickers_bar("Happy Skincare Buddy")

    cta_col1, cta_col2, _ = st.columns([1.45, 1.45, 2.8])
    with cta_col1:
        if st.button("Get Started — Free Assessment", type="primary", key="welcome_get_started_btn", use_container_width=True):
            navigate_to("assessment_method")
    with cta_col2:
        if st.button("Explore Verified Products", key="welcome_explore_btn", use_container_width=True):
            navigate_to("product_explorer")

    render_kpi_cards([
        {"label": "Verified Products", "value": f"{n_products}", "sub": f"Across {n_brands} Pakistani brands", "accent": "blush"},
        {"label": "Ingredient Knowledge Base", "value": f"{n_ingredients}", "sub": "AAD / DermNet NZ / NCBI", "accent": "lavender"},
        {"label": "Hard Safety Filter", "value": "100%", "sub": "Allergy & PKR cap enforced", "accent": "amber"},
        {"label": "Privacy Standard", "value": "In-Memory", "sub": "Photos never stored on disk", "accent": "sage"},
    ])

    render_disclaimer_banner()

    # Main Features with Inline Pastel Cartoon Stickers
    st.markdown("## Key Features")
    f1, f2, f3 = st.columns(3)
    with f1:
        render_html(
            f"""
            <div class="sw-card sw-card-blush">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.3rem;">
                    <span class="sw-badge sw-badge-blush">Computer Vision</span>
                    {CARTOON_SVGS["happy_drop"]}
                </div>
                <h3>AI Skin Image Observation</h3>
                <p>Upload a facial photo with full privacy consent. Quality checks verify lighting, sharpness, and framing before running our evaluated CNN for visible blemish observation.</p>
            </div>
            """
        )
    with f2:
        render_html(
            f"""
            <div class="sw-card sw-card-lavender">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.3rem;">
                    <span class="sw-badge sw-badge-lavender">Safety-First Engine</span>
                    {CARTOON_SVGS["cream_jar"]}
                </div>
                <h3>Allergy & Budget Protection</h3>
                <p>Confirmed ingredient sensitivities and PKR budget limits strictly override similarity scores so unsafe or over-budget items are never recommended.</p>
            </div>
            """
        )
    with f3:
        render_html(
            f"""
            <div class="sw-card sw-card-amber">
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.3rem;">
                    <span class="sw-badge sw-badge-amber">Verified Catalogue</span>
                    {CARTOON_SVGS["sun_glow"]}
                </div>
                <h3>Pakistani Skincare & Routines</h3>
                <p>Discover {n_products} verified facial products from {n_brands} official Pakistani brands organized into joyful, conflict-aware Morning & Evening steps.</p>
            </div>
            """
        )

    # How It Works & Benefits
    hw_col, ben_col = st.columns(2)
    with hw_col:
        st.markdown("### How It Works")
        render_html(
            """
            <div class="sw-soft-panel sw-soft-lavender">
                <p><strong>1. Choose Your Assessment:</strong> Start with an AI facial image observation or complete the manual skin questionnaire—no account required.</p>
                <p><strong>2. Review Your Unified Profile:</strong> Confirm or adjust any visual observations alongside your skin type, concerns, PKR budget, and sensitivities.</p>
                <p style="margin-bottom:0;"><strong>3. Get Transparent Recommendations & Routines:</strong> Explore matched ingredients, ranked products with reasons, and safe Morning & Evening routines.</p>
            </div>
            """
        )
    with ben_col:
        st.markdown("### Why SkinWise AI")
        render_html(
            """
            <div class="sw-soft-panel sw-soft-yellow">
                <p>• <strong>Genuine Verified Data:</strong> Real PKR prices, stock status, verification dates, and direct official retailer links.</p>
                <p>• <strong>Clear Explanations:</strong> Every recommendation explains why it fits your concerns and which active ingredients it contains.</p>
                <p style="margin-bottom:0;">• <strong>Privacy Respected:</strong> Facial photos are processed strictly in memory and never saved to disk or exposed publicly.</p>
            </div>
            """
        )
