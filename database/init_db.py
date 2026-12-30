"""Idempotent database initialization and catalogue/knowledge-base seeding script."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from config.settings import (
    CONCERN_MAPPING_CLEANED_PATH,
    DATABASE_URL,
    INGREDIENTS_CLEANED_PATH,
    PRODUCTS_CLEANED_PATH,
)
from database.schema import ConcernMapping, Ingredient, Product, ProductIngredient
from src.data_processing import INGREDIENT_ALIASES, parse_multilabel
from src.database import DatabaseManager


def init_and_seed_database(
    database_url: str | None = None,
    products_path: Path | None = None,
    ingredients_path: Path | None = None,
    concern_mapping_path: Path | None = None,
) -> DatabaseManager:
    """Create database tables and seed verified products, ingredients, and concern mappings."""
    db = DatabaseManager(database_url or DATABASE_URL)
    db.create_tables()

    df_ing = pd.read_csv(ingredients_path or INGREDIENTS_CLEANED_PATH)
    df_con = pd.read_csv(concern_mapping_path or CONCERN_MAPPING_CLEANED_PATH)
    df_prod = pd.read_csv(products_path or PRODUCTS_CLEANED_PATH)

    with db.session_scope() as session:
        # 1. Seed Ingredients
        ing_name_to_id: dict[str, str] = {}
        for _, row in df_ing.iterrows():
            iid = str(row["ingredient_id"])
            iname = str(row["ingredient_name"])
            ing_name_to_id[iname.lower()] = iid
            existing = session.get(Ingredient, iid)
            if existing is None:
                session.add(Ingredient(
                    ingredient_id=iid,
                    ingredient_name=iname,
                    ingredient_category=str(row["ingredient_category"]),
                    potential_benefits=str(row["potential_benefits"]),
                    commonly_associated_concerns=str(row["commonly_associated_concerns"]),
                    relevant_skin_types=str(row["relevant_skin_types"]),
                    possible_irritation_risk=str(row["possible_irritation_risk"]),
                    compatibility_notes=str(row["compatibility_notes"]),
                    usage_considerations=str(row["usage_considerations"]),
                    evidence_source=str(row["evidence_source"]),
                ))

        # 2. Seed Concern Mapping
        for _, row in df_con.iterrows():
            cid = str(row["concern_id"])
            if session.get(ConcernMapping, cid) is None:
                session.add(ConcernMapping(
                    concern_id=cid,
                    concern_name=str(row["concern_name"]),
                    potentially_relevant_ingredients=str(row["potentially_relevant_ingredients"]),
                    relevant_product_categories=str(row["relevant_product_categories"]),
                    supporting_evidence=str(row["supporting_evidence"]),
                    caution_notes=str(row["caution_notes"]),
                    evidence_source=str(row["evidence_source"]),
                ))

        # 3. Seed Products & Junction Links
        session.flush()
        for _, row in df_prod.iterrows():
            pid = str(row["product_id"])
            if session.get(Product, pid) is None:
                session.add(Product(
                    product_id=pid,
                    product_name=str(row["product_name"]),
                    brand=str(row["brand"]),
                    category=str(row["category"]),
                    price_pkr=float(row["price_pkr"]),
                    product_size=str(row["product_size"]),
                    ingredients=str(row["ingredients"]),
                    key_ingredients=str(row["key_ingredients"]),
                    skin_types=str(row["skin_types"]),
                    skin_concerns=str(row["skin_concerns"]),
                    product_description=str(row["product_description"]),
                    usage_time=str(row["usage_time"]),
                    fragrance_free=str(row["fragrance_free"]),
                    availability_status=str(row["availability_status"]),
                    retailer=str(row["retailer"]),
                    product_url=str(row["product_url"]),
                    image_url=str(row["image_url"]),
                    source_url=str(row["source_url"]),
                    last_verified=str(row["last_verified"]),
                ))
                for ing_name in parse_multilabel(row["key_ingredients"], aliases=INGREDIENT_ALIASES):
                    iid = ing_name_to_id.get(ing_name.lower())
                    if iid:
                        session.add(ProductIngredient(product_id=pid, ingredient_id=iid))

    return db


if __name__ == "__main__":
    mgr = init_and_seed_database()
    with mgr.session_scope() as s:
        print(
            "Database seeded:",
            "products=", s.query(Product).count(),
            "ingredients=", s.query(Ingredient).count(),
            "links=", s.query(ProductIngredient).count(),
            "concerns=", s.query(ConcernMapping).count(),
        )
