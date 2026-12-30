"""Verified skincare product catalogue loader, filter, and KNN similarity lookup."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.metrics.pairwise import cosine_similarity

from config.settings import PRODUCTS_CLEANED_PATH, RECOMMENDATION_MODELS_DIR
from src.data_processing import parse_multilabel


class ProductCatalogue:
    """Provides safe read/filter/comparison operations on products_cleaned.csv."""

    def __init__(self, csv_path: Path | None = None) -> None:
        self.csv_path = csv_path or PRODUCTS_CLEANED_PATH
        if not self.csv_path.exists():
            raise FileNotFoundError(
                f"Cleaned product catalogue not found at {self.csv_path}. "
                "Please run notebooks/03_data_preprocessing.ipynb first."
            )
        self.df = pd.read_csv(self.csv_path)
        self.df["price_pkr"] = pd.to_numeric(self.df["price_pkr"], errors="coerce")

    def get_all(self) -> pd.DataFrame:
        """Return a copy of the full verified product catalogue."""
        return self.df.copy()

    def filter_products(
        self,
        search_query: str = "",
        brands: list[str] | None = None,
        categories: list[str] | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        skin_types: list[str] | None = None,
        concerns: list[str] | None = None,
        ingredients: list[str] | None = None,
        availability: list[str] | None = None,
        sort_by: str = "Price: Low to High",
    ) -> pd.DataFrame:
        """Filter and sort products for Product Explorer."""
        df = self.df.copy()

        if search_query and search_query.strip():
            q = search_query.strip().lower()
            mask = (
                df["product_name"].str.lower().str.contains(q, na=False)
                | df["brand"].str.lower().str.contains(q, na=False)
                | df["key_ingredients"].str.lower().str.contains(q, na=False)
                | df["product_description"].str.lower().str.contains(q, na=False)
            )
            df = df[mask]

        if brands:
            df = df[df["brand"].isin(brands)]
        if categories:
            df = df[df["category"].isin(categories)]
        if min_price is not None:
            df = df[df["price_pkr"] >= float(min_price)]
        if max_price is not None:
            df = df[df["price_pkr"] <= float(max_price)]
        if availability:
            df = df[df["availability_status"].isin(availability)]

        if skin_types:
            wanted = {s.lower() for s in skin_types}
            df = df[df["skin_types"].apply(lambda v: bool(wanted & {x.lower() for x in parse_multilabel(v)}))]
        if concerns:
            wanted = {c.lower() for c in concerns}
            df = df[df["skin_concerns"].apply(lambda v: bool(wanted & {x.lower() for x in parse_multilabel(v)}))]
        if ingredients:
            wanted = {i.lower() for i in ingredients}
            df = df[df["key_ingredients"].apply(lambda v: bool(wanted & {x.lower() for x in parse_multilabel(v)}))]

        if sort_by == "Price: Low to High":
            df = df.sort_values("price_pkr", ascending=True)
        elif sort_by == "Price: High to Low":
            df = df.sort_values("price_pkr", ascending=False)
        elif sort_by == "Name: A to Z":
            df = df.sort_values("product_name", ascending=True)
        elif sort_by == "Brand: A to Z":
            df = df.sort_values(["brand", "product_name"], ascending=True)

        return df.reset_index(drop=True)

    def get_similar_products(
        self,
        product_id: str,
        top_k: int = 4,
        models_dir: Path | None = None,
    ) -> pd.DataFrame:
        """Retrieve top_k similar products using fitted KNN/TF-IDF artifacts."""
        mdir = models_dir or RECOMMENDATION_MODELS_DIR
        matches = self.df.index[self.df["product_id"] == product_id].tolist()
        if not matches:
            return pd.DataFrame()
        row_idx = matches[0]

        tfidf_path = mdir / "product_tfidf.npz"
        knn_path = mdir / "knn_similar_products.joblib"
        if not tfidf_path.exists():
            return pd.DataFrame()

        tfidf_mat = sparse.load_npz(tfidf_path)
        if knn_path.exists():
            knn = joblib.load(knn_path)
            dists, idxs = knn.kneighbors(tfidf_mat[row_idx], n_neighbors=min(top_k + 1, len(self.df)))
            cand_indices = [int(j) for j in idxs[0] if int(j) != row_idx][:top_k]
            scores = [round(float(1.0 - d), 4) for j, d in zip(idxs[0], dists[0]) if int(j) != row_idx][:top_k]
        else:
            sims = cosine_similarity(tfidf_mat[row_idx], tfidf_mat).ravel()
            order = [int(j) for j in sims.argsort()[::-1] if int(j) != row_idx][:top_k]
            cand_indices = order
            scores = [round(float(sims[j]), 4) for j in order]

        out = self.df.iloc[cand_indices].copy()
        out["similarity_score"] = scores
        return out.reset_index(drop=True)
