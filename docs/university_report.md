# SkinWise AI: An AI-Powered Skin Analysis and Personalized Skincare Recommendation System

**BS Data Science — Final Project Report**  
**Date:** December 2026

---

## 1. Abstract
Consumers in Pakistan face fragmented skincare product information, aggressive marketing claims, and difficulty matching active ingredients to their skin concerns within realistic Pakistani Rupee (PKR) budgets. **SkinWise AI** is an end-to-end Data Science, Computer Vision, Machine Learning, and Streamlit decision-support system built around verified Pakistani skincare products (`145` cleaned facial items across `9` official brand stores), an evidence-informed knowledge base (`19` ingredients, `13` concern mappings), an evaluated facial blemish-observation Convolutional Neural Network (`MobileNetV2` trained on deduplicated `ACNE04`), a safety-first content-based recommendation engine (`TF-IDF + Cosine Similarity` combined with hard allergy and budget constraints), a conflict-aware AM/PM routine generator, and a normalized 10-table SQLite/SQLAlchemy database with `bcrypt` authentication. Across automated testing, all `35` unit and end-to-end UI integration tests pass without fabricated labels or clinical overclaims.

---

## 2. Introduction
Selecting safe, effective skincare requires connecting three distinct domains: (1) visible skin observations and user-reported characteristics, (2) dermatological evidence linking active ingredients to specific concerns and irritation risks, and (3) real-world product formulations, availability, and pricing. Generic e-commerce filters lack ingredient conflict protection, while unverified AI skin apps frequently make unsupported diagnostic claims. SkinWise AI addresses this gap as a transparent, non-diagnostic decision-support system tailored for Pakistani consumers.

---

## 3. Problem Statement
1. Pakistani skincare shoppers lack a unified, evidence-informed tool that maps concerns and skin types to locally available products within PKR budgets.
2. Pure text-similarity recommenders fail to enforce hard exclusions for confirmed ingredient allergies, fragrance sensitivities, and stock availability.
3. Many consumer skincare apps present Computer Vision predictions as medical diagnoses or fabricate product prices, ingredients, and suitability labels.

---

## 4. Objectives
- Collect and clean a genuine Pakistani facial skincare catalogue with verified PKR prices, official URLs, and verification dates.
- Construct an authoritative ingredient knowledge base and concern mapping grounded in AAD, DermNet NZ, and PubMed/NCBI literature.
- Evaluate an honest, leakage-free Computer Vision pipeline on a legally usable facial skin dataset with explicit scope boundaries and mandatory user confirmation.
- Build and compare ML retrieval/clustering/regression methods, keeping only empirically justified models in production.
- Implement a safety-first recommendation engine, AM/PM routine builder, normalized database, secure authentication, and a polished Streamlit frontend.

---

## 5. Scope
- **Included:** Public landing & guest-accessible assessment (`Image` and `Manual`), non-diagnostic visible acne-like blemish observation, unified skin profile reconciliation, transparent ingredient & product recommendations in PKR, AM/PM routine ordering, searchable Product Explorer with 4-product comparison, and optional private Saved Products & Profile Management.
- **Explicitly Excluded:** Medical diagnosis (e.g., acne, eczema, rosacea), in-app checkout/payment simulation, fabricated suitability ratings, and long-term storage of user facial photos.

---

## 6. Literature Review
Dermatological literature (American Academy of Dermatology, DermNet NZ, PubMed/NCBI) establishes that targeted topical actives—such as Salicylic Acid (comedolytic BHA), Niacinamide (barrier lipid support and sebum regulation), Azelaic Acid (anti-inflammatory and tyrosinase modulation), Alpha Arbutin and Tranexamic Acid (hyperpigmentation), and Ceramides/Panthenol/Glycerin (barrier repair)—address distinct mechanisms while carrying interaction risks when strong keratolytics or retinoids are stacked simultaneously. In Computer Vision, Wu et al. (ICCV 2019) introduced `ACNE04` for facial acne grading on the Hayashi scale, while audits of medical datasets such as `Fitzpatrick17k` emphasize the necessity of duplicate checking and honest demographic/scope reporting.

---

## 7. Dataset Sources
1. **Dataset A — Pakistani Product Catalogue:** Collected directly from `9` official brand stores (`Jenpharm`, `AccuFix Cosmetics`, `Vince Care`, `Trego`, `Conatural`, `Organic Traveller`, `Nirvana Botanics`, `Primary Skin`, `ItsRawSkin`) verified on `2026-12-11` (`data/raw/products_raw.csv`, `data/processed/products_cleaned.csv`).
2. **Dataset B — Ingredient Knowledge Base:** `19` curated skincare ingredients (`data/processed/ingredients.csv`) grounded in AAD, DermNet NZ, and PubMed/NCBI.
3. **Dataset C — Concern Mapping:** `13` mappings (`data/processed/concern_mapping.csv`) covering every supported UI concern.
4. **Datasets D & E — Integrity Decision:** No genuine human-reviewed suitability dataset (D) or multi-date historical price series (E) existed; neither was fabricated.
5. **Computer Vision Dataset (`ACNE04`):** `ManuelHettich/acne04` (watermark-cleaned academic mirror of `xpwu95/LDL`), selected over `SCIN`/`Fitzpatrick17k` (medical lesion close-ups) and `CC-BY-NC-ND` commercial previews.

