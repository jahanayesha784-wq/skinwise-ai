# SkinWise AI — Dataset Documentation

**Last Verified Date:** 2026-12-11

---

## 1. Dataset A — Pakistani Skincare Product Catalogue (`data/raw/products_raw.csv`)

- **Collection Method:** Automated, rate-limited extraction from official brand `sitemap.xml` and official `/products/<handle>` pages using [notebooks/01_data_collection.ipynb](file:///C:/Users/HP/Desktop/skinwise%20ai/notebooks/01_data_collection.ipynb), after verifying `robots.txt` allows `/products/`.
- **Total Raw Records:** `161` records across `19` columns (`product_id`, `product_name`, `brand`, `category`, `price_pkr`, `product_size`, `ingredients`, `key_ingredients`, `skin_types`, `skin_concerns`, `product_description`, `usage_time`, `fragrance_free`, `availability_status`, `retailer`, `product_url`, `image_url`, `source_url`, `last_verified`).
- **Brands Covered (9 Official Pakistani Stores):**
  - Jenpharm (`jenpharm.com`): 28
  - AccuFix Cosmetics (`accufixcosmetics.com`): 25
  - Nirvana Botanics (`nirvanabotanics.com`): 22
  - Conatural (`conaturalintl.com`): 20
  - Vince Care (`vincecare.com`): 20
  - Trego (`trego.pk`): 19
  - Organic Traveller (`organictraveller.store`): 17
  - Primary Skin (`primaryskin.co`): 8
  - ItsRawSkin (`itsrawskin.com`): 2
- **Note on "Rawd":** Web searches found no official Pakistani skincare e-commerce website under the name "Rawd"; `ItsRawSkin` (`itsrawskin.com`) was included alongside the other verified local brands.
- **Raw Data Integrity & Known Caveats (to be cleaned in Phase 4):**
  - Unverified attributes (e.g., missing INCI lists on 78 pages, unstated sizes on 80 pages, unstated fragrance status on 143 pages) are recorded honestly as `unknown`.
  - Prices are recorded in PKR directly from official page metadata (`"1,400"` string formatting preserved in raw data).
  - Preliminary `Other` category contains 4 lip glazes (`PRD-0032`–`PRD-0035`) and 1 potential multi-item kit (`PRD-0039`), which will be inspected in Phase 3 (EDA) and filtered/normalized in Phase 4 (Preprocessing).

---

## 2. Dataset B — Evidence-Informed Ingredient Knowledge Base (`data/processed/ingredients.csv`)

- **Records:** `19` curated skincare ingredients (`ING-001` to `ING-019`) across `10` columns (`ingredient_id`, `ingredient_name`, `ingredient_category`, `potential_benefits`, `commonly_associated_concerns`, `relevant_skin_types`, `possible_irritation_risk`, `compatibility_notes`, `usage_considerations`, `evidence_source`).
- **Ingredients Covered:** Niacinamide, Salicylic Acid, Azelaic Acid, Vitamin C, Hyaluronic Acid, Glycerin, Ceramides, Benzoyl Peroxide, Retinoids, Panthenol, Zinc PCA, Alpha Arbutin, Glycolic Acid, Kojic Acid, Tranexamic Acid, Centella Asiatica, Squalane, Allantoin, Broad-Spectrum UV Filters.
- **References:** American Academy of Dermatology (AAD), DermNet NZ, and PubMed/NCBI peer-reviewed dermatology literature.

---

## 3. Dataset C — Concern Mapping (`data/processed/concern_mapping.csv`)

- **Records:** `13` mappings (`CON-001` to `CON-013`) covering 100% of `SUPPORTED_CONCERNS` in [config/settings.py](file:///C:/Users/HP/Desktop/skinwise%20ai/config/settings.py).
- **Integrity Check:** Zero nulls; all referenced ingredients exist in `ingredients.csv` and all product categories match `SUPPORTED_PRODUCT_CATEGORIES`.

---

## 4. Skin-Image Dataset Research & Licensing Review (for Phase 6 Computer Vision)

| Dataset | Source / Hosting | Content & Classes | Sample Count | License & Terms | Suitability Assessment |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **ACNE04 (Watermark-Cleaned Mirror)** | `ManuelHettich/acne04` (Hugging Face), derived from `xpwu95/LDL` (ICCV 2019) | Facial images graded on 4-level Hayashi scale (`acne0`–`acne3`) | `394` labeled images (`99 / 100 / 99 / 96`) in `acne0_1024`–`acne3_1024` (~47 MB total) | **Academic / Non-Commercial Research Only** (per original authors) | **Selected for Phase 6.** Lightweight for CPU training, genuine facial crops, balanced classes. Limited strictly to **visible acne-like lesion observations** (does not label pigmentation, redness, or skin type). |
| **huynhnhu213/acne** | Hugging Face (`huynhnhu213/acne`) | Acne dataset archive (`dataset-1.zip`, 267.35 MB) | Archive-based | Apache-2.0 | Secondary option; lacks detailed README/card provenance compared to ACNE04. |
| **UniDataPro / UniqueData Facial Skin** | Hugging Face (`UniDataPro/facial-skin-condition-dataset`, `UniqueData/dermatology-dataset-acne-redness-and-bags-under-the-eyes`) | Facial skin attributes (acne, redness, eye bags) | 48 sample files in public preview | `CC-BY-NC-ND 4.0` (No Derivatives) | **Not selected.** Public repository only provides a small preview sample, and `ND` restricts derived works. |
| **SCIN & Fitzpatrick17k & AICamp-2023** | Google Research (`scin`), GitHub (`fitzpatrick17k`), Hugging Face (`AICamp-2023`) | General clinical skin diseases (eczema, psoriasis, rosacea, melanoma, etc.) | 4,453–17,000+ clinical lesion images | SCIN Data Use License / CC BY-NC-SA / MIT | **Not selected.** Focused on clinical medical disease diagnosis rather than cosmetic facial skincare concerns; SkinWise AI must not diagnose medical diseases. |

### Honest Computer Vision Scope & Limitations
1. Because **ACNE04** only supports **visible acne-like lesion severity (Levels 0–3)**, our Phase 6 CNN model will only output a non-diagnostic observation regarding **visible blemish / acne-like lesion presence** (plus uncertainty/confidence).
2. The CNN will **not** claim to detect skin type (oily/dry), allergies, dehydration, or medical conditions, nor fabricate dark-spot/pigmentation CNN labels that the training dataset does not contain.
3. Users will always review, confirm, or override any image-based observation before generating their Unified Skin Profile.
