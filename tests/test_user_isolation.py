"""User isolation, authorization, saved products, and account deletion tests."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from database.init_db import init_and_seed_database
from database.schema import Product
from src.authentication import AuthService
from src.user_service import UserService


def test_user_isolation_saved_products_assessments_and_deletion(tmp_path: Path) -> None:
    db = init_and_seed_database(database_url=f"sqlite:///{(tmp_path / 'iso.db').as_posix()}")
    auth = AuthService(db)
    svc = UserService(db)

    u1 = auth.register_user("user_one", "u1@example.com", "Password11")
    u2 = auth.register_user("user_two", "u2@example.com", "Password22")
    assert u1.user_id and u2.user_id

    # Grab two valid product IDs from seeded catalogue
    with db.session_scope() as session:
        pids = [p.product_id for p in session.query(Product).limit(2).all()]
    p1, p2 = pids[0], pids[1]

    # Anonymous access must fail for private user operations
    with pytest.raises(PermissionError):
        svc.list_saved_products(None)  # type: ignore[arg-type]

    # User 1 updates profile, saves product, and records an assessment
    svc.update_user_profile(u1.user_id, {"skin_type": "Oily", "skin_concerns": ["Acne / Pimples"], "budget_pkr": 3000})
    svc.save_product(u1.user_id, p1, notes="Morning cleanser")
    rec_df = pd.DataFrame([{"product_id": p1, "final_score": 0.8, "priority": "Essential", "recommendation_reason": "Match"}])
    a1_id = svc.record_assessment(
        user_id=u1.user_id,
        assessment_method="image_and_manual",
        raw_profile={"skin_type": "Oily", "skin_concerns": ["Acne / Pimples"], "budget_pkr": 3000},
        recommended_df=rec_df,
        image_analysis={"success": True, "predicted_observation": "Mild Visible Blemishes", "confidence": 0.65, "uncertainty_level": "Moderate", "user_confirmed_observation": "Confirmed"},
    )

    # User 2 saves a different product
    svc.save_product(u2.user_id, p2)

    # Verify strict user isolation
    u1_saved = svc.list_saved_products(u1.user_id)
    u2_saved = svc.list_saved_products(u2.user_id)
    assert list(u1_saved["product_id"]) == [p1]
    assert list(u2_saved["product_id"]) == [p2]

    # User 2 cannot remove User 1's saved product or read User 1's assessment
    assert svc.remove_saved_product(u2.user_id, p1) is False
    assert list(svc.list_saved_products(u1.user_id)["product_id"]) == [p1]
    assert svc.list_user_assessments(u2.user_id) == []
    with pytest.raises(PermissionError):
        svc.get_user_assessment_recommendations(u2.user_id, a1_id)

    # User 1 can delete their own account and cascade-clear private data
    assert svc.delete_user_account(u1.user_id) is True
    assert svc.get_account_summary(u1.user_id) is None
    # User 2 remains unaffected
    assert list(svc.list_saved_products(u2.user_id)["product_id"]) == [p2]