---

## 8. Data Collection
Using `notebooks/01_data_collection.ipynb`, public `sitemap.xml` product feeds were checked after verifying `robots.txt` allowed `/products/`. Polite pooled HTTP requests extracted `161` candidate facial product records (`19` schema attributes) without inventing missing sizes (`80` unknown), missing full INCI lists (`78` unknown), or fragrance status (`143` unknown).

---

## 9. Exploratory Data Analysis (EDA)
Executed in `notebooks/02_exploratory_data_analysis.ipynb` (`161` raw records):
- **Duplicates:** `0` exact duplicate URLs or `(brand, product_name)` pairs.
- **Raw Anomalies Discovered:** One zero-price promotional item (`PRD-0027`, `PKR 0.0`), lip-care items (`Lip Glaze`, lip balms/scrubs/treatments), body/hand creams (`Dermive Urea`, `Hands & Feet Repair`), and one multi-item kit (`Skin Barrier Essentials`).
- **Price & Size Relationship:** Raw median price was `PKR 1,344.00` (Tukey upper fence `PKR 2,669.00`). Across `67` ml-labeled items, Pearson correlation between bottle volume (`ml`) and PKR price was `-0.402`, reflecting concentrated higher-priced serums (`15–30 ml`) versus larger lower-priced cleansers (`100–150 ml`).

---

## 10. Preprocessing
Implemented identically for training and inference in `src/data_processing.py` (`notebooks/03_data_preprocessing.ipynb`):
- Normalized PKR strings (`"1,400"` → `1400.0`) and rejected `<= 0` prices.
- Standardized sizes (`30ml` → `30 ml`, `40gm` → `40 g`) while preserving `"unknown"` tokens cleanly (`parse_multilabel("unknown") == []`).
- Fixed title-based category mismatches (`PRD-0104` `Repairing Toner` → `Toner`; `Dermive Moisturizing Wash` → `Cleanser`) and excluded `16` non-facial/bundle/zero-price rows, yielding **`145` cleaned facial skincare products** (`min = PKR 399.00`, `median = PKR 1,400.00`, `mean = PKR 1,435.41`, `max = PKR 3,654.00`).

---

## 11. Feature Engineering
`ProductFeaturePipeline` (`src/feature_engineering.py`, `notebooks/04_feature_engineering.ipynb`) constructs:
- **`1,200`-dim TF-IDF matrix** (`ngram_range=(1, 2)`, `min_df=2`, `sublinear_tf=True`, `"unknown"` excluded from documents).
- **`58`-dim structured matrix** (`5` skin types, `12` concerns, `18` active ingredients via `MultiLabelBinarizer`; `OneHotEncoder` on category/brand/fragrance; `StandardScaler` on `log1p(price_pkr)`, `size_filled`, and `size_known`).
- Consistent query projection via `transform_query(user_profile, relevant_ingredients)`.

---

## 12. Computer Vision
Executed in `notebooks/06_computer_vision_experiments.ipynb`:
- **Leakage Prevention:** From `394` raw `ACNE04` images, MD5 deduplication removed exact duplicates and `1` cross-class conflicting hash (`levle1_20.jpg` == `levle2_151.jpg`), leaving **`389` unambiguous images**. Perceptual `dHash` (`<= 2` bits) formed `381` groups for `StratifiedGroupKFold` splitting: **Train `257` / Val `66` / Test `66`**.
- **Formulation:** 3 non-diagnostic visible blemish classes (`Minimal / Clear`, `Mild Visible Blemishes`, `Moderate-to-Severe Visible Blemishes`) trained on CPU (`torch 2.6.0+cpu`) with class-weighted `CrossEntropyLoss` and erythema-preserving augmentations.
- **Validation Selection:** `MobileNetV2` (`Val Macro-F1 = 0.6668`) was selected over `ResNet18` (`Val Macro-F1 = 0.6263`) and exported (`8.721 MB` at `models/computer_vision/acne_observer.pt`).
- **Quality & Inference:** `src/image_quality.py` validates format, size (`<= 5 MB`), resolution (`224–4096 px`), lighting, Laplacian sharpness, and OpenCV Haar-cascade face count purely in memory.

---

