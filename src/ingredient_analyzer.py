"""Evidence-informed ingredient analysis and safety-conflict checking."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from config.settings import CONCERN_MAPPING_CLEANED_PATH, INGREDIENTS_CLEANED_PATH
from src.data_processing import INGREDIENT_ALIASES, is_unknown, parse_multilabel

SENSITIVE_HIGH_RISK_ACTIVES: set[str] = {"Benzoyl Peroxide", "Retinoids", "Glycolic Acid"}
FRAGRANCE_INCI_PATTERN = re.compile(
    r"\b(?:fragrance|parfum|perfume|essential\s+oil|linalool|limonene|citronellol|geraniol)\b",
    re.I,
)


@dataclass
class IngredientGuidance:
    """Structured ingredient and category guidance derived from Datasets B & C."""

    relevant_ingredients: list[dict[str, Any]] = field(default_factory=list)
    relevant_ingredient_names: list[str] = field(default_factory=list)
    relevant_categories: list[str] = field(default_factory=list)
    precautions: list[str] = field(default_factory=list)
    evidence_sources: list[str] = field(default_factory=list)


class IngredientAnalyzer:
    """Connects Datasets B (ingredients) and C (concern_mapping) to user profiles."""

    def __init__(
        self,
        ingredients_path: Path | None = None,
        concern_mapping_path: Path | None = None,
    ) -> None:
        ing_path = ingredients_path or INGREDIENTS_CLEANED_PATH
        con_path = concern_mapping_path or CONCERN_MAPPING_CLEANED_PATH
        if not ing_path.exists():
            raise FileNotFoundError(f"Ingredient knowledge base not found at {ing_path}")
        if not con_path.exists():
            raise FileNotFoundError(f"Concern mapping dataset not found at {con_path}")
        self.ingredients_df = pd.read_csv(ing_path)
        self.concern_df = pd.read_csv(con_path)
        self._ing_lookup = {
            str(r["ingredient_name"]).strip().lower(): r.to_dict()
            for _, r in self.ingredients_df.iterrows()
        }

    def analyze_profile(self, user_profile: dict[str, Any]) -> IngredientGuidance:
        """Retrieve evidence-informed ingredients, categories, and cautions for a normalized profile."""
        concerns = user_profile.get("skin_concerns") or ["Other / Not Sure"]
        skin_type = user_profile.get("skin_type", "Not sure")
        excluded = {
            x.lower()
            for x in (user_profile.get("allergies", []) + user_profile.get("avoided_ingredients", []))
        }

        matched_rows = self.concern_df[self.concern_df["concern_name"].isin(concerns)]
        if matched_rows.empty:
            matched_rows = self.concern_df[self.concern_df["concern_name"] == "Other / Not Sure"]

        candidate_ings: list[str] = []
        seen_ings: set[str] = set()
        candidate_cats: list[str] = []
        seen_cats: set[str] = set()
        precautions: list[str] = []
        seen_prec: set[str] = set()
        sources: list[str] = []
        seen_src: set[str] = set()

        for _, row in matched_rows.iterrows():
            for ing in parse_multilabel(row["potentially_relevant_ingredients"], aliases=INGREDIENT_ALIASES):
                low = ing.lower()
                if low in excluded or low in seen_ings:
                    continue
                seen_ings.add(low)
                candidate_ings.append(ing)
            for cat in parse_multilabel(row["relevant_product_categories"]):
                if cat not in seen_cats:
                    seen_cats.add(cat)
                    candidate_cats.append(cat)
            caution = str(row.get("caution_notes", "")).strip()
            if caution and caution not in seen_prec:
                seen_prec.add(caution)
                precautions.append(caution)
            for src in parse_multilabel(row.get("evidence_source", "")):
                if src not in seen_src:
                    seen_src.add(src)
                    sources.append(src)

        # Add preferred ingredients if not excluded
        for pref_ing in user_profile.get("preferred_ingredients", []):
            if pref_ing.lower() not in excluded and pref_ing.lower() not in seen_ings:
                seen_ings.add(pref_ing.lower())
                candidate_ings.append(pref_ing)

        # Ensure baseline routine categories are always considered safely
        for base_cat in ("Cleanser", "Moisturizer", "Sunscreen"):
            if base_cat not in seen_cats:
                seen_cats.add(base_cat)
                candidate_cats.append(base_cat)

        detailed_ings: list[dict[str, Any]] = []
        for name in candidate_ings:
            info = self._ing_lookup.get(name.lower())
            if info:
                item = dict(info)
                if skin_type == "Sensitive" and name in SENSITIVE_HIGH_RISK_ACTIVES:
                    item["sensitive_skin_caution"] = (
                        f"Use caution: {name} carries higher irritation potential on Sensitive skin; patch-test or start gently."
                    )
                detailed_ings.append(item)
            else:
                detailed_ings.append({"ingredient_name": name, "evidence_source": "User preference"})

        if skin_type == "Sensitive":
            precautions.insert(
                0,
                "Sensitive skin selected: prioritize barrier-supporting, fragrance-free formulas and introduce any active treatment slowly after patch testing.",
            )

        return IngredientGuidance(
            relevant_ingredients=detailed_ings,
            relevant_ingredient_names=candidate_ings,
            relevant_categories=candidate_cats,
            precautions=precautions,
            evidence_sources=sources,
        )

    @staticmethod
    def check_product_safety(
        product_row: pd.Series,
        allergies: list[str],
        avoided_ingredients: list[str],
        fragrance_free_only: bool = False,
    ) -> tuple[bool, list[str], list[str]]:
        """Check whether a product passes hard allergy/avoidance/fragrance safety rules.

        Returns:
            (is_safe, exclusion_reasons, soft_warnings)
        """
        exclusions: list[str] = []
        warnings: list[str] = []

        key_ings = [k.lower() for k in parse_multilabel(product_row.get("key_ingredients"), aliases=INGREDIENT_ALIASES)]
        full_ings = "" if is_unknown(product_row.get("ingredients")) else str(product_row.get("ingredients")).lower()
        title_desc = f"{product_row.get('product_name', '')} {product_row.get('product_description', '')}".lower()
        searchable = f"{' '.join(key_ings)} {full_ings} {title_desc}"

        for restricted_label, items in (("allergy", allergies), ("avoided ingredient", avoided_ingredients)):
            for term in items:
                norm_term = term.strip().lower()
                if not norm_term:
                    continue
                pattern = re.compile(rf"\b{re.escape(norm_term)}\b", re.I)
                if norm_term in key_ings or pattern.search(searchable):
                    exclusions.append(f"Excluded due to {restricted_label}: {term}")

        frag_flag = str(product_row.get("fragrance_free", "unknown")).strip()
        if fragrance_free_only:
            if frag_flag == "No" or (full_ings and FRAGRANCE_INCI_PATTERN.search(full_ings)):
                exclusions.append("Excluded because fragrance/essential oil content conflicts with fragrance-free preference.")
            elif frag_flag == "unknown":
                warnings.append("Fragrance-free status unverified on brand website; check label before use.")

        return len(exclusions) == 0, exclusions, warnings
