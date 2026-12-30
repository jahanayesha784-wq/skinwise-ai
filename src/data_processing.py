"""Reusable data preprocessing and normalization utilities for SkinWise AI.

Used identically during dataset cleaning (`notebooks/03_data_preprocessing.ipynb`),
feature extraction, ML training, and runtime application inference so there is
no train/serving preprocessing skew.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

import numpy as np
import pandas as pd

from config.settings import (
    SUPPORTED_CONCERNS,
    SUPPORTED_PRODUCT_CATEGORIES,
    SUPPORTED_SKIN_TYPES,
)

UNKNOWN_TOKEN = "unknown"

SKIN_TYPE_ALIASES: dict[str, str] = {
    "oily": "Oily",
    "oily skin": "Oily",
    "dry": "Dry",
    "dry skin": "Dry",
    "combination": "Combination",
    "combo": "Combination",
    "normal": "Normal",
    "sensitive": "Sensitive",
    "sensitised": "Sensitive",
    "sensitized": "Sensitive",
    "not sure": "Not sure",
    "all skin types": "Oily; Dry; Combination; Normal; Sensitive",
}

CONCERN_ALIASES: dict[str, str] = {c.lower(): c for c in SUPPORTED_CONCERNS}
CONCERN_ALIASES.update({
    "acne": "Acne / Pimples",
    "pimples": "Acne / Pimples",
    "breakouts": "Acne / Pimples",
    "blemishes": "Acne / Pimples",
    "oil control": "Excess Oil",
    "oilyness": "Excess Oil",
    "sebum": "Excess Oil",
    "pigmentation": "Hyperpigmentation",
    "melasma": "Hyperpigmentation",
    "dark spots": "Dark Spots",
    "uneven tone": "Uneven Skin Tone",
    "dullness": "Uneven Skin Tone",
    "post-acne marks": "Acne Marks",
    "pih": "Acne Marks",
    "dehydration": "Dehydrated Appearance",
    "dehydrated": "Dehydrated Appearance",
    "erythema": "Redness",
    "barrier repair": "Irritation",
} )

INGREDIENT_ALIASES: dict[str, str] = {
    "vitamin b3": "Niacinamide",
    "nicotinamide": "Niacinamide",
    "bha": "Salicylic Acid",
    "ascorbic acid": "Vitamin C",
    "l-ascorbic acid": "Vitamin C",
    "sodium ascorbyl phosphate": "Vitamin C",
    "sodium hyaluronate": "Hyaluronic Acid",
    "glycerine": "Glycerin",
    "ceramide": "Ceramides",
    "retinol": "Retinoids",
    "retinaldehyde": "Retinoids",
    "adapalene": "Retinoids",
    "vitamin b5": "Panthenol",
    "pro-vitamin b5": "Panthenol",
    "txa": "Tranexamic Acid",
    "cica": "Centella Asiatica",
    "madecassoside": "Centella Asiatica",
    "arbutin": "Alpha Arbutin",
    "zinc oxide": "Broad-Spectrum UV Filters",
    "titanium dioxide": "Broad-Spectrum UV Filters",
}

NON_FACIAL_TITLE_PATTERN = re.compile(
    r"\b(?:lips?|pillow\s*mist|hands?\s*(?:&|and)\s*feet|body\s*(?:lotion|wash|butter|oil)|essentials\s*$)\b",
    re.I,
)
NON_FACIAL_DESC_PATTERN = re.compile(
    r"\b(?:intensive\s+body\s+moisturizer|for\s+smooth,?\s*radiant\s+lips|nourishing\s+lip\s+treatment)\b",
    re.I,
)


def is_unknown(value: Any) -> bool:
    """Return True if value is None, NaN, empty, or an 'unknown'/'unavailable' marker."""
    if value is None:
        return True
    if isinstance(value, float) and np.isnan(value):
        return True
    text = str(value).strip().lower()
    return text in {"", "nan", "none", "null", "unknown", "unavailable", "n/a"}


def normalize_text(value: Any, strip_seo_brand: bool = False) -> str:
    """Clean whitespace and optional store SEO suffixes; preserve unknown token."""
    if is_unknown(value):
        return UNKNOWN_TOKEN
    text = re.sub(r"\s+", " ", str(value)).strip()
    if strip_seo_brand:
        text = re.sub(r"\s+Price\s+In\s+Pakistan\s*\|\s*.*$", "", text, flags=re.I).strip()
    return text if text else UNKNOWN_TOKEN


def normalize_pkr_price(value: Any) -> float | None:
    """Parse a PKR price string or number into a strictly positive float, else None."""
    if is_unknown(value):
        return None
    cleaned = re.sub(r"(?:pkr|rs\.?|,|\s)", "", str(value), flags=re.I)
    try:
        price = float(cleaned)
    except ValueError:
        return None
    if not np.isfinite(price) or price <= 0.0:
        return None
    return round(price, 2)


def normalize_size(value: Any) -> tuple[str, float | None, str]:
    """Normalize product size string into (canonical_size, numeric_value, unit)."""
    if is_unknown(value):
        return UNKNOWN_TOKEN, None, UNKNOWN_TOKEN
    text = str(value).strip().lower()
    match = re.match(r"^(\d+(?:\.\d+)?)\s*(ml|gm|g|oz)$", text)
    if not match:
        return UNKNOWN_TOKEN, None, UNKNOWN_TOKEN
    num = float(match.group(1))
    unit = "g" if match.group(2) == "gm" else match.group(2)
    num_str = f"{int(num)}" if num.is_integer() else f"{num:g}"
    return f"{num_str} {unit}", num, unit


def parse_multilabel(
    value: Any,
    aliases: dict[str, str] | None = None,
    allowed_values: tuple[str, ...] | None = None,
    sep: str = ";",
) -> list[str]:
    """Split a delimited multi-label field into a deduplicated, normalized list.

    Returns an empty list when the value is missing or `unknown`, ensuring
    missing metadata is never misread as a negative feature.
    """
    if is_unknown(value):
        return []
    raw_items = value if isinstance(value, (list, tuple, set)) else re.split(r"[;|]", str(value))
    normalized: list[str] = []
    seen: set[str] = set()
    allowed_lookup = {v.lower(): v for v in allowed_values} if allowed_values else None

    for item in raw_items:
        token = re.sub(r"\s+", " ", str(item)).strip()
        if not token or token.lower() in {"unknown", "unavailable", "none", "nan"}:
            continue
        low = token.lower()
        if aliases and low in aliases:
            mapped = aliases[low]
            # Handle aliases that expand into multiple canonical labels (e.g. 'all skin types')
            sub_tokens = [s.strip() for s in mapped.split(sep) if s.strip()]
        else:
            sub_tokens = [token]

        for sub in sub_tokens:
            canonical = allowed_lookup[sub.lower()] if allowed_lookup and sub.lower() in allowed_lookup else sub
            if allowed_lookup and canonical.lower() not in allowed_lookup:
                continue
            key = canonical.lower()
            if key not in seen:
                seen.add(key)
                normalized.append(canonical)
    return normalized


def format_multilabel(items: list[str]) -> str:
    """Serialize normalized multi-label list back to canonical semicolon string or 'unknown'."""
    return "; ".join(items) if items else UNKNOWN_TOKEN


def normalize_category(category: Any, product_name: str, description: str) -> str:
    """Map raw category and copy cues into SUPPORTED_PRODUCT_CATEGORIES."""
    raw_cat = normalize_text(category)
    title_low = product_name.lower()
    desc_low = description.lower()

    if any(k in title_low for k in ("sunscreen", "sunblock", "spf", "sun milk")):
        return "Sunscreen"
    if any(k in title_low for k in ("toner", "mist", "essence")) and "cleanser" not in title_low:
        return "Toner"
    if any(k in title_low for k in ("face wash", "facewash", "cleanser", "moisturizing wash", "cleansing balm", "cleansing oil")) or "soap-free cleanser" in desc_low:
        return "Cleanser"
    if any(k in title_low for k in ("moisturizer", "moisturiser", "face gel", "aloe vera gel", "lotion")) or "oil-free moisturizer" in desc_low:
        return "Moisturizer"
    if "serum" in title_low:
        return "Serum"
    if any(k in title_low for k in ("scrub", "peel", "exfoliat")):
        return "Exfoliant"
    if any(k in title_low for k in ("acne", "spot", "reedle", "cure", "treatment", "retinol")) or "acne patch" in desc_low:
        return "Treatment"
    if raw_cat in SUPPORTED_PRODUCT_CATEGORIES:
        return raw_cat
    return "Other"


def is_valid_url(url: Any) -> bool:
    """Validate that a URL has http/https scheme and a valid network host."""
    if is_unknown(url):
        return False
    parsed = urlparse(str(url).strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def is_non_facial_or_bundle(product_name: str, description: str) -> tuple[bool, str]:
    """Identify lip-only, body/hand/foot-only, or generic multi-product bundle rows."""
    if NON_FACIAL_TITLE_PATTERN.search(product_name):
        return True, "non_facial_or_bundle_title"
    if NON_FACIAL_DESC_PATTERN.search(description):
        return True, "non_facial_description"
    return False, ""


def clean_products_dataframe(df_raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean and validate Dataset A (products_raw -> products_cleaned).

    Returns:
        Tuple of (cleaned DataFrame, structured preprocessing audit dictionary).
    """
    df = df_raw.copy()
    initial_rows = len(df)
    excluded_records: list[dict[str, str]] = []

    # 1. Deduplicate by canonical URL and (brand, normalized_name)
    df["product_url"] = df["product_url"].apply(lambda u: normalize_text(u))
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["product_url"], keep="first")

    # 2. Text normalization
    df["product_name"] = df["product_name"].apply(lambda x: normalize_text(x, strip_seo_brand=True))
    df["brand"] = df["brand"].apply(normalize_text)
    df["product_description"] = df["product_description"].apply(normalize_text)
    df["ingredients"] = df["ingredients"].apply(normalize_text)
    df["retailer"] = df["retailer"].apply(normalize_text)
    df["last_verified"] = df["last_verified"].apply(normalize_text)

    before_name_dedup = len(df)
    df = df.drop_duplicates(subset=["brand", "product_name"], keep="first")
    duplicates_removed = (before_dedup - len(df)) + (initial_rows - before_dedup)

    # 3. PKR price normalization & invalid-price removal
    df["price_pkr"] = df["price_pkr"].apply(normalize_pkr_price)

    # 4. Size normalization
    size_parsed = df["product_size"].apply(normalize_size)
    df["product_size"] = [s[0] for s in size_parsed]
    df["size_value"] = [s[1] for s in size_parsed]
    df["size_unit"] = [s[2] for s in size_parsed]

    # 5. Category normalization
    df["category"] = df.apply(
        lambda r: normalize_category(r["category"], r["product_name"], r["product_description"]),
        axis=1,
    )

    # 6. Multi-label canonicalization (preserving 'unknown')
    df["key_ingredients"] = df["key_ingredients"].apply(
        lambda v: format_multilabel(parse_multilabel(v, aliases=INGREDIENT_ALIASES))
    )
    valid_skin_types = tuple(s for s in SUPPORTED_SKIN_TYPES if s != "Not sure")
    df["skin_types"] = df["skin_types"].apply(
        lambda v: format_multilabel(parse_multilabel(v, aliases=SKIN_TYPE_ALIASES, allowed_values=valid_skin_types))
    )
    df["skin_concerns"] = df["skin_concerns"].apply(
        lambda v: format_multilabel(parse_multilabel(v, aliases=CONCERN_ALIASES, allowed_values=SUPPORTED_CONCERNS))
    )

    # 7. Normalize categorical status fields
    df["usage_time"] = df["usage_time"].apply(
        lambda v: normalize_text(v) if normalize_text(v) in {"AM", "PM", "AM & PM"} else UNKNOWN_TOKEN
    )
    df["fragrance_free"] = df["fragrance_free"].apply(
        lambda v: normalize_text(v) if normalize_text(v) in {"Yes", "No"} else UNKNOWN_TOKEN
    )
    df["availability_status"] = df["availability_status"].apply(
        lambda v: normalize_text(v) if normalize_text(v) in {"In Stock", "Out of Stock"} else UNKNOWN_TOKEN
    )

    # 8. URL validation & non-facial/bundle filtering
    keep_mask = []
    for _, row in df.iterrows():
        pid = str(row["product_id"])
        pname = str(row["product_name"])
        if row["price_pkr"] is None or pd.isna(row["price_pkr"]):
            excluded_records.append({"product_id": pid, "product_name": pname, "reason": "invalid_or_zero_price"})
            keep_mask.append(False)
            continue
        if not is_valid_url(row["product_url"]) or not is_valid_url(row["source_url"]):
            excluded_records.append({"product_id": pid, "product_name": pname, "reason": "invalid_product_or_source_url"})
            keep_mask.append(False)
            continue
        is_excluded, reason = is_non_facial_or_bundle(pname, str(row["product_description"]))
        if is_excluded:
            excluded_records.append({"product_id": pid, "product_name": pname, "reason": reason})
            keep_mask.append(False)
            continue
        if not is_valid_url(row["image_url"]):
            row["image_url"] = UNKNOWN_TOKEN
        keep_mask.append(True)

    df_cleaned = df[keep_mask].copy().reset_index(drop=True)
    # Re-verify image_url column validity explicitly
    df_cleaned["image_url"] = df_cleaned["image_url"].apply(lambda u: u if is_valid_url(u) else UNKNOWN_TOKEN)

    audit = {
        "initial_raw_rows": int(initial_rows),
        "duplicates_removed": int(duplicates_removed),
        "excluded_invalid_or_non_facial_rows": len(excluded_records),
        "final_cleaned_rows": int(len(df_cleaned)),
        "excluded_details": excluded_records,
    }
    return df_cleaned, audit