## 13. Machine Learning
Evaluated in `notebooks/05_product_recommendation_models.ipynb` and `notebooks/07_model_evaluation.ipynb`:
- **TF-IDF + Cosine Similarity:** `100%` top-5 agreement with Cosine KNN; strong domain alignment across test personas.
- **KNN (`NearestNeighbors`):** TF-IDF Cosine KNN achieved `0.6166` same-category Precision@5 vs. `0.5503` for structured features; retained for Product Explorer alternatives.
- **K-Means (`k=2..10`):** Best `k=4` achieved Silhouette `0.0678`—too weak for runtime use (excluded).
- **Logistic Regression:** Not trained because Dataset D has zero genuine human-reviewed labels.
- **Ridge Price Regression (5-fold CV):** `MAE = PKR 298.76`, `RMSE = PKR 459.04`, `R² = 0.2736`—excluded in favor of verified actual PKR prices.

---

## 14. Recommendation Algorithm
`RecommendationEngine` (`src/recommendation_engine.py`) executes:
1. Normalize profile (`normalize_user_profile`).
2. Retrieve evidence-informed ingredients & categories (`IngredientAnalyzer`).
3. Exclude `Out of Stock` items and apply **hard safety exclusions** for allergies, avoided ingredients, and fragrance preference (overriding similarity).
4. Filter candidates by PKR budget (`Total skincare routine budget` vs. `Total product purchase budget`).
5. Compute transparent weighted scores (`concern=0.30`, `ingredient=0.25`, `skin_type=0.20`, `tfidf_cosine=0.15`, `preference=0.10`).
6. Assemble a concise (`<= 4` items) routine-aware bundle with barrier-first priority for dryness/redness profiles and pass outputs to `generate_personalized_routine()` (`src/routine_generator.py`).

---

## 15. System Architecture

### System Architecture Diagram
```mermaid
flowchart TD
    UI["Streamlit Frontend (app.py, 10 Pages, Components)"] --> Nav["Session State & Navigation"]
    UI --> CV["CV Pipeline (image_quality, image_preprocessing, MobileNetV2)"]
    UI --> Rec["Recommendation & Routine Engine (IngredientAnalyzer, Ranking, RoutineGenerator)"]
    UI --> Auth["Auth & User Service (bcrypt, User Isolation)"]
    Rec --> FE["Feature Pipeline (TF-IDF 1,200 + Structured 58)"]
    Rec --> Cat["Verified Datasets (145 Products, 19 Ingredients, 13 Concerns)"]
    Auth --> DB["SQLAlchemy ORM (10 Normalized Tables - SQLite / PostgreSQL)"]
    Cat --> DB
```

### Data Flow Diagram
```mermaid
flowchart LR
    U["User Input (Photo and/or Questionnaire)"] --> V["Validation & Preprocessing"]
    V -->|"Optional Image"| CNN["MobileNetV2 Blemish Observation"]
    CNN --> Conf["User Confirmation / Override"]
    Conf --> UP["Unified Skin Profile"]
    V -->|"Manual Inputs"| UP
    UP --> Safety["Hard Allergy, Fragrance & Budget Filters"]
    Safety --> Score["TF-IDF Similarity + Weighted Ranking"]
    Score --> Out["Skin Report, Product Cards & AM/PM Routine"]
```

### Model Workflow Diagram
```mermaid
flowchart TD
    Raw["ACNE04 (394 images)"] --> Dedup["MD5 + dHash Deduplication (389 unique)"]
    Dedup --> Split["StratifiedGroupKFold (Train 257 / Val 66 / Test 66)"]
    Split --> Train["Transfer Learning (MobileNetV2 vs ResNet18)"]
    Train --> Eval["Val Macro-F1 Selection + Test Metrics & ECE"]
    Eval --> Save["acne_observer.pt (8.72 MB) -> SkinImageAnalyzer"]
```

---

## 16. Database Design
Ten normalized SQLAlchemy tables (`database/schema.py`) with `PRAGMA foreign_keys=ON` and cascading deletes:

```mermaid
erDiagram
    users ||--|| user_profiles : has
    users ||--o{ skin_assessments : submits
    users ||--o{ saved_products : bookmarks
    skin_assessments ||--o{ image_analysis_results : logs_metadata
    skin_assessments ||--o{ recommendations : generates
    products ||--o{ recommendations : recommended_in
    products ||--o{ saved_products : saved_in
    products ||--o{ product_ingredients : contains
    ingredients ||--o{ product_ingredients : linked_to
```

---

## 17. Application Workflow
Preserves Part 4 exactly:  
`Public Welcome Page → Get Started (Assessment Method) → AI Image Upload (with Consent & Confirmation) and/or Manual Skin Assessment → Unified Skin Profile → Skin Analysis Report → Product Recommendations → Personalized AM/PM Routine → Product Explorer → Optional Saved Products & Account Settings`.

