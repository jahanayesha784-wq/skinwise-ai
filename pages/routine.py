"""Page 8: Personalized Morning (AM) and Evening (PM) Routine with Pastel Sun & Moon Mascots."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from components.navigation import navigate_to, set_page
from components.product_card import CATEGORY_BADGE_CLASS
from components.styling import (
    CARTOON_SVGS,
    render_cartoon_asset,
    render_disclaimer_banner,
    render_html,
    render_journey_stepper,
    render_moving_stickers_bar,
    render_page_header,
)
from src.data_processing import is_valid_url
from src.routine_generator import RoutineStep


def _render_step_card(step: RoutineStep, time_of_day: str) -> None:
    cat_cls = CATEGORY_BADGE_CLASS.get(step.category, "sw-badge-sage")
    step_cls = "sw-badge-amber" if time_of_day == "AM" else "sw-badge-lavender"
    with st.container(border=True):
        render_html(
            f"""
            <div>
                <span class="sw-badge {step_cls}">Step {step.step_number} • {html.escape(step.role)}</span>
                <span class="sw-badge {cat_cls}">{html.escape(step.category)}</span>
            </div>
            <h4 style="margin:0.4rem 0 0.15rem 0;">{html.escape(step.product_name)}</h4>
            <div style="color:#4E2F82;font-weight:600;font-size:0.9rem;margin-bottom:0.45rem;">
                {html.escape(step.brand)} • PKR {step.price_pkr:,.0f}
            </div>
            """
        )
        st.write(f"**How to use:** {step.usage_instructions}")
        st.write(f"**Relevant Ingredients:** {step.relevant_ingredients}")
        st.caption(f"Precautions: {step.precautions}")
        if is_valid_url(step.product_url):
            st.link_button("View Product", step.product_url)


def render(services: dict[str, Any]) -> None:
    """Render Morning (AM) and Evening (PM) personalized skincare routines."""
    render_page_header(
        title="Your Personalized AM & PM Routine",
        subtitle="Concise, step-ordered routines built strictly from your recommended verified products.",
        badge="Daily Regimen",
        cartoon="sun_glow",
    )
    render_journey_stepper("routine")
    render_moving_stickers_bar("Morning & Evening Floral Routine")
    render_disclaimer_banner()

    routine = st.session_state.get("personalized_routine")
    if routine is None:
        ban_l, ban_r = st.columns([2, 1], vertical_alignment="center")
        with ban_l:
            st.info("Complete a skin assessment first to generate your AM and PM routines.")
            if st.button("Start Assessment", type="primary", key="routine_start_btn"):
                navigate_to("assessment_method")
        with ban_r:
            render_cartoon_asset("routine_sun_moon_cartoon.png", caption="Sunlit AM & Lavender PM guidance", max_width_px=240)
        return

    r_intro_l, r_intro_r = st.columns([2.2, 0.95], vertical_alignment="center")
    with r_intro_l:
        for note in routine.safety_notes:
            st.warning(note)
        for note in routine.missing_essentials_notes:
            st.info(note)
        if not routine.safety_notes and not routine.missing_essentials_notes:
            render_html(
                """
                <div class="sw-soft-panel sw-soft-yellow">
                    <span class="sw-badge sw-badge-amber">Balanced Routine</span>
                    <div style="margin-top:0.25rem;">Your recommended steps are separated safely between Morning (protection) and Evening (targeted renewal & hydration).</div>
                </div>
                """
            )
    with r_intro_r:
        render_cartoon_asset("routine_sun_moon_cartoon.png", caption="Morning Sun & Evening Moon Care", max_width_px=220)

    am_col, pm_col = st.columns(2, gap="large")
    with am_col:
        render_html(
            f"""
            <div class="sw-routine-am">
                <div style="display:flex;align-items:center;justify-content:space-between;">
                    <span class="sw-badge sw-badge-amber">Daytime Protection</span>
                    {CARTOON_SVGS["sun_glow"]}
                </div>
                <h3 style="margin:0.15rem 0 0.15rem 0;">Morning Routine (AM)</h3>
                <p style="margin:0;font-size:0.88rem;color:#6E4B0A;">Gentle cleansing, hydration/treatment, and UV defense.</p>
            </div>
            """
        )
        if routine.am_steps:
            for s in routine.am_steps:
                _render_step_card(s, "AM")
        else:
            st.info("No morning steps assigned for the current selection.")

    with pm_col:
        render_html(
            f"""
            <div class="sw-routine-pm">
                <div style="display:flex;align-items:center;justify-content:space-between;">
                    <span class="sw-badge sw-badge-lavender">Overnight Repair</span>
                    {CARTOON_SVGS["cream_jar"]}
                </div>
                <h3 style="margin:0.15rem 0 0.15rem 0;">Evening Routine (PM)</h3>
                <p style="margin:0;font-size:0.88rem;color:#472F75;">Removal of daily buildup, targeted actives, and barrier moisture.</p>
            </div>
            """
        )
        if routine.pm_steps:
            for s in routine.pm_steps:
                _render_step_card(s, "PM")
        else:
            st.info("No evening steps assigned for the current selection.")

    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        st.button("← Back to Recommendations", key="routine_back_recs", use_container_width=True, on_click=set_page, args=("recommendations",))
    with c2:
        st.button("Open Product Explorer →", type="primary", key="routine_to_explorer", use_container_width=True, on_click=set_page, args=("product_explorer",))
