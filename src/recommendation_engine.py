"""End-to-end personalized skincare recommendation engine for SkinWise AI.

Implements the complete safety-first pipeline:
1. Normalize unified skin profile
2. Retrieve evidence-informed ingredients & categories
3. Filter verified catalogue candidates (availability + hard safety exclusions)
4. Apply consistent PKR budget filtering (routine budget vs product purchase budget)
5. Compute TF-IDF cosine similarity + transparent weighted ranking
6. Select concise, non-bloated core + targeted products with explanations & alternatives
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.metrics.pairwise import cosine_similarity

from config.settings import (
    CONCERN_MAPPING_CLEANED_PATH,
    DEFAULT_RANKING_WEIGHTS,
    INGREDIENTS_CLEANED_PATH,
    PRODUCTS_CLEANED_PATH,
    RECOMMENDATION_MODELS_DIR,
)
from src.data_processing import normalize_user_profile
from src.feature_engineering import ProductFeaturePipeline
from src.ingredient_analyzer import IngredientAnalyzer, IngredientGuidance
from src.product_catalogue import ProductCatalogue
from src.ranking import score_and_rank_candidates


@dataclass
class RecommendationResult:
    """Structured output returned by RecommendationEngine.recommend()."""

    normalized_profile: dict[str, Any]
    ingredient_guidance: IngredientGuidance
    recommended_products: pd.DataFrame
    alternative_products: pd.DataFrame
    total_recommended_pkr: float = 0.0
    excluded_safety_count: int = 0
    excluded_out_of_stock_count: int = 0
    excluded_budget_count: int = 0
    status_message: str = ""
    warnings: list[str] = field(default_factory=list)


class RecommendationEngine:
    """Safety-first content + rule-based skincare recommendation engine."""

    def __init__(
        self,
        products_path: Path | None = None,
        ingredients_path: Path | None = None,
        concern_mapping_path: Path | None = None,
        models_dir: Path | None = None,
        ranking_weights: dict[str, float] | None = None,
    ) -> None:
        self.catalogue = ProductCatalogue(products_path or PRODUCTS_CLEANED_PATH)
        self.ingredient_analyzer = IngredientAnalyzer(
            ingredients_path or INGREDIENTS_CLEANED_PATH,
            concern_mapping_path or CONCERN_MAPPING_CLEANED_PATH,
        )
        self.models_dir = models_dir or RECOMMENDATION_MODELS_DIR
        self.ranking_weights = ranking_weights or dict(DEFAULT_RANKING_WEIGHTS)

        self.df_all = self.catalogue.get_all()
        pipeline_path = self.models_dir / "feature_pipeline.joblib"
        tfidf_path = self.models_dir / "product_tfidf.npz"
        if pipeline_path.exists() and tfidf_path.exists() and products_path is None:
            self.feature_pipeline = ProductFeaturePipeline.load(pipeline_path)
            self.product_tfidf = sparse.load_npz(tfidf_path)
            if self.product_tfidf.shape[0] != len(self.df_all):
                feats = self.feature_pipeline.fit_transform(self.df_all)
                self.product_tfidf = feats["tfidf_matrix"]
        else:
            # Fit cleanly on custom/test catalogue DataFrame
            self.feature_pipeline = ProductFeaturePipeline(tfidf_min_df=1)
            feats = self.feature_pipeline.fit_transform(self.df_all)
            self.product_tfidf = feats["tfidf_matrix"]

    @staticmethod
    def _assign_priority(category: str, idx_in_category_group: int) -> str:
        if category in {"Cleanser", "Moisturizer", "Sunscreen"}:
            return "Essential"
        if category in {"Serum", "Treatment"} and idx_in_category_group == 0:
            return "Targeted Treatment"
        return "Supporting"

    def _select_concise_bundle(
        self,
        ranked_df: pd.DataFrame,
        budget_pkr: float | None,
        budget_mode: str,
        skin_concerns: list[str] | None = None,
        max_items: int = 4,
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Select a concise non-bloated set of products respecting the selected PKR budget mode."""
        if ranked_df.empty:
            return ranked_df.copy(), ranked_df.copy()

        selected_rows: list[dict[str, Any]] = []
        selected_ids: set[str] = set()
        running_total = 0.0

        def can_add(price: float) -> bool:
            if budget_pkr is None:
                return True
            return (running_total + price) <= (budget_pkr + 1e-6)

        if budget_mode == "Total skincare routine budget":
            # Prioritize Moisturizers before Targeted actives when dryness/barrier concerns dominate
            barrier_concerns = {"Dryness", "Dehydrated Appearance", "Redness", "Irritation"}
            if barrier_concerns & set(skin_concerns or []):
                role_groups: list[tuple[str, tuple[str, ...]]] = [
                    ("Cleanser", ("Cleanser",)),
                    ("Moisturizer", ("Moisturizer",)),
                    ("Targeted", ("Serum", "Treatment")),
                    ("Sunscreen", ("Sunscreen",)),
                ]
            else:
                role_groups = [
                    ("Cleanser", ("Cleanser",)),
                    ("Targeted", ("Serum", "Treatment")),
                    ("Moisturizer", ("Moisturizer",)),
                    ("Sunscreen", ("Sunscreen",)),
                ]
            for role_name, cats in role_groups:
                pool = ranked_df[ranked_df["category"].isin(cats)]
                if role_name == "Targeted":
                    pool = pool[pool["final_score"] >= 0.35]
                if pool.empty:
                    continue
                # Pick highest-ranked item that fits remaining budget; if top doesn't fit, fall back to best affordable in role
                affordable = pool[pool["price_pkr"].apply(can_add)]
                if not affordable.empty:
                    # Prefer top-scored item unless budget is tight and cheaper option enables more steps
                    chosen = affordable.iloc[0].to_dict()
                    chosen["priority"] = "Essential" if role_name != "Targeted" else "Targeted Treatment"
                    selected_rows.append(chosen)
                    selected_ids.add(chosen["product_id"])
                    running_total += float(chosen["price_pkr"])

            # Optional second targeted product if budget & max_items allow
            if len(selected_rows) < max_items:
                extra_pool = ranked_df[
                    (~ranked_df["product_id"].isin(selected_ids))
                    & (ranked_df["category"].isin(["Serum", "Treatment", "Toner", "Exfoliant"]))
                ]
                for _, cand in extra_pool.iterrows():
                    if len(selected_rows) >= max_items:
                        break
                    if can_add(float(cand["price_pkr"])):
                        item = cand.to_dict()
                        item["priority"] = "Supporting"
                        selected_rows.append(item)
                        selected_ids.add(item["product_id"])
                        running_total += float(item["price_pkr"])
                        break
        else:
            # "Total product purchase budget": prioritize top-ranked items across distinct categories within budget cap
            used_cats: dict[str, int] = {}
            for _, cand in ranked_df.iterrows():
                if len(selected_rows) >= max_items:
                    break
                cat = str(cand["category"])
                limit_for_cat = 1 if cat in {"Cleanser", "Moisturizer", "Sunscreen"} else 2
                if used_cats.get(cat, 0) >= limit_for_cat:
                    continue
                if can_add(float(cand["price_pkr"])):
                    item = cand.to_dict()
                    item["priority"] = self._assign_priority(cat, used_cats.get(cat, 0))
                    selected_rows.append(item)
                    selected_ids.add(item["product_id"])
                    used_cats[cat] = used_cats.get(cat, 0) + 1
                    running_total += float(item["price_pkr"])

        # Fallback: if greedy routine order missed a cheaper item that fits under tight budget
        if not selected_rows and budget_pkr is not None:
            affordable_any = ranked_df[ranked_df["price_pkr"] <= budget_pkr]
            if not affordable_any.empty:
                item = affordable_any.iloc[0].to_dict()
                item["priority"] = self._assign_priority(str(item["category"]), 0)
                selected_rows.append(item)
                selected_ids.add(item["product_id"])

        selected_df = pd.DataFrame(selected_rows)
        alternatives_df = ranked_df[~ranked_df["product_id"].isin(selected_ids)].head(6).reset_index(drop=True)
        return selected_df, alternatives_df

    def recommend(
        self,
        raw_profile: dict[str, Any],
        max_items: int = 4,
        include_out_of_stock: bool = False,
    ) -> RecommendationResult:
        """Execute the full recommendation pipeline for a user skin profile."""
        profile = normalize_user_profile(raw_profile)
        guidance = self.ingredient_analyzer.analyze_profile(profile)

        df = self.df_all.copy()
        query_vec = self.feature_pipeline.transform_query(
            profile,
            relevant_ingredients=guidance.relevant_ingredient_names,
        )
        all_sims = cosine_similarity(query_vec, self.product_tfidf).ravel()
        df["_sim"] = all_sims

        # Step 1: Availability filtering
        out_of_stock_count = 0
        if not include_out_of_stock:
            oos_mask = df["availability_status"] == "Out of Stock"
            out_of_stock_count = int(oos_mask.sum())
            df = df[~oos_mask].copy()

        # Step 2: Hard Safety & Sensitivity Exclusions (MUST override similarity)
        safe_rows = []
        safety_warnings_map: dict[str, list[str]] = {}
        excluded_safety = 0
        for _, row in df.iterrows():
            is_safe, _reasons, soft_warn = self.ingredient_analyzer.check_product_safety(
                product_row=row,
                allergies=profile["allergies"],
                avoided_ingredients=profile["avoided_ingredients"],
                fragrance_free_only=profile["fragrance_free_only"],
            )
            if not is_safe:
                excluded_safety += 1
                continue
            safe_rows.append(row)
            if soft_warn:
                safety_warnings_map[str(row["product_id"])] = soft_warn

        df_safe = pd.DataFrame(safe_rows) if safe_rows else df.iloc[0:0].copy()

        # Step 3: Budget Filtering
        budget_pkr = profile.get("budget_pkr")
        excluded_budget = 0
        if budget_pkr is not None and not df_safe.empty:
            within_mask = df_safe["price_pkr"] <= float(budget_pkr)
            excluded_budget = int((~within_mask).sum())
            df_eligible = df_safe[within_mask].copy()
        else:
            df_eligible = df_safe.copy()

        if df_eligible.empty:
            msg = (
                f"No suitable verified products were found within your PKR {budget_pkr:,.0f} budget and safety filters."
                if budget_pkr is not None
                else "No suitable verified products matched your safety filters."
            )
            return RecommendationResult(
                normalized_profile=profile,
                ingredient_guidance=guidance,
                recommended_products=pd.DataFrame(),
                alternative_products=pd.DataFrame(),
                total_recommended_pkr=0.0,
                excluded_safety_count=excluded_safety,
                excluded_out_of_stock_count=out_of_stock_count,
                excluded_budget_count=excluded_budget,
                status_message=msg,
                warnings=guidance.precautions,
            )

        # Step 4: Rank eligible candidates
        ranked = score_and_rank_candidates(
            candidates_df=df_eligible.drop(columns=["_sim"]),
            cosine_sims=df_eligible["_sim"].to_numpy(),
            user_profile=profile,
            relevant_ingredients=guidance.relevant_ingredient_names,
            relevant_categories=guidance.relevant_categories,
            weights=self.ranking_weights,
        )

        # Attach product-specific precautions
        def _build_precaution(row: pd.Series) -> str:
            notes = list(safety_warnings_map.get(str(row["product_id"]), []))
            if profile["skin_type"] == "Sensitive" and any(
                a in str(row.get("key_ingredients", "")) for a in ("Retinoids", "Salicylic Acid", "Glycolic Acid")
            ):
                notes.append("Contains an active exfoliant/retinoid; patch-test and introduce gradually.")
            return " ".join(notes) if notes else "Patch-test before first full-face use."

        ranked["precautions"] = ranked.apply(_build_precaution, axis=1)

        # Step 5: Select concise routine/product bundle respecting budget_mode
        selected_df, alt_df = self._select_concise_bundle(
            ranked_df=ranked,
            budget_pkr=budget_pkr,
            budget_mode=profile["budget_mode"],
            skin_concerns=profile["skin_concerns"],
            max_items=max_items,
        )
        total_pkr = round(float(selected_df["price_pkr"].sum()), 2) if not selected_df.empty else 0.0

        return RecommendationResult(
            normalized_profile=profile,
            ingredient_guidance=guidance,
            recommended_products=selected_df,
            alternative_products=alt_df,
            total_recommended_pkr=total_pkr,
            excluded_safety_count=excluded_safety,
            excluded_out_of_stock_count=out_of_stock_count,
            excluded_budget_count=excluded_budget,
            status_message=(
                f"Found {len(selected_df)} recommended products (Total: PKR {total_pkr:,.0f}) "
                f"from {len(df_eligible)} eligible verified options."
            ),
            warnings=guidance.precautions,
        )
