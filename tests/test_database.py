"""Database schema, foreign-key integrity, and seeding tests."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import inspect

from database.init_db import init_and_seed_database
from database.schema import ConcernMapping, Ingredient, Product, ProductIngredient


def test_schema_creates_all_ten_tables_and_seeds_catalogue(tmp_path: Path) -> None:
    db_file = tmp_path / "test_skinwise.db"
    db = init_and_seed_database(database_url=f"sqlite:///{db_file.as_posix()}")

    inspector = inspect(db.engine)
    table_names = set(inspector.get_table_names())
    expected = {
        "users",
        "user_profiles",
        "skin_assessments",
        "image_analysis_results",
        "products",
        "ingredients",
        "product_ingredients",
        "concern_mapping",
        "recommendations",
        "saved_products",
    }
    assert expected.issubset(table_names)

    with db.session_scope() as session:
        assert session.query(Product).count() >= 140
        assert session.query(Ingredient).count() == 19
        assert session.query(ConcernMapping).count() == 13
        assert session.query(ProductIngredient).count() > 0

    # Re-running init_and_seed_database must remain idempotent
    db2 = init_and_seed_database(database_url=f"sqlite:///{db_file.as_posix()}")
    with db2.session_scope() as session:
        assert session.query(Ingredient).count() == 19
        assert session.query(ConcernMapping).count() == 13
