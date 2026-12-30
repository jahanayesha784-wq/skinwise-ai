"""Normalized SQLAlchemy ORM schema for SkinWise AI (10 tables)."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Declarative base for all SkinWise AI database models."""


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    profile: Mapped["UserProfile | None"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    assessments: Mapped[list["SkinAssessment"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    saved_products: Mapped[list["SavedProduct"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    skin_type: Mapped[str] = mapped_column(String(40), nullable=False, default="Not sure")
    concerns_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    budget_pkr: Mapped[float | None] = mapped_column(Float, nullable=True)
    budget_mode: Mapped[str] = mapped_column(String(60), nullable=False, default="Total skincare routine budget")
    fragrance_free_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    preferred_brands_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    preferred_ingredients_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    avoided_ingredients_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    allergies_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    user: Mapped["User"] = relationship(back_populates="profile")


class SkinAssessment(Base):
    __tablename__ = "skin_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    assessment_method: Mapped[str] = mapped_column(String(40), nullable=False, default="manual")
    skin_type: Mapped[str] = mapped_column(String(40), nullable=False, default="Not sure")
    concerns_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    budget_pkr: Mapped[float | None] = mapped_column(Float, nullable=True)
    budget_mode: Mapped[str] = mapped_column(String(60), nullable=False, default="Total skincare routine budget")
    preferences_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)

    user: Mapped["User | None"] = relationship(back_populates="assessments")
    image_results: Mapped[list["ImageAnalysisResult"]] = relationship(back_populates="assessment", cascade="all, delete-orphan")
    recommendations: Mapped[list["Recommendation"]] = relationship(back_populates="assessment", cascade="all, delete-orphan")


class ImageAnalysisResult(Base):
    __tablename__ = "image_analysis_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    assessment_id: Mapped[int | None] = mapped_column(ForeignKey("skin_assessments.id", ondelete="CASCADE"), nullable=True, index=True)
    predicted_observation: Mapped[str] = mapped_column(String(80), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    uncertainty_level: Mapped[str] = mapped_column(String(120), nullable=False)
    class_probabilities_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    user_confirmed_observation: Mapped[str] = mapped_column(String(120), nullable=False, default="Pending")
    consent_given: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    image_stored: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    assessment: Mapped["SkinAssessment | None"] = relationship(back_populates="image_results")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price_pkr > 0", name="ck_products_positive_price"),
        Index("ix_products_brand_category", "brand", "category"),
    )

    product_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    brand: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    price_pkr: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    product_size: Mapped[str] = mapped_column(String(40), nullable=False, default="unknown")
    ingredients: Mapped[str] = mapped_column(Text, nullable=False, default="unknown")
    key_ingredients: Mapped[str] = mapped_column(Text, nullable=False, default="unknown")
    skin_types: Mapped[str] = mapped_column(String(255), nullable=False, default="unknown")
    skin_concerns: Mapped[str] = mapped_column(Text, nullable=False, default="unknown")
    product_description: Mapped[Text] = mapped_column(Text, nullable=False, default="unknown")
    usage_time: Mapped[str] = mapped_column(String(30), nullable=False, default="unknown")
    fragrance_free: Mapped[str] = mapped_column(String(20), nullable=False, default="unknown")
    availability_status: Mapped[str] = mapped_column(String(30), nullable=False, default="unknown")
    retailer: Mapped[str] = mapped_column(String(120), nullable=False)
    product_url: Mapped[str] = mapped_column(Text, nullable=False)
    image_url: Mapped[str] = mapped_column(Text, nullable=False, default="unknown")
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    last_verified: Mapped[str] = mapped_column(String(30), nullable=False)

    ingredient_links: Mapped[list["ProductIngredient"]] = relationship(back_populates="product", cascade="all, delete-orphan")


class Ingredient(Base):
    __tablename__ = "ingredients"

    ingredient_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    ingredient_name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    ingredient_category: Mapped[str] = mapped_column(String(120), nullable=False)
    potential_benefits: Mapped[str] = mapped_column(Text, nullable=False)
    commonly_associated_concerns: Mapped[str] = mapped_column(Text, nullable=False)
    relevant_skin_types: Mapped[str] = mapped_column(String(255), nullable=False)
    possible_irritation_risk: Mapped[str] = mapped_column(Text, nullable=False)
    compatibility_notes: Mapped[str] = mapped_column(Text, nullable=False)
    usage_considerations: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_source: Mapped[str] = mapped_column(Text, nullable=False)

    product_links: Mapped[list["ProductIngredient"]] = relationship(back_populates="ingredient", cascade="all, delete-orphan")


class ProductIngredient(Base):
    __tablename__ = "product_ingredients"
    __table_args__ = (UniqueConstraint("product_id", "ingredient_id", name="uq_product_ingredient"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.product_id", ondelete="CASCADE"), nullable=False, index=True)
    ingredient_id: Mapped[str] = mapped_column(ForeignKey("ingredients.ingredient_id", ondelete="CASCADE"), nullable=False, index=True)

    product: Mapped["Product"] = relationship(back_populates="ingredient_links")
    ingredient: Mapped["Ingredient"] = relationship(back_populates="product_links")


class ConcernMapping(Base):
    __tablename__ = "concern_mapping"

    concern_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    concern_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    potentially_relevant_ingredients: Mapped[str] = mapped_column(Text, nullable=False)
    relevant_product_categories: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_evidence: Mapped[str] = mapped_column(Text, nullable=False)
    caution_notes: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_source: Mapped[str] = mapped_column(Text, nullable=False)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("skin_assessments.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.product_id", ondelete="CASCADE"), nullable=False, index=True)
    rank_position: Mapped[int] = mapped_column(Integer, nullable=False)
    final_score: Mapped[float] = mapped_column(Float, nullable=False)
    priority: Mapped[str] = mapped_column(String(50), nullable=False)
    recommendation_reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    assessment: Mapped["SkinAssessment"] = relationship(back_populates="recommendations")


class SavedProduct(Base):
    __tablename__ = "saved_products"
    __table_args__ = (UniqueConstraint("user_id", "product_id", name="uq_user_saved_product"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.product_id", ondelete="CASCADE"), nullable=False, index=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    user: Mapped["User"] = relationship(back_populates="saved_products")
