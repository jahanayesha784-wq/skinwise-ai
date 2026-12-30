"""Central configuration settings for SkinWise AI.

Loads environment variables safely from `.env` (if present) and defines
project paths, supported assessment options, privacy defaults, and
configurable recommendation parameters.
"""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve project root directory (parent of `config/`)
BASE_DIR: Path = Path(__file__).resolve().parent.parent

# Load environment variables from .env if present
load_dotenv(BASE_DIR / ".env")


def _get_bool_env(var_name: str, default: bool = False) -> bool:
    """Parse a boolean environment variable safely."""
    raw_value = os.getenv(var_name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


# Environment & Runtime
ENVIRONMENT: str = os.getenv("SKINWISE_ENV", "development")
LOG_LEVEL: str = os.getenv("SKINWISE_LOG_LEVEL", "INFO")
SECRET_KEY: str = os.getenv("SKINWISE_SECRET_KEY", "dev-only-change-in-env")

# Privacy & Image Retention
# Uploaded facial images are processed in-memory by default and NOT stored on disk.
STORE_UPLOADED_IMAGES: bool = _get_bool_env("SKINWISE_STORE_UPLOADED_IMAGES", default=False)

# Directory Paths
DATA_DIR: Path = BASE_DIR / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
PROCESSED_DATA_DIR: Path = DATA_DIR / "processed"
MODELS_DIR: Path = BASE_DIR / "models"
RECOMMENDATION_MODELS_DIR: Path = MODELS_DIR / "recommendation"
CV_MODELS_DIR: Path = MODELS_DIR / "computer_vision"
ARTIFACTS_DIR: Path = MODELS_DIR / "artifacts"
ASSETS_DIR: Path = BASE_DIR / "assets"
DATABASE_DIR: Path = BASE_DIR / "database"

# Dataset File Paths
PRODUCTS_RAW_PATH: Path = RAW_DATA_DIR / "products_raw.csv"
INGREDIENTS_RAW_PATH: Path = RAW_DATA_DIR / "ingredients_raw.csv"
CONCERN_MAPPING_RAW_PATH: Path = RAW_DATA_DIR / "concern_mapping_raw.csv"

PRODUCTS_CLEANED_PATH: Path = PROCESSED_DATA_DIR / "products_cleaned.csv"
INGREDIENTS_CLEANED_PATH: Path = PROCESSED_DATA_DIR / "ingredients.csv"
CONCERN_MAPPING_CLEANED_PATH: Path = PROCESSED_DATA_DIR / "concern_mapping.csv"
SUITABILITY_EXAMPLES_PATH: Path = PROCESSED_DATA_DIR / "suitability_examples.csv"
PRICE_HISTORY_PATH: Path = PROCESSED_DATA_DIR / "price_history.csv"

# Database Path / URL (supports external PostgreSQL via SKINWISE_DATABASE_URL for cloud hosting)
_db_rel_path: str = os.getenv("SKINWISE_DB_PATH", "database/skinwise.db")
DATABASE_PATH: Path = (BASE_DIR / _db_rel_path).resolve()
DATABASE_URL: str = os.getenv("SKINWISE_DATABASE_URL", f"sqlite:///{DATABASE_PATH.as_posix()}")

# Image Validation Constraints
ALLOWED_IMAGE_EXTENSIONS: tuple[str, ...] = ("jpg", "jpeg", "png")
MAX_IMAGE_FILE_SIZE_MB: float = 5.0
MIN_IMAGE_WIDTH: int = 224
MIN_IMAGE_HEIGHT: int = 224
MAX_IMAGE_DIMENSION: int = 4096

# Supported Manual Assessment Options (Aligned with Part 4 Specification)
SUPPORTED_SKIN_TYPES: tuple[str, ...] = (
    "Oily",
    "Dry",
    "Combination",
    "Normal",
    "Sensitive",
    "Not sure",
)

SUPPORTED_CONCERNS: tuple[str, ...] = (
    "Acne / Pimples",
    "Excess Oil",
    "Blackheads",
    "Whiteheads",
    "Hyperpigmentation",
    "Dark Spots",
    "Uneven Skin Tone",
    "Acne Marks",
    "Dryness",
    "Dehydrated Appearance",
    "Redness",
    "Irritation",
    "Other / Not Sure",
)

SUPPORTED_PRODUCT_CATEGORIES: tuple[str, ...] = (
    "Cleanser",
    "Moisturizer",
    "Sunscreen",
    "Serum",
    "Treatment",
    "Toner",
    "Exfoliant",
    "Other",
)

BUDGET_MODES: tuple[str, ...] = (
    "Total skincare routine budget",
    "Total product purchase budget",
)

# Default Configurable Ranking Weights (must sum to 1.0)
# Note: Hard safety/sensitivity exclusions and budget caps always run BEFORE ranking.
DEFAULT_RANKING_WEIGHTS: dict[str, float] = {
    "concern_relevance": 0.30,
    "ingredient_relevance": 0.25,
    "skin_type_compatibility": 0.20,
    "content_similarity": 0.15,
    "preference_match": 0.10,
}