def clean_ingredients_dataframe(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalize Dataset B (ingredients)."""
    df = df_raw.copy()
    for col in df.columns:
        df[col] = df[col].apply(normalize_text)
    df["commonly_associated_concerns"] = df["commonly_associated_concerns"].apply(
        lambda v: format_multilabel(parse_multilabel(v, aliases=CONCERN_ALIASES, allowed_values=SUPPORTED_CONCERNS))
    )
    valid_skin_types = tuple(s for s in SUPPORTED_SKIN_TYPES if s != "Not sure")
    df["relevant_skin_types"] = df["relevant_skin_types"].apply(
        lambda v: format_multilabel(parse_multilabel(v, aliases=SKIN_TYPE_ALIASES, allowed_values=valid_skin_types))
    )
    return df.drop_duplicates(subset=["ingredient_id"]).reset_index(drop=True)


def clean_concern_mapping_dataframe(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Validate and normalize Dataset C (concern_mapping)."""
    df = df_raw.copy()
    for col in df.columns:
        df[col] = df[col].apply(normalize_text)
    df["relevant_product_categories"] = df["relevant_product_categories"].apply(
        lambda v: format_multilabel(parse_multilabel(v, allowed_values=SUPPORTED_PRODUCT_CATEGORIES))
    )
    return df.drop_duplicates(subset=["concern_id"]).reset_index(drop=True)


def normalize_user_profile(profile: dict[str, Any]) -> dict[str, Any]:
    """Normalize user assessment inputs using the exact same canonical vocabulary."""
    skin_type_raw = normalize_text(profile.get("skin_type", "Not sure"))
    skin_type = SKIN_TYPE_ALIASES.get(skin_type_raw.lower(), skin_type_raw)
    if skin_type not in SUPPORTED_SKIN_TYPES:
        skin_type = "Not sure"

    concerns = parse_multilabel(
        profile.get("skin_concerns", []),
        aliases=CONCERN_ALIASES,
        allowed_values=SUPPORTED_CONCERNS,
    )
    if not concerns:
        concerns = ["Other / Not Sure"]

    budget_val = normalize_pkr_price(profile.get("budget_pkr"))
    preferred_brands = parse_multilabel(profile.get("preferred_brands", []))
    preferred_ingredients = parse_multilabel(profile.get("preferred_ingredients", []), aliases=INGREDIENT_ALIASES)
    avoided_ingredients = parse_multilabel(profile.get("avoided_ingredients", []), aliases=INGREDIENT_ALIASES)
    allergies = parse_multilabel(profile.get("allergies", []), aliases=INGREDIENT_ALIASES)

    return {
        "skin_type": skin_type,
        "skin_concerns": concerns,
        "budget_pkr": budget_val,
        "budget_mode": normalize_text(profile.get("budget_mode", "Total skincare routine budget")),
        "fragrance_free_only": bool(profile.get("fragrance_free_only", False)),
        "preferred_brands": preferred_brands,
        "preferred_ingredients": preferred_ingredients,
        "avoided_ingredients": avoided_ingredients,
        "allergies": allergies,
    }
