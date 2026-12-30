"""Reusable feature engineering pipeline for SkinWise AI.

Provides consistent TF-IDF text vectorization, multi-label encoding, one-hot
encoding, and numeric scaling across notebook experiments and runtime inference.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import MultiLabelBinarizer, OneHotEncoder, StandardScaler

from config.settings import (
    RECOMMENDATION_MODELS_DIR,
    SUPPORTED_CONCERNS,
    SUPPORTED_SKIN_TYPES,
)
from src.data_processing import (
    CONCERN_ALIASES,
    INGREDIENT_ALIASES,
    SKIN_TYPE_ALIASES,
    is_unknown,
    normalize_text,
    parse_multilabel,
)


def _safe_text_piece(value: Any) -> str:
    """Return cleaned text or empty string when value is unknown/missing."""
    if is_unknown(value):
        return ""
    text = normalize_text(value)
    return "" if text == "unknown" else text


def build_product_text(row: pd.Series) -> str:
    """Create a clean text document for a product, excluding 'unknown' placeholders."""
    parts = [
        _safe_text_piece(row.get("product_name")),
        _safe_text_piece(row.get("category")),
        " ".join(parse_multilabel(row.get("key_ingredients"), aliases=INGREDIENT_ALIASES)),
        " ".join(parse_multilabel(row.get("skin_concerns"), aliases=CONCERN_ALIASES)),
        " ".join(parse_multilabel(row.get("skin_types"), aliases=SKIN_TYPE_ALIASES)),
        _safe_text_piece(row.get("ingredients")),
        _safe_text_piece(row.get("product_description")),
    ]
    return " ".join(p for p in parts if p).strip().lower()


def build_user_query_text(
    user_profile: dict[str, Any],
    relevant_ingredients: list[str] | None = None,
) -> str:
    """Convert normalized user profile and retrieved ingredients into a TF-IDF query."""
    parts: list[str] = []
    skin_type = user_profile.get("skin_type", "")
    if skin_type and skin_type != "Not sure":
        parts.append(skin_type)
    for c in user_profile.get("skin_concerns", []):
        if c != "Other / Not Sure":
            parts.append(c)
    for ing in user_profile.get("preferred_ingredients", []):
        parts.append(ing)
    for ing in (relevant_ingredients or []):
        parts.append(ing)
    return " ".join(parts).strip().lower()


@dataclass
class ProductFeaturePipeline:
    """Fits and applies consistent feature transformations for product catalogue & queries."""

    tfidf_max_features: int = 1200
    tfidf_min_df: int = 2
    tfidf: TfidfVectorizer = field(init=False)
    mlb_skin_types: MultiLabelBinarizer = field(init=False)
    mlb_concerns: MultiLabelBinarizer = field(init=False)
    mlb_ingredients: MultiLabelBinarizer = field(init=False)
    ohe_categorical: OneHotEncoder = field(init=False)
    numeric_scaler: StandardScaler = field(init=False)
    size_median_fallback_: float = field(default=50.0, init=False)
    feature_names_structured_: list[str] = field(default_factory=list, init=False)
    is_fitted_: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        self.tfidf = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=self.tfidf_max_features,
            min_df=self.tfidf_min_df,
            stop_words="english",
            sublinear_tf=True,
        )
        valid_skins = [s for s in SUPPORTED_SKIN_TYPES if s != "Not sure"]
        valid_concerns = [c for c in SUPPORTED_CONCERNS if c != "Other / Not Sure"]
        self.mlb_skin_types = MultiLabelBinarizer(classes=valid_skins)
        self.mlb_concerns = MultiLabelBinarizer(classes=valid_concerns)
        self.mlb_ingredients = MultiLabelBinarizer()
        self.ohe_categorical = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
        self.numeric_scaler = StandardScaler()

    def _prepare_numeric_frame(self, df: pd.DataFrame, fit: bool = False) -> np.ndarray:
        """Transform price_pkr (log1p) and size_value with an explicit size_known flag."""
        log_price = np.log1p(pd.to_numeric(df["price_pkr"], errors="coerce").fillna(0.0).clip(lower=0.0))
        raw_size = pd.to_numeric(df.get("size_value"), errors="coerce")
        size_known = raw_size.notna().astype(float)
        if fit:
            valid_sizes = raw_size.dropna()
            self.size_median_fallback_ = float(valid_sizes.median()) if not valid_sizes.empty else 50.0
        size_filled = raw_size.fillna(self.size_median_fallback_)
        arr = np.column_stack([log_price.to_numpy(), size_filled.to_numpy(), size_known.to_numpy()])
        return self.numeric_scaler.fit_transform(arr) if fit else self.numeric_scaler.transform(arr)

    def fit(self, df: pd.DataFrame) -> "ProductFeaturePipeline":
        """Fit all vectorizers, encoders, and scalers on the cleaned product DataFrame."""
        texts = df.apply(build_product_text, axis=1).tolist()
        self.tfidf.fit(texts)

        skins = df["skin_types"].apply(lambda v: parse_multilabel(v, aliases=SKIN_TYPE_ALIASES)).tolist()
        concerns = df["skin_concerns"].apply(lambda v: parse_multilabel(v, aliases=CONCERN_ALIASES)).tolist()
        ings = df["key_ingredients"].apply(lambda v: parse_multilabel(v, aliases=INGREDIENT_ALIASES)).tolist()

        self.mlb_skin_types.fit(skins)
        self.mlb_concerns.fit(concerns)
        self.mlb_ingredients.fit(ings)

        cat_df = df[["category", "brand", "fragrance_free"]].fillna("unknown").astype(str)
        self.ohe_categorical.fit(cat_df)
        self._prepare_numeric_frame(df, fit=True)

        self.feature_names_structured_ = (
            [f"skin_{c}" for c in self.mlb_skin_types.classes_]
            + [f"concern_{c}" for c in self.mlb_concerns.classes_]
            + [f"ing_{c}" for c in self.mlb_ingredients.classes_]
            + list(self.ohe_categorical.get_feature_names_out(["category", "brand", "fragrance_free"]))
            + ["num_log_price", "num_size_filled", "num_size_known"]
        )
        self.is_fitted_ = True
        return self

    def transform(self, df: pd.DataFrame) -> dict[str, Any]:
        """Transform a product DataFrame into TF-IDF, structured, and combined matrices."""
        if not self.is_fitted_:
            raise RuntimeError("ProductFeaturePipeline must be fitted before calling transform().")

        texts = df.apply(build_product_text, axis=1).tolist()
        tfidf_matrix = self.tfidf.transform(texts)

        skins = df["skin_types"].apply(lambda v: parse_multilabel(v, aliases=SKIN_TYPE_ALIASES)).tolist()
        concerns = df["skin_concerns"].apply(lambda v: parse_multilabel(v, aliases=CONCERN_ALIASES)).tolist()
        ings = df["key_ingredients"].apply(lambda v: parse_multilabel(v, aliases=INGREDIENT_ALIASES)).tolist()

        skin_bin = self.mlb_skin_types.transform(skins)
        concern_bin = self.mlb_concerns.transform(concerns)
        ing_bin = self.mlb_ingredients.transform(ings)

        cat_df = df[["category", "brand", "fragrance_free"]].fillna("unknown").astype(str)
        ohe_mat = self.ohe_categorical.transform(cat_df)
        num_mat = self._prepare_numeric_frame(df, fit=False)

        structured_matrix = np.hstack([skin_bin, concern_bin, ing_bin, ohe_mat, num_mat])
        combined_matrix = sparse.hstack([tfidf_matrix, sparse.csr_matrix(structured_matrix)]).tocsr()

        return {
            "tfidf_matrix": tfidf_matrix,
            "structured_matrix": structured_matrix,
            "combined_matrix": combined_matrix,
            "skin_matrix": skin_bin,
            "concern_matrix": concern_bin,
            "ingredient_matrix": ing_bin,
        }

    def fit_transform(self, df: pd.DataFrame) -> dict[str, Any]:
        """Fit pipeline on df and return transformed feature matrices."""
        return self.fit(df).transform(df)

    def transform_query(
        self,
        user_profile: dict[str, Any],
        relevant_ingredients: list[str] | None = None,
    ) -> sparse.csr_matrix:
        """Transform a normalized user profile into the fitted TF-IDF vector space."""
        if not self.is_fitted_:
            raise RuntimeError("ProductFeaturePipeline must be fitted before calling transform_query().")
        query_text = build_user_query_text(user_profile, relevant_ingredients)
        return self.tfidf.transform([query_text])

    def save(self, path: Path | None = None) -> Path:
        """Persist fitted feature pipeline using joblib."""
        target = path or (RECOMMENDATION_MODELS_DIR / "feature_pipeline.joblib")
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, target)
        return target

    @classmethod
    def load(cls, path: Path | None = None) -> "ProductFeaturePipeline":
        """Load a fitted feature pipeline artifact."""
        target = path or (RECOMMENDATION_MODELS_DIR / "feature_pipeline.joblib")
        return joblib.load(target)
