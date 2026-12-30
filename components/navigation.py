"""Session-state initialization and page navigation helpers for SkinWise AI."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from components.styling import CARTOON_SVGS, render_html
from config.settings import ASSETS_DIR

PUBLIC_NAV_ITEMS: list[tuple[str, str]] = [
    ("welcome", "Welcome"),
    ("assessment_method", "Get Started"),
    ("skin_analysis", "Skin Report"),
    ("recommendations", "Recommendations"),
    ("routine", "Routine"),
    ("product_explorer", "Product Explorer"),
]


def init_session_state() -> None:
    """Initialize required Streamlit session state keys safely."""
    defaults: dict[str, Any] = {
        "current_page": "welcome",
        "assessment_method": None,
        "image_consent": False,
        "image_validation": None,
        "image_analysis_result": None,
        "confirmed_image_findings": None,
        "manual_profile": None,
        "unified_profile": None,
        "recommendation_result": None,
        "personalized_routine": None,
        "compare_ids": [],
        "auth_user": None,  # Dict with user_id, username, email, full_name when logged in
        "auth_tab": "Login",
        "last_saved_assessment_id": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def set_page(page_key: str, auth_tab: str | None = None) -> None:
    """Callback-safe page setter (runs before script rerun without calling st.rerun)."""
    st.session_state["current_page"] = page_key
    if auth_tab is not None:
        st.session_state["auth_tab"] = auth_tab


def navigate_to(page_key: str) -> None:
    """Navigate cleanly to a named page key when called mid-script (e.g. after form submit)."""
    st.session_state["current_page"] = page_key
    st.rerun()


def clear_uploaded_image_state() -> None:
    """Immediately discard any in-memory uploaded image arrays/results."""
    st.session_state["image_validation"] = None
    st.session_state["image_analysis_result"] = None


def logout_user() -> None:
    """Clear authenticated user session state safely."""
    st.session_state["auth_user"] = None
    st.session_state["last_saved_assessment_id"] = None


def render_navigation_bar() -> None:
    """Render a compact skincare-styled sidebar navigation & auth summary."""
    with st.sidebar:
        logo_path = ASSETS_DIR / "logo.png"
        c_logo, c_txt = st.columns([1, 2.3], vertical_alignment="center")
        with c_logo:
            if logo_path.exists():
                st.image(str(logo_path), width=62)
        with c_txt:
            render_html(
                f"""
                <div class="sw-sidebar-brand">
                    <div style="display:flex;align-items:center;justify-content:space-between;">
                        <div style="font-family:'Cormorant Garamond',serif;font-size:1.38rem;font-weight:700;color:#2A2438;line-height:1.1;">SkinWise AI</div>
                        {CARTOON_SVGS["pink_blossom"]}
                    </div>
                    <div style="font-size:0.75rem;color:#5F5870;margin-top:0.18rem;">✨ Pastel Skincare Companion</div>
                </div>
                """
            )
        render_html(
            f'<div class="sw-floating-corner">{CARTOON_SVGS["chibi_helper"]}{CARTOON_SVGS["lavender_daisy"]}{CARTOON_SVGS["yellow_tulip"]}</div>'
        )

        current = st.session_state.get("current_page", "welcome")
        for key, label in PUBLIC_NAV_ITEMS:
            btn_type = "primary" if current == key else "secondary"
            st.button(
                label,
                key=f"nav_{key}",
                use_container_width=True,
                type=btn_type,
                on_click=set_page,
                args=(key,),
            )

        st.divider()
        auth_user = st.session_state.get("auth_user")
        if auth_user:
            render_html(
                f"""
                <div class="sw-soft-panel sw-soft-sage" style="padding:0.7rem 0.85rem;margin-bottom:0.65rem;">
                    <span class="sw-badge sw-badge-stock">Signed In</span>
                    <div style="font-weight:600;font-size:0.92rem;">{html.escape(str(auth_user['username']))}</div>
                </div>
                """
            )
            st.button(
                "Saved Products",
                key="nav_saved_products",
                use_container_width=True,
                type="primary" if current == "saved_products" else "secondary",
                on_click=set_page,
                args=("saved_products",),
            )
            st.button(
                "My Profile & Settings",
                key="nav_account_settings",
                use_container_width=True,
                type="primary" if current == "account_settings" else "secondary",
                on_click=set_page,
                args=("account_settings",),
            )
            if st.button("Log Out", key="nav_logout_btn", use_container_width=True):
                logout_user()
                navigate_to("welcome")
        else:
            render_html(
                """
                <div class="sw-soft-panel sw-soft-lavender" style="padding:0.7rem 0.85rem;margin-bottom:0.65rem;">
                    <span class="sw-badge sw-badge-lavender">Guest Mode</span>
                    <div style="font-size:0.82rem;color:#362E45;">Assessment & recommendations require no login.</div>
                </div>
                """
            )
            c1, c2 = st.columns(2)
            with c1:
                st.button(
                    "Login",
                    key="nav_login_btn",
                    use_container_width=True,
                    on_click=set_page,
                    args=("account_settings", "Login"),
                )
            with c2:
                st.button(
                    "Sign Up",
                    key="nav_signup_btn",
                    use_container_width=True,
                    on_click=set_page,
                    args=("account_settings", "Sign Up"),
                )
