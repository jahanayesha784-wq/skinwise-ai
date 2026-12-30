# SkinWise AI — Model Documentation & Experimental Findings

All evaluation metrics below come exclusively from executed experiments on verified datasets (`n=145` cleaned Pakistani skincare products and `n=389` deduplicated `ACNE04` facial images).

## 1. Model Comparison Summary

| Model | Purpose | Data & Split | Observed Evaluation Results | Included in Final App? |
| :--- | :--- | :--- | :--- | :--- |
| **TF-IDF + Cosine Similarity** | Profile-to-product content matching | 145 cleaned products (1,200-dim TF-IDF) | 100% top-5 agreement with Cosine KNN; accurate domain alignment across test personas | **Yes** (Similarity component) |
| **K-Nearest Neighbors (`NearestNeighbors`)** | Similar-product retrieval | 145 cleaned products | Same-category Precision@5: `0.6166` (TF-IDF) vs. `0.5503` (Structured) | **Yes** (Product Explorer alternatives) |
| **K-Means Clustering (`k=2..10`)** | Exploratory catalogue structure | 145 cleaned products | Best `k=4`, Silhouette = `0.0678` (weak spherical separation) | **No** (Exploratory only) |
| **Logistic Regression** | Suitability classification | Dataset D check | Not trained — no genuine human-reviewed suitability labels exist | **No** (Replaced by safety rules + weighted ranking) |
| **Ridge Linear Regression** | Exploratory price modeling | 145 products (5-fold CV) | `MAE = PKR 298.76`, `RMSE = PKR 459.04`, `R² = 0.2736` | **No** (Verified PKR prices used) |
| **MobileNetV2 (Transfer Learning)** | Non-diagnostic visible blemish observation (3 classes) | ACNE04 deduplicated (`257` train / `66` val / `66` test) | Val Macro-F1 = `0.6668`; Test Acc = `0.5909`, Macro-F1 = `0.5779`, OvR ROC-AUC = `0.8455`, ECE = `0.1471` | **Yes** (Selected by Val Macro-F1; requires user confirmation) |
| **ResNet18 (Comparison Baseline)** | Non-diagnostic visible blemish observation (3 classes) | ACNE04 deduplicated (`257` train / `66` val / `66` test) | Val Macro-F1 = `0.6263`; Test Acc = `0.7273`, Macro-F1 = `0.6920`, OvR ROC-AUC = `0.8623` | **No** (Benchmark reference) |

## 2. Key Limitations & Safeguards
- **Computer Vision Boundaries:** ACNE04 contains predominantly East Asian clinical facial crops graded only for acne-like lesions. The model never outputs skin type, pigmentation, dehydration, or medical diagnoses, displays confidence/uncertainty bands, and requires explicit user confirmation.
- **No Fabricated Supervision:** Because verified human suitability ratings (Dataset D) and multi-date price histories (Dataset E) were unavailable, supervised classification and time-series price forecasting were intentionally excluded rather than simulated.
