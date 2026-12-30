"""End-to-end Streamlit UI, navigation, and auth flow integration tests using AppTest."""

from __future__ import annotations

from streamlit.testing.v1 import AppTest


def test_guest_welcome_to_manual_assessment_submission() -> None:
    """Verify Welcome -> Assessment Method -> Manual Form submit -> Unified Profile & Recommendations."""
    at = AppTest.from_file("app.py", default_timeout=30).run()
    assert not at.exception
    assert at.session_state["current_page"] == "welcome"

    at.button(key="welcome_get_started_btn").click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "assessment_method"

    at.button(key="choose_manual_method_btn").click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "manual_assessment"

    at.radio(key="form_skin_type").set_value("Oily")
    at.multiselect(key="form_skin_concerns").set_value(["Acne / Pimples", "Excess Oil"])
    at.number_input(key="form_budget_pkr").set_value(3000)

    submit_btn = [b for b in at.button if "Analyze My Skin" in b.label][0]
    submit_btn.click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "skin_analysis"

    rec_res = at.session_state["recommendation_result"]
    routine = at.session_state["personalized_routine"]
    assert rec_res is not None
    assert not rec_res.recommended_products.empty
    assert rec_res.total_recommended_pkr <= 3000.0
    assert routine is not None
    assert len(routine.am_steps) >= 1
    assert len(routine.pm_steps) >= 1


def test_report_recommendations_routine_explorer_and_guest_gates() -> None:
    """Verify Skin Report -> Recommendations -> Routine -> Explorer -> Saved Products & Login."""
    from src.recommendation_engine import RecommendationEngine
    from src.routine_generator import generate_personalized_routine

    engine = RecommendationEngine()
    rec_res = engine.recommend(
        {"skin_type": "Combination", "skin_concerns": ["Dark Spots", "Acne Marks"], "budget_pkr": 4000}
    )
    routine = generate_personalized_routine(rec_res.recommended_products, rec_res.normalized_profile)

    at = AppTest.from_file("app.py", default_timeout=30).run()
    at.session_state["unified_profile"] = rec_res.normalized_profile
    at.session_state["recommendation_result"] = rec_res
    at.session_state["personalized_routine"] = routine
    at.session_state["current_page"] = "skin_analysis"
    at.run()
    assert not at.exception

    at.button(key="report_to_recs").click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "recommendations"

    at.button(key="recs_to_routine").click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "routine"

    at.button(key="routine_to_explorer").click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "product_explorer"

    at.button(key="nav_login_btn").click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "account_settings"


def test_image_assessment_and_saved_products_guest_guard() -> None:
    """Verify Image Assessment page defaults consent to False and Saved Products blocks guests."""
    at = AppTest.from_file("app.py", default_timeout=30).run()
    at.button(key="welcome_get_started_btn").click().run()
    at.button(key="choose_image_method_btn").click().run()
    assert not at.exception
    assert at.session_state["current_page"] == "image_assessment"
    assert len(at.checkbox) >= 1
    assert at.checkbox[0].value is False

    at.session_state["current_page"] = "saved_products"
    at.run()
    assert not at.exception
    assert any("Sign in" in info.value for info in at.info)


def test_product_explorer_pagination_clamp_on_narrow_filter() -> None:
    """Verify narrowing Explorer filters from page 4 to 1 page clamps cleanly without crashing."""
    at = AppTest.from_file("app.py", default_timeout=30).run()
    at.session_state["current_page"] = "product_explorer"
    at.session_state["explorer_page_num"] = 4
    at.run()
    assert not at.exception

    # Narrow filter to a brand with <= 8 products (1 page) while previously on page 4
    brand_ms = [m for m in at.multiselect if m.label == "Brand"][0]
    brand_ms.set_value(["Primary Skin"]).run()
    assert not at.exception
    assert at.session_state["explorer_page_num"] == 1


def test_no_raw_svg_or_indented_html_blocks_across_pages() -> None:
    """Ensure SVG cartoon stickers render via base64 <img> cleanly across all 10 pages."""
    from src.recommendation_engine import RecommendationEngine
    from src.routine_generator import generate_personalized_routine

    engine = RecommendationEngine()
    rec_res = engine.recommend(
        {"skin_type": "Combination", "skin_concerns": ["Dark Spots"], "budget_pkr": 4000}
    )
    routine = generate_personalized_routine(rec_res.recommended_products, rec_res.normalized_profile)

    pages_to_check = [
        "welcome",
        "assessment_method",
        "image_assessment",
        "manual_assessment",
        "skin_analysis",
        "recommendations",
        "routine",
        "product_explorer",
        "saved_products",
        "account_settings",
    ]
    for page_key in pages_to_check:
        at = AppTest.from_file("app.py", default_timeout=30)
        at.session_state["current_page"] = page_key
        at.session_state["unified_profile"] = rec_res.normalized_profile
        at.session_state["recommendation_result"] = rec_res
        at.session_state["personalized_routine"] = routine
        at.run()
        assert not at.exception, f"Exception on page {page_key}: {at.exception}"
        for md in at.markdown:
            val = md.value or ""
            assert "<svg" not in val, f"Raw <svg> tag found on {page_key}"
            assert "svg+xml" not in val, f"DOMPurify-risk svg+xml URI found on {page_key}"
            assert "xmlns=" not in val, f"Raw SVG xmlns found on {page_key}"
            assert "\n/div>" not in val and not val.startswith("/div>"), f"Broken /div> found on {page_key}"
            for line in val.splitlines():
                assert not line.startswith("    "), f"Indented HTML/CSS line on {page_key}: {line[:60]}"
