# SkinWise AI — Software Testing & Verification Report

**Test Framework:** `pytest 8.4.2` (Python `3.11.9`, Windows 10 Pro)  
**Latest Full Suite Result:** `35 passed in 36.91s` (`0 failed`, `0 skipped`)

---

## 1. Test Suite Coverage Summary

| Test Module | Scope Covered | Tests | Status |
| :--- | :--- | :---: | :--- |
| [test_preprocessing.py](file:///C:/Users/HP/Desktop/skinwise%20ai/tests/test_preprocessing.py) | PKR price parsing, zero/negative price rejection, size normalization, multi-label alias/unknown handling, URL validation, non-facial exclusion, profile normalization | 7 | Passed |
| [test_image_validation.py](file:///C:/Users/HP/Desktop/skinwise%20ai/tests/test_image_validation.py) | Empty upload, unsupported extension, corrupted stream, low resolution, oversized file, dark/blur warnings, no-face & multiple-face rejection, valid face crop & CHW tensor preprocessing | 8 | Passed |
| [test_recommendations.py](file:///C:/Users/HP/Desktop/skinwise%20ai/tests/test_recommendations.py) | All 4 Part 17 scenarios, allergy exclusions overriding similarity, fragrance-free exclusions, single-concern concise selection, Product Explorer filtering & KNN retrieval, AM/PM routine ordering & active-stacking guard | 9 | Passed |
| [test_budget.py](file:///C:/Users/HP/Desktop/skinwise%20ai/tests/test_budget.py) | Impossible PKR budget handling, Total Skincare Routine Budget cap, Total Product Purchase Budget cap | 3 | Passed |
| [test_database.py](file:///C:/Users/HP/Desktop/skinwise%20ai/tests/test_database.py) | Normalized 10-table SQLAlchemy creation, foreign keys, idempotent seeding (`145` products, `19` ingredients, `13` concerns) | 1 | Passed |
| [test_authentication.py](file:///C:/Users/HP/Desktop/skinwise%20ai/tests/test_authentication.py) | `bcrypt` registration/login (`$2b$` prefix, no plain-text storage), duplicate username/email rejection, invalid/weak password handling, password update | 3 | Passed |
| [test_user_isolation.py](file:///C:/Users/HP/Desktop/skinwise%20ai/tests/test_user_isolation.py) | Anonymous block on private endpoints, strict User A vs User B isolation for saved products & assessments, cascading account deletion | 1 | Passed |
| [test_ui_integration.py](file:///C:/Users/HP/Desktop/skinwise%20ai/tests/test_ui_integration.py) | Live Streamlit `AppTest` end-to-end journey (`Welcome → Assessment Method → Manual Form → Skin Report → Recommendations → Routine → Product Explorer → Login`) + Image Assessment consent default (`False`) & Saved Products guest guard | 3 | Passed |

---

## 2. Bugs Found and Fixed During Testing
1. **Non-Facial Lip & Pillow Mist Leakage (`PRD-0010`, `PRD-0014`, `PRD-0129`):** Detected during Scenario 4 recommendation evaluation; fixed in `NON_FACIAL_TITLE_PATTERN` (`src/data_processing.py`) and re-synced across preprocessing, features, and SQLite.
2. **Toner Category Mismatch (`PRD-0104` `Repairing Toner`):** Fixed `normalize_category()` priority in `src/data_processing.py` so explicit title keywords (`toner`, `sunscreen`, `cleanser`, etc.) take precedence over raw URL-inferred categories.
3. **Barrier-First Routine Priority:** Updated `_select_concise_bundle` in `src/recommendation_engine.py` so Dryness/Redness/Irritation profiles prioritize Moisturizers before optional Treatments under tight budgets.
4. **Rerun Widget Lifecycle:** Switched page-navigation buttons in `components/navigation.py` and `pages/` to clean `on_click=set_page` callbacks so Streamlit reruns cleanly without stale widget trees.
