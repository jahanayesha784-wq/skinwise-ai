# SkinWise AI — System Architecture & Deployment Guide

## 1. Layered Modular Architecture

SkinWise AI strictly separates user interface, business logic, machine learning/computer vision models, and relational persistence:

1. **Presentation Layer (`app.py`, `pages/`, `components/`, `assets/`, `.streamlit/config.toml`):**
   - `app.py` initializes database/ML/CV resources once via `@st.cache_resource` and dispatches between 10 modular pages (`welcome`, `assessment_method`, `image_assessment`, `manual_assessment`, `skin_analysis`, `recommendations`, `routine`, `product_explorer`, `saved_products`, `account_settings`).
   - Reusable components (`product_card.py`, `comparison.py`, `image_upload.py`, `assessment_form.py`, `navigation.py`, `styling.py`) hold zero recommendation or SQL logic.
2. **Domain & ML/CV Layer (`src/`):**
   - **Preprocessing & Feature Engineering:** `src/data_processing.py` & `src/feature_engineering.py` guarantee identical normalization and TF-IDF vectorization during training and inference.
   - **Computer Vision:** `src/image_quality.py`, `src/image_preprocessing.py`, and `src/skin_image_analyzer.py` validate facial images purely in memory (`jpg`/`jpeg`/`png`, size, dimensions, lighting, blur, OpenCV Haar-cascade face count) and run CPU inference using `MobileNetV2` (`8.72 MB`).
   - **Recommendation & Routine:** `src/ingredient_analyzer.py`, `src/product_catalogue.py`, `src/ranking.py`, `src/recommendation_engine.py`, and `src/routine_generator.py` enforce hard allergy/fragrance/budget exclusions before transparent weighted ranking and safe AM/PM ordering.
3. **Persistence & Security Layer (`database/`, `src/database.py`, `src/authentication.py`, `src/user_service.py`):**
   - 10 normalized SQLAlchemy tables (`users`, `user_profiles`, `skin_assessments`, `image_analysis_results`, `products`, `ingredients`, `product_ingredients`, `concern_mapping`, `recommendations`, `saved_products`).
   - Passwords salted and hashed via `bcrypt`; strict `user_id` ownership checks isolate every private query.

---

## 2. Deployment Architecture & Hosting Considerations

### Footprint (Verified)
- `models/computer_vision/acne_observer.pt`: `8.721 MB`
- `models/recommendation/*`: `< 0.30 MB` combined
- CPU-only inference (`torch 2.6.0+cpu`): runs comfortably within Streamlit Community Cloud's `1 GB` RAM budget with zero GPU requirement.

### Database Persistence Warning for Cloud Hosting
- **Local Development:** SQLite (`database/skinwise.db`) works seamlessly and seeds `145` products, `19` ingredients, and `13` concern mappings idempotently on startup.
- **Ephemeral Cloud Filesystems (e.g., Streamlit Community Cloud):** Local SQLite files on Streamlit Community Cloud reset whenever a container sleeps or redeploys. For persistent user accounts and saved products in production, configure an external managed PostgreSQL database (such as Supabase or Neon) via the `SKINWISE_DATABASE_URL` environment variable / Streamlit Secrets (`psycopg2-binary` added if using Postgres).

### Uploaded Image Privacy in Deployment
- Uploaded facial images are processed strictly in RAM (`BytesIO` → NumPy array) and cleared via `clear_uploaded_image_state()` after confirmation. No facial images are written to disk or stored in the database (`image_stored = False`).
