"""Page 7: Personalized Product Recommendations."""

from __future__ import annotations

from typing import Any

import streamlit as st

from components.comparison import render_product_comparison
from components.navigation import navigate_to, set_page
from components.product_card import render_product_card
from components.styling import (
    render_disclaimer_banner,
    render_journey_stepper,
    render_kpi_cards,
    render_moving_stickers_bar,
    render_page_header,
)
from src.product_catalogue import ProductCatalogue
from src.user_service import UserService


def _get_saved_ids(user_svc: UserService) -> set[str]:
    auth_user = st.session_state.get("auth_user")
    if not auth_user:
        return set()
    df_saved = user_svc.list_saved_products(auth_user["user_id"])
    return set(df_saved["product_id"].tolist()) if not df_saved.empty else set()


def _handle_save_toggle(user_svc: UserService, product_id: str, currently_saved: bool) -> None:
    auth_user = st.session_state.get("auth_user")
    if not auth_user:
        st.warning("Please log in or create an account to save products.")
        return
    if currently_saved:
        user_svc.remove_saved_product(auth_user["user_id"], product_id)
        st.toast("Removed from Saved Products.")
    else:
        user_svc.save_product(auth_user["user_id"], product_id)
        st.toast("Saved to your account!")
    st.rerun()


def render(services: dict[str, Any]) -> None:
    """Render ranked, budget-compliant, safety-filtered product recommendations."""
    render_page_header(
        title="Personalized Product Recommendations",
        subtitle="Verified Pakistani skincare products ranked by concern, ingredient fit, compatibility, and similarity.",
        badge="Safety-First Ranking",
        cartoon="sparkle_serum",
    )
    render_journey_stepper("recommendations")
    render_moving_stickers_bar("Curated Pastel Picks")
    render_disclaimer_banner("Recommendations support cosmetic skincare selection and never guarantee cure or medical treatment.")

    rec_res = st.session_state.get("recommendation_result")
    if rec_res is None:
        st.info("Complete a quick assessment first to receive personalized product recommendations.")
        if st.button("Go to Assessment", type="primary", key="recs_start_btn"):
            navigate_to("assessment_method")
        return

    norm = rec_res.normalized_profile
    budget_val = norm.get("budget_pkr")
    render_kpi_cards([
        {"label": "Recommended Items", "value": str(len(rec_res.recommended_products)), "sub": "Concise matched routine", "accent": "sage"},
        {"label": "Combined Total", "value": f"PKR {rec_res.total_recommended_pkr:,.0f}", "sub": norm["budget_mode"], "accent": "teal"},
        {"label": "Your Budget Cap", "value": f"PKR {budget_val:,.0f}" if budget_val else "Flexible", "sub": f"Over-budget skipped: {rec_res.excluded_budget_count}", "accent": "lavender"},
        {"label": "Safety Exclusions", "value": str(rec_res.excluded_safety_count), "sub": f"Out-of-stock skipped: {rec_res.excluded_out_of_stock_count}", "accent": "blush"},
    ])

    if budget_val and float(budget_val) > 0 and not rec_res.recommended_products.empty:
        ratio = min(1.0, float(rec_res.total_recommended_pkr) / float(budget_val))
        st.progress(ratio, text=f"Budget utilization: PKR {rec_res.total_recommended_pkr:,.0f} of PKR {float(budget_val):,.0f} ({ratio * 100:.0f}%)")

    if rec_res.recommended_products.empty:
        st.warning(rec_res.status_message)
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Adjust Budget or Allergies", type="primary", key="recs_adjust_btn"):
                navigate_to("manual_assessment")
        with c2:
            if st.button("Browse All Verified Products", key="recs_browse_btn"):
                navigate_to("product_explorer")
        return

    user_svc: UserService = services["user_service"]
    saved_ids = _get_saved_ids(user_svc)
    main_pids = set(rec_res.recommended_products["product_id"].astype(str).tolist())

    st.markdown("### Selected Core & Targeted Recommendations")
    for _, row in rec_res.recommended_products.iterrows():
        pid = str(row["product_id"])
        render_product_card(
            product=row.to_dict(),
            key_prefix="rec_main",
            is_recommendation=True,
            is_saved=(pid in saved_ids),
            on_save_toggle=lambda p, s: _handle_save_toggle(user_svc, p, s),
            show_compare=True,
        )

    alt_df = rec_res.alternative_products
    if not alt_df.empty:
        alt_df = alt_df[~alt_df["product_id"].astype(str).isin(main_pids)]
    if not alt_df.empty:
        with st.expander(f"View {len(alt_df)} Suitable Alternatives Within Budget"):
            for _, row in alt_df.iterrows():
                pid = str(row["product_id"])
                render_product_card(
                    product=row.to_dict(),
                    key_prefix="rec_alt",
                    is_recommendation=True,
                    is_saved=(pid in saved_ids),
                    on_save_toggle=lambda p, s: _handle_save_toggle(user_svc, p, s),
                    show_compare=True,
                )

    catalogue: ProductCatalogue = services["catalogue"]
    render_product_comparison(catalogue.get_all())

    st.divider()
    n1, n2, n3 = st.columns(3)
    with n1:
        st.button("View Personalized AM/PM Routine →", type="primary", key="recs_to_routine", use_container_width=True, on_click=set_page, args=("routine",))
    with n2:
        st.button("← Back to Skin Report", key="recs_to_report", use_container_width=True, on_click=set_page, args=("skin_analysis",))
    with n3:
        st.button("Explore Full Catalogue", key="recs_to_explorer", use_container_width=True, on_click=set_page, args=("product_explorer",))
