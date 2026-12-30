"""User-isolated persistence service for profiles, assessments, and saved products."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd
from sqlalchemy import select

from database.schema import (
    ImageAnalysisResult,
    Product,
    Recommendation,
    SavedProduct,
    SkinAssessment,
    User,
    UserProfile,
)
from src.data_processing import normalize_user_profile
from src.database import DatabaseManager


class UserService:
    """Provides strictly user-scoped read/write operations on private user data."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self.db = db_manager

    @staticmethod
    def _require_authenticated_user(user_id: int | None) -> int:
        if user_id is None or int(user_id) <= 0:
            raise PermissionError("Authentication is required to access private user data.")
        return int(user_id)

    def get_account_summary(self, user_id: int) -> dict[str, Any] | None:
        uid = self._require_authenticated_user(user_id)
        with self.db.session_scope() as session:
            user = session.get(User, uid)
            if user is None:
                return None
            return {
                "user_id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name,
                "created_at": user.created_at.isoformat(),
            }

    def get_user_profile(self, user_id: int) -> dict[str, Any]:
        uid = self._require_authenticated_user(user_id)
        with self.db.session_scope() as session:
            prof = session.scalar(select(UserProfile).where(UserProfile.user_id == uid))
            if prof is None:
                prof = UserProfile(user_id=uid)
                session.add(prof)
                session.flush()
            return {
                "skin_type": prof.skin_type,
                "skin_concerns": json.loads(prof.concerns_json),
                "budget_pkr": prof.budget_pkr,
                "budget_mode": prof.budget_mode,
                "fragrance_free_only": prof.fragrance_free_only,
                "preferred_brands": json.loads(prof.preferred_brands_json),
                "preferred_ingredients": json.loads(prof.preferred_ingredients_json),
                "avoided_ingredients": json.loads(prof.avoided_ingredients_json),
                "allergies": json.loads(prof.allergies_json),
            }

    def update_user_profile(self, user_id: int, raw_profile: dict[str, Any], full_name: str | None = None) -> dict[str, Any]:
        uid = self._require_authenticated_user(user_id)
        norm = normalize_user_profile(raw_profile)
        with self.db.session_scope() as session:
            if full_name is not None:
                user = session.get(User, uid)
                if user is not None:
                    user.full_name = full_name.strip()[:120]
            prof = session.scalar(select(UserProfile).where(UserProfile.user_id == uid))
            if prof is None:
                prof = UserProfile(user_id=uid)
                session.add(prof)
            prof.skin_type = norm["skin_type"]
            prof.concerns_json = json.dumps(norm["skin_concerns"])
            prof.budget_pkr = norm["budget_pkr"]
            prof.budget_mode = norm["budget_mode"]
            prof.fragrance_free_only = bool(norm["fragrance_free_only"])
            prof.preferred_brands_json = json.dumps(norm["preferred_brands"])
            prof.preferred_ingredients_json = json.dumps(norm["preferred_ingredients"])
            prof.avoided_ingredients_json = json.dumps(norm["avoided_ingredients"])
            prof.allergies_json = json.dumps(norm["allergies"])
        return norm

    def save_product(self, user_id: int, product_id: str, notes: str = "") -> bool:
        uid = self._require_authenticated_user(user_id)
        with self.db.session_scope() as session:
            if session.get(Product, product_id) is None:
                raise ValueError(f"Unknown product_id: {product_id}")
            existing = session.scalar(
                select(SavedProduct).where(
                    SavedProduct.user_id == uid,
                    SavedProduct.product_id == product_id,
                )
            )
            if existing is not None:
                if notes:
                    existing.notes = notes.strip()[:500]
                return False
            session.add(SavedProduct(user_id=uid, product_id=product_id, notes=notes.strip()[:500]))
            return True

    def remove_saved_product(self, user_id: int, product_id: str) -> bool:
        uid = self._require_authenticated_user(user_id)
        with self.db.session_scope() as session:
            row = session.scalar(
                select(SavedProduct).where(
                    SavedProduct.user_id == uid,
                    SavedProduct.product_id == product_id,
                )
            )
            if row is None:
                return False
            session.delete(row)
            return True

    def list_saved_products(self, user_id: int) -> pd.DataFrame:
        uid = self._require_authenticated_user(user_id)
        with self.db.session_scope() as session:
            stmt = (
                select(SavedProduct, Product)
                .join(Product, SavedProduct.product_id == Product.product_id)
                .where(SavedProduct.user_id == uid)
                .order_by(SavedProduct.created_at.desc())
            )
            rows = []
            for saved, prod in session.execute(stmt).all():
                rows.append({
                    "product_id": prod.product_id,
                    "product_name": prod.product_name,
                    "brand": prod.brand,
                    "category": prod.category,
                    "price_pkr": prod.price_pkr,
                    "product_size": prod.product_size,
                    "key_ingredients": prod.key_ingredients,
                    "skin_types": prod.skin_types,
                    "skin_concerns": prod.skin_concerns,
                    "fragrance_free": prod.fragrance_free,
                    "availability_status": prod.availability_status,
                    "retailer": prod.retailer,
                    "product_url": prod.product_url,
                    "image_url": prod.image_url,
                    "last_verified": prod.last_verified,
                    "saved_notes": saved.notes,
                    "saved_at": saved.created_at.isoformat(),
                })
            return pd.DataFrame(rows)

    def record_assessment(
        self,
        user_id: int | None,
        assessment_method: str,
        raw_profile: dict[str, Any],
        recommended_df: pd.DataFrame | None = None,
        image_analysis: dict[str, Any] | None = None,
    ) -> int:
        """Persist assessment metadata, recommendations, and non-image CV summary."""
        norm = normalize_user_profile(raw_profile)
        with self.db.session_scope() as session:
            assessment = SkinAssessment(
                user_id=user_id,
                assessment_method=assessment_method,
                skin_type=norm["skin_type"],
                concerns_json=json.dumps(norm["skin_concerns"]),
                budget_pkr=norm["budget_pkr"],
                budget_mode=norm["budget_mode"],
                preferences_json=json.dumps({
                    "fragrance_free_only": norm["fragrance_free_only"],
                    "preferred_brands": norm["preferred_brands"],
                    "preferred_ingredients": norm["preferred_ingredients"],
                    "avoided_ingredients": norm["avoided_ingredients"],
                    "allergies": norm["allergies"],
                }),
            )
            session.add(assessment)
            session.flush()

            if image_analysis and image_analysis.get("success"):
                session.add(ImageAnalysisResult(
                    user_id=user_id,
                    assessment_id=assessment.id,
                    predicted_observation=str(image_analysis.get("predicted_observation", "Unknown")),
                    confidence=float(image_analysis.get("confidence", 0.0)),
                    uncertainty_level=str(image_analysis.get("uncertainty_level", "")),
                    class_probabilities_json=json.dumps(image_analysis.get("class_probabilities", {})),
                    user_confirmed_observation=str(image_analysis.get("user_confirmed_observation", "Pending")),
                    consent_given=bool(image_analysis.get("consent_given", True)),
                    image_stored=False,
                ))

            if recommended_df is not None and not recommended_df.empty:
                for rank_idx, (_, rec) in enumerate(recommended_df.iterrows(), start=1):
                    pid = str(rec["product_id"])
                    if session.get(Product, pid) is not None:
                        session.add(Recommendation(
                            user_id=user_id,
                            assessment_id=assessment.id,
                            product_id=pid,
                            rank_position=rank_idx,
                            final_score=float(rec.get("final_score", 0.0)),
                            priority=str(rec.get("priority", "Supporting")),
                            recommendation_reason=str(rec.get("recommendation_reason", "")),
                        ))
            return int(assessment.id)

    def list_user_assessments(self, user_id: int) -> list[dict[str, Any]]:
        uid = self._require_authenticated_user(user_id)
        with self.db.session_scope() as session:
            items = session.scalars(
                select(SkinAssessment)
                .where(SkinAssessment.user_id == uid)
                .order_by(SkinAssessment.created_at.desc())
            ).all()
            out: list[dict[str, Any]] = []
            for a in items:
                out.append({
                    "assessment_id": a.id,
                    "assessment_method": a.assessment_method,
                    "skin_type": a.skin_type,
                    "concerns": json.loads(a.concerns_json),
                    "budget_pkr": a.budget_pkr,
                    "budget_mode": a.budget_mode,
                    "created_at": a.created_at.isoformat(),
                    "recommendation_count": len(a.recommendations),
                })
            return out

    def get_user_assessment_recommendations(self, user_id: int, assessment_id: int) -> pd.DataFrame:
        uid = self._require_authenticated_user(user_id)
        with self.db.session_scope() as session:
            assessment = session.scalar(
                select(SkinAssessment).where(
                    SkinAssessment.id == assessment_id,
                    SkinAssessment.user_id == uid,
                )
            )
            if assessment is None:
                raise PermissionError("Assessment not found or access denied.")
            stmt = (
                select(Recommendation, Product)
                .join(Product, Recommendation.product_id == Product.product_id)
                .where(Recommendation.assessment_id == assessment_id)
                .order_by(Recommendation.rank_position.asc())
            )
            rows = []
            for rec, prod in session.execute(stmt).all():
                rows.append({
                    "rank_position": rec.rank_position,
                    "product_id": prod.product_id,
                    "product_name": prod.product_name,
                    "brand": prod.brand,
                    "category": prod.category,
                    "price_pkr": prod.price_pkr,
                    "priority": rec.priority,
                    "final_score": rec.final_score,
                    "recommendation_reason": rec.recommendation_reason,
                    "product_url": prod.product_url,
                })
            return pd.DataFrame(rows)

    def delete_user_account(self, user_id: int) -> bool:
        """Delete the user and cascade-delete all their private records."""
        uid = self._require_authenticated_user(user_id)
        with self.db.session_scope() as session:
            user = session.get(User, uid)
            if user is None:
                return False
            session.delete(user)
            return True
