"""Unit tests for reusable preprocessing utilities in src/data_processing.py."""

from __future__ import annotations

import pandas as pd
import pytest

from config.settings import SUPPORTED_CONCERNS, SUPPORTED_PRODUCT_CATEGORIES
from src.data_processing import (
    CONCERN_ALIASES,
    INGREDIENT_ALIASES,
    SKIN_TYPE_ALIASES,
    UNKNOWN_TOKEN,
    clean_products_dataframe,
    is_non_facial_or_bundle,
    is_valid_url,
    normalize_category,
    normalize_pkr_price,
    normalize_size,
    normalize_text,
    normalize_user_profile,
    parse_multilabel,
)


def test_normalize_pkr_price_handles_strings_and_invalid_values() -> None:
    assert normalize_pkr_price("1,400") == 1400.0
    assert normalize_pkr_price("Rs. 2,199.50") == 2199.5
    assert normalize_pkr_price("0.0") is None
    assert normalize_pkr_price(-50) is None
    assert normalize_pkr_price("unknown") is None


def test_normalize_size_formats_units_and_preserves_unknown() -> None:
    assert normalize_size("30ml") == ("30 ml", 30.0, "ml")
    assert normalize_size("40gm") == ("40 g", 40.0, "g")
    assert normalize_size("unknown") == (UNKNOWN_TOKEN, None, UNKNOWN_TOKEN)


def test_parse_multilabel_preserves_unknown_as_empty_and_normalizes_aliases() -> None:
    assert parse_multilabel("unknown") == []
    assert parse_multilabel(None) == []
    assert parse_multilabel("Vitamin B3; bha; Vitamin B3", aliases=INGREDIENT_ALIASES) == [
        "Niacinamide",
        "Salicylic Acid",
    ]
    assert parse_multilabel("All skin types", aliases=SKIN_TYPE_ALIASES) == [
        "Oily",
        "Dry",
        "Combination",
        "Normal",
        "Sensitive",
    ]
    assert parse_multilabel("acne; dark spots", aliases=CONCERN_ALIASES, allowed_values=SUPPORTED_CONCERNS) == [
        "Acne / Pimples",
        "Dark Spots",
    ]


def test_normalize_text_and_category() -> None:
    assert normalize_text("Dermive Oil Free   Price In Pakistan | Jenpharm", strip_seo_brand=True) == "Dermive Oil Free"
    assert normalize_category("Other", "Dermive Moisturizing Wash", "Soap-free cleanser") == "Cleanser"
    assert normalize_category("Other", "Rose Face Gel", "Oil-free moisturizer") == "Moisturizer"
    assert normalize_category("Sunscreen", "Glow SPF 50", "Daily sunblock") in SUPPORTED_PRODUCT_CATEGORIES


def test_url_and_non_facial_filters() -> None:
    assert is_valid_url("https://jenpharm.com/products/dermive-oil-free") is True
    assert is_valid_url("unknown") is False
    assert is_valid_url("not-a-url") is False
    assert is_non_facial_or_bundle("Lip Glaze (Caramel Biscoff)", "lip treatment")[0] is True
    assert is_non_facial_or_bundle("Daily Essentials Face Wash", "gentle facial cleanser")[0] is False


def test_clean_products_dataframe_removes_duplicates_and_invalid_rows() -> None:
    raw = pd.DataFrame([
        {
            "product_id": "PRD-1",
            "product_name": "Test Serum",
            "brand": "Jenpharm",
            "category": "Serum",
            "price_pkr": "1,500",
            "product_size": "30ml",
            "ingredients": "unknown",
            "key_ingredients": "Vitamin B3",
            "skin_types": "Oily",
            "skin_concerns": "acne",
            "product_description": "Gentle niacinamide serum",
            "usage_time": "AM & PM",
            "fragrance_free": "unknown",
            "availability_status": "In Stock",
            "retailer": "Official Store (Jenpharm)",
            "product_url": "https://jenpharm.com/products/test-serum",
            "image_url": "https://jenpharm.com/img.jpg",
            "source_url": "https://jenpharm.com/products/test-serum",
            "last_verified": "2026-12-11",
        },
        {
            "product_id": "PRD-2",
            "product_name": "Free Gift Toner",
            "brand": "Test",
            "category": "Toner",
            "price_pkr": "0.0",
            "product_size": "unknown",
            "ingredients": "unknown",
            "key_ingredients": "unknown",
            "skin_types": "unknown",
            "skin_concerns": "unknown",
            "product_description": "Promo item",
            "usage_time": "unknown",
            "fragrance_free": "unknown",
            "availability_status": "unknown",
            "retailer": "Official Store (Test)",
            "product_url": "https://example.com/products/free",
            "image_url": "unknown",
            "source_url": "https://example.com/products/free",
            "last_verified": "2026-12-11",
        },
    ])
    cleaned, audit = clean_products_dataframe(raw)
    assert len(cleaned) == 1
    assert cleaned.loc[0, "price_pkr"] == pytest.approx(1500.0)
    assert cleaned.loc[0, "key_ingredients"] == "Niacinamide"
    assert cleaned.loc[0, "product_size"] == "30 ml"
    assert audit["excluded_invalid_or_non_facial_rows"] == 1


def test_normalize_user_profile_consistency() -> None:
    norm = normalize_user_profile({
        "skin_type": "combo",
        "skin_concerns": ["acne", "dark spots"],
        "budget_pkr": "3,000",
        "allergies": ["Vitamin B3"],
    })
    assert norm["skin_type"] == "Combination"
    assert norm["skin_concerns"] == ["Acne / Pimples", "Dark Spots"]
    assert norm["budget_pkr"] == 3000.0
    assert norm["allergies"] == ["Niacinamide"]