---

## 18. Model Evaluation

| Model | Purpose | Data & Split | Observed Results | In Final App? |
| :--- | :--- | :--- | :--- | :--- |
| **TF-IDF + Cosine Similarity** | Profile-to-product matching | 145 cleaned products | 100% top-5 agreement with Cosine KNN | **Yes** |
| **Cosine KNN** | Similar-product retrieval | 145 cleaned products | Same-category `P@5 = 0.6166` (TF-IDF) vs `0.5503` (Structured) | **Yes** |
| **K-Means (`k=2..10`)** | Exploratory clustering | 145 cleaned products | Best `k=4`, Silhouette `0.0678` | **No** |
| **Logistic Regression** | Suitability classification | Dataset D audit | Not trained (no genuine reviewed labels) | **No** |
| **Ridge Regression** | Price modeling check | 145 products (5-fold CV) | `MAE = PKR 298.76`, `RMSE = PKR 459.04`, `R² = 0.2736` | **No** |
| **MobileNetV2 CNN** | Visible blemish observation | ACNE04 (`257/66/66`) | Val F1 `0.6668`; Test Acc `0.5909`, Macro-F1 `0.5779`, OvR AUC `0.8455`, ECE `0.1471` | **Yes** |
| **ResNet18 CNN** | Comparison baseline | ACNE04 (`257/66/66`) | Val F1 `0.6263`; Test Acc `0.7273`, Macro-F1 `0.6920`, OvR AUC `0.8623` | **No** |

---

## 19. Testing
All `35` automated tests in `tests/` (`test_preprocessing.py`, `test_image_validation.py`, `test_recommendations.py`, `test_budget.py`, `test_database.py`, `test_authentication.py`, `test_user_isolation.py`, `test_ui_integration.py`) passed (`35 passed in 36.91s`), alongside a live headless `streamlit run app.py` HTTP `200 ok` check and static security scan.

---

## 20. Results
Across the 4 Part 17 benchmark user profiles (`Oily/Acne PKR 3,000`, `Dry/Tone PKR 5,000`, `Combination/Spots PKR 4,000`, `Sensitive/Redness PKR 2,500`), all recommendations stayed strictly under budget (`PKR 2,672`, `PKR 4,439`, `PKR 3,802`, `PKR 2,166`), achieved `100%` target concern coverage and `0` allergy/fragrance violations (`11` fragranced items excluded in Scenario 4), and generated conflict-free AM/PM routines.

---

## 21. Limitations
1. **CV Scope & Domain Gap:** `ACNE04` covers East Asian clinical acne crops only; borderline mild blemishes had lower F1 (`0.4000`), and everyday smartphone selfies vary in lighting/skin tone.
2. **Incomplete Retailer INCI Disclosures:** `48.45%` of raw brand pages omitted full INCI ingredient lists and `88.82%` omitted explicit fragrance-free declarations, recorded honestly as `unknown`.
3. **Cold-Start / No Clinical Feedback Loop:** Without verified clinical/user outcome labels, recommendations rely on content similarity plus dermatology-informed rules rather than supervised outcome prediction.

---

## 22. Ethical Considerations
- Clear non-diagnostic framing on every assessment, image analysis, report, and recommendation page.
- No medical disease classification (`eczema`, `rosacea`, `melanoma`) and no guarantee of treatment outcomes.
- Respectful `robots.txt` compliance during data collection and full source attribution.

---

## 23. Privacy and Security
- Explicit opt-in consent required before facial image processing (`default=False`).
- Images processed strictly in RAM (`image_stored=False`) and cleared immediately after user confirmation.
- `bcrypt` salted password hashing, parameterized SQLAlchemy queries, and strict `user_id` authorization with full account deletion controls.

---

## 24. Future Work
1. Collect consented, multi-skin-tone Pakistani facial imagery covering pigmentation, redness, and barrier texture under standardized labels.
2. Add scheduled price/stock re-verification pipelines to populate genuine multi-date `price_history.csv`.
3. Deploy persistent PostgreSQL backing (`SKINWISE_DATABASE_URL`) and gather opt-in dermatologist/user feedback for calibrated suitability modeling.

---

## 25. Conclusion
SkinWise AI demonstrates how genuine Data Science rigor—transparent data provenance, leakage-free CV evaluation, honest model selection, safety-override rules, automated testing, and user-centered Streamlit engineering—can deliver an academically defensible and practically useful skincare decision-support platform for Pakistan.

---

## 26. References
See [docs/references.md](file:///C:/Users/HP/Desktop/skinwise%20ai/docs/references.md) for full AAD, DermNet NZ, PubMed/NCBI, Pakistani brand store, and `ACNE04` academic citations.
