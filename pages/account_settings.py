"""Page 11: My Profile, Account Settings, and Guest Login/Sign Up."""

from __future__ import annotations

from typing import Any

import streamlit as st

from components.assessment_form import render_manual_assessment_form
from components.navigation import logout_user, navigate_to
from components.styling import render_kpi_cards, render_page_header
from src.authentication import AuthService
from src.recommendation_engine import RecommendationEngine
from src.user_service import UserService


def _render_guest_auth(auth_svc: AuthService) -> None:
    default_tab = 0 if st.session_state.get("auth_tab", "Login") == "Login" else 1
    tab_names = ["Login", "Create Account"]
    selected = st.radio("Account Action", options=tab_names, index=default_tab, horizontal=True, label_visibility="collapsed")

    if selected == "Login":
        with st.form("login_form"):
            identifier = st.text_input("Username or Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", type="primary", use_container_width=True)
        if submitted:
            res = auth_svc.authenticate_user(identifier, password)
            if res.success:
                st.session_state["auth_user"] = {
                    "user_id": res.user_id,
                    "username": res.username,
                    "email": res.email,
                    "full_name": res.full_name,
                }
                st.success(res.message)
                navigate_to("account_settings")
            else:
                st.error(res.message)
    else:
        with st.form("signup_form"):
            full_name = st.text_input("Full Name (optional)")
            username = st.text_input("Username (3–30 letters, numbers, or _)")
            email = st.text_input("Email Address")
            password = st.text_input("Password (8+ chars, including a letter & number)", type="password")
            confirm_pw = st.text_input("Confirm Password", type="password")
            submitted = st.form_submit_button("Create Account", type="primary", use_container_width=True)
        if submitted:
            if password != confirm_pw:
                st.error("Passwords do not match.")
            else:
                res = auth_svc.register_user(username=username, email=email, password=password, full_name=full_name)
                if res.success:
                    st.session_state["auth_user"] = {
                        "user_id": res.user_id,
                        "username": res.username,
                        "email": res.email,
                        "full_name": res.full_name,
                    }
                    st.success(res.message)
                    navigate_to("account_settings")
                else:
                    st.error(res.message)

    st.markdown("---")
    if st.button("Continue Assessment as Guest →", key="guest_continue_assess"):
        navigate_to("assessment_method")


def render(services: dict[str, Any]) -> None:
    """Render Login/Sign Up for guests or Profile & Account Settings for signed-in users."""
    auth_svc: AuthService = services["auth_service"]
    user_svc: UserService = services["user_service"]
    engine: RecommendationEngine = services["recommendation_engine"]

    auth_user = st.session_state.get("auth_user")
    if not auth_user:
        render_page_header(
            title="Account Login & Registration",
            subtitle="Sign in to save products, store your skin preferences, and review assessment history.",
            badge="Optional Account",
            cartoon="sparkle_serum",
        )
        _render_guest_auth(auth_svc)
        return

    uid = auth_user["user_id"]
    render_page_header(
        title="My Profile & Account Settings",
        subtitle=f"Signed in as {auth_user['username']} ({auth_user['email']})",
        badge="Account Settings",
        cartoon="sun_glow",
    )

    acct = user_svc.get_account_summary(uid)
    saved_df = user_svc.list_saved_products(uid)
    assessments = user_svc.list_user_assessments(uid)

    render_kpi_cards([
        {"label": "Saved Products", "value": str(len(saved_df)), "accent": "sage"},
        {"label": "Recorded Assessments", "value": str(len(assessments)), "accent": "lavender"},
        {"label": "Member Since", "value": acct["created_at"][:10] if acct else "Active", "accent": "blush"},
    ])

    tab_prof, tab_hist, tab_sec = st.tabs(["Skin Profile & Preferences", "Saved & History", "Password & Data Controls"])

    with tab_prof:
        st.markdown("#### Update Saved Skin Profile")
        current_prof = user_svc.get_user_profile(uid)
        brands = sorted(engine.df_all["brand"].dropna().unique().tolist())
        ings = sorted(engine.ingredient_analyzer.ingredients_df["ingredient_name"].dropna().unique().tolist())
        ok_save, updated_prof = render_manual_assessment_form(
            available_brands=brands,
            available_ingredients=ings,
            initial_data=current_prof,
            submit_label="Save Profile Preferences",
        )
        if ok_save and updated_prof is not None:
            saved_norm = user_svc.update_user_profile(uid, updated_prof)
            st.session_state["manual_profile"] = saved_norm
            st.success("Your saved skin profile and preferences have been updated.")

    with tab_hist:
        if st.button("Open Saved Products Page", type="primary", key="acct_open_saved"):
            navigate_to("saved_products")
        st.write(f"You currently have **{len(saved_df)}** saved products and **{len(assessments)}** saved assessments.")

    with tab_sec:
        st.markdown("#### Change Password")
        with st.form("change_password_form"):
            curr_pw = st.text_input("Current Password", type="password")
            new_pw = st.text_input("New Password (8+ chars, letter & number)", type="password")
            conf_pw = st.text_input("Confirm New Password", type="password")
            pw_btn = st.form_submit_button("Update Password", type="primary")
        if pw_btn:
            if new_pw != conf_pw:
                st.error("New passwords do not match.")
            else:
                res = auth_svc.update_password(uid, curr_pw, new_pw)
                if res.success:
                    st.success(res.message)
                else:
                    st.error(res.message)

        st.divider()
        c_out, c_del = st.columns(2)
        with c_out:
            if st.button("Log Out", key="acct_logout_btn", use_container_width=True):
                logout_user()
                navigate_to("welcome")
        with c_del:
            with st.expander("Delete My Account & Private Data"):
                st.warning("This permanently deletes your account, saved skin profile, assessment history, and saved products.")
                confirm_del = st.checkbox("I confirm I want to permanently delete my account.", key="confirm_delete_chk")
                if st.button("Delete Account Permanently", key="confirm_delete_btn", disabled=not confirm_del):
                    user_svc.delete_user_account(uid)
                    logout_user()
                    st.success("Your account and personal records have been deleted.")
                    navigate_to("welcome")
