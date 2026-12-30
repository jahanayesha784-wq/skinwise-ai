"""Main Streamlit entry point for SkinWise AI."""

from __future__ import annotations

from typing import Any

import streamlit as st

from components.navigation import init_session_state, render_navigation_bar
from components.styling import load_custom_css
from config.settings import ASSETS_DIR
from database.init_db import init_and_seed_database
from pages import (
    account_settings,
    assessment_method,
    image_assessment,
    manual_assessment,
    product_explorer,
    recommendations,
    routine,
    saved_products,
    skin_analysis,
    welcome,
)
from src.authentication import AuthService
from src.product_catalogue import ProductCatalogue
from src.recommendation_engine import RecommendationEngine
from src.skin_image_analyzer import SkinImageAnalyzer
from src.user_service import UserService

LOGO_PATH = ASSETS_DIR / "logo.png"

st.set_page_config(
    page_title="SkinWise AI — Personalized Skincare Decision Support",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_services() -> dict[str, Any]:
    """Initialize database, ML/CV models, and services once per server process."""
    db_manager = init_and_seed_database()
    return {
        "db_manager": db_manager,
        "auth_service": AuthService(db_manager),
        "user_service": UserService(db_manager),
        "catalogue": ProductCatalogue(),
        "recommendation_engine": RecommendationEngine(),
        "image_analyzer": SkinImageAnalyzer(),
    }


PAGE_REGISTRY = {
    "welcome": welcome.render,
    "assessment_method": assessment_method.render,
    "image_assessment": image_assessment.render,
    "manual_assessment": manual_assessment.render,
    "skin_analysis": skin_analysis.render,
    "recommendations": recommendations.render,
    "routine": routine.render,
    "product_explorer": product_explorer.render,
    "saved_products": saved_products.render,
    "account_settings": account_settings.render,
}


def main() -> None:
    """Configure styling, initialize session state, and render the active page."""
    init_session_state()
    load_custom_css()
    render_navigation_bar()

    services = get_services()
    current_page = st.session_state.get("current_page", "welcome")
    renderer = PAGE_REGISTRY.get(current_page, welcome.render)
    renderer(services)


if __name__ == "__main__":
    main()
