"""Page 10: Authenticated Saved Products & Assessment History."""

from __future__ import annotations

from typing import Any

import streamlit as st

from components.navigation import navigate_to
from components.product_card import render_product_card
from components.styling import render_kpi_cards, render_page_header
from src.user_service import UserService


def render(services: dict[str, Any]) -> None:
    """Render user-isolated saved products and past assessments."""
    render_page_header(
        title="Saved Products & Assessment History",
        subtitle="Review your bookmarked skincare products and past personalized evaluations.",
        badge="Private Account Space",
        cartoon="cream_jar",
    )

    auth_user = st.session_state.get("auth_user")
    if not auth_user:
        st.info("Sign in or create a free account to save products and review past assessments.")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Login", type="primary", key="saved_goto_login", use_container_width=True):
                st.session_state["auth_tab"] = "Login"
                navigate_to("account_settings")
        with c2:
            if st.button("Sign Up", key="saved_goto_signup", use_container_width=True):
                st.session_state["auth_tab"] = "Sign Up"
                navigate_to("account_settings")
        return

    user_svc: UserService = services["user_service"]
    uid = auth_user["user_id"]
    df_saved = user_svc.list_saved_products(uid)
    assessments = user_svc.list_user_assessments(uid)

    render_kpi_cards([
        {"label": "Saved Products", "value": str(len(df_saved)), "accent": "sage"},
        {"label": "Saved Assessments", "value": str(len(assessments)), "accent": "lavender"},
    ])

    st.markdown("### Saved Products")
    if df_saved.empty:
        st.info("You haven't saved any products yet. Browse Product Explorer or Recommendations to bookmark items.")
        if st.button("Explore Products", type="primary", key="saved_explore_btn"):
            navigate_to("product_explorer")
    else:
        def _remove(pid: str, _is_saved: bool) -> None:
            user_svc.remove_saved_product(uid, pid)
            st.toast("Product removed.")
            st.rerun()

        for _, row in df_saved.iterrows():
            render_product_card(
                product=row.to_dict(),
                key_prefix="saved_list",
                is_recommendation=False,
                is_saved=True,
                on_save_toggle=_remove,
                show_compare=False,
            )

    st.divider()
    st.markdown("### Previous Skin Assessments")
    if not assessments:
        st.info("No saved assessments recorded under your account yet.")
    else:
        for item in assessments:
            title = (
                f"Assessment #{item['assessment_id']} • {item['skin_type']} • "
                f"{', '.join(item['concerns'])} • PKR {item['budget_pkr'] or 0:,.0f} ({item['created_at'][:10]})"
            )
            with st.expander(title):
                st.write(f"**Method:** {item['assessment_method']} | **Budget Mode:** {item['budget_mode']}")
                recs_df = user_svc.get_user_assessment_recommendations(uid, item["assessment_id"])
                if not recs_df.empty:
                    st.dataframe(
                        recs_df[["rank_position", "product_name", "brand", "category", "price_pkr", "priority", "recommendation_reason"]],
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.caption("No products were matched under that assessment's constraints.")
