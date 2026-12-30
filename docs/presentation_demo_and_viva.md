# SkinWise AI — Live Demonstration Script & Viva Q&A

---

## 1. Live Demonstration Script (5–7 Minutes)

1. **Launch & Public Landing Page (`app.py` → `welcome.py`):**
   - Run `streamlit run app.py` from `C:\Users\HP\Desktop\skinwise ai`.
   - Point out the sage-green/cream/blush skincare design, public accessibility (no forced login), and non-diagnostic disclaimer.
   - Click **Get Started — Free Assessment** to go straight to Assessment Method Selection.
2. **AI Image Assessment Demo (`image_assessment.py`):**
   - Click **Start AI Image Assessment**. Show the privacy notice and unchecked consent box (`default=False`).
   - Check consent, upload a sample facial image (or demonstrate a validation check such as a low-res/dark photo warning!), click **Analyze Facial Image**.
   - Highlight the `MobileNetV2` probabilities, uncertainty level, explicit ACNE04 limitations, and the **Confirm or Correct** radio control—demonstrating that AI never overrides the user.
3. **Manual Assessment & Unified Profile (`manual_assessment.py`):**
   - Complete skin type (`Combination`), concerns (`Dark Spots`, `Acne Marks`), budget (`PKR 4,000`, `Total skincare routine budget`), and add an allergy (e.g., `Salicylic Acid`) to demonstrate safety exclusion.
   - Click **Analyze My Skin & Generate Recommendations**.
4. **Skin Analysis Report (`skin_analysis.py`):**
   - Show the explicit 4-layer separation: User Inputs, CV Observation, ML TF-IDF Matching, and Evidence-Informed Ingredients table.
5. **Recommendations & Routine (`recommendations.py` & `routine.py`):**
   - Point out `Combined Total <= Budget (PKR)`, `Safety Exclusions` counter, product cards with genuine PKR prices, verification dates, and direct retailer `View Product` links.
   - Open **Personalized AM & PM Routine** and highlight how night creams/PM actives are automatically kept out of AM, plus the daily SPF 30+ reminder.
6. **Product Explorer, Comparison & Optional Account (`product_explorer.py`, `saved_products.py`, `account_settings.py`):**
   - Filter by brand/PKR slider, select 2–3 products with **Compare** to show the side-by-side table, test **Find Similar Products (KNN)**, then sign up/log in to bookmark a product and show persistence + account deletion control.

*(Tip: Capture screenshots of Pages 1, 3, 6, 7, 8, and 9 during this walkthrough for your printed report appendix alongside the saved EDA/ML/CV charts in `models/artifacts/`.)*

---

## 2. BS Data Science Viva Questions & Answers

**Q1. Why did you not train Logistic Regression on Dataset D (Suitability Examples)?**  
*Answer:* Genuine human or dermatologist-reviewed suitability ratings did not exist. Generating synthetic labels from our own rules and training Logistic Regression on them would be circular data fabrication. Following scientific integrity, we documented that gap and used explicit rule-based safety filtering combined with TF-IDF cosine similarity.

**Q2. How did you prevent data leakage in your Computer Vision pipeline?**  
*Answer:* We scanned all `394` `ACNE04` images with MD5 hashing, removing duplicates including `1` cross-class conflicting duplicate (`levle1_20.jpg` == `levle2_151.jpg`). We then grouped near-identical faces using perceptual `dHash` (`<= 2` bits, `381` groups) and split via `StratifiedGroupKFold` (`257` train / `66` val / `66` test) so no duplicate or near-duplicate spanned splits.

**Q3. Why did you deploy `MobileNetV2` (`59.09%` test accuracy) instead of `ResNet18` (`72.73%` test accuracy)?**  
*Answer:* Model selection must use the validation set—never the test set—to avoid test-set leakage. `MobileNetV2` achieved the higher validation Macro-F1 (`0.6668` vs. `0.6263`) and is `5×` smaller (`8.72 MB` vs. `44.79 MB`) for CPU deployment. We honestly report `ResNet18`'s stronger held-out test generalization in our comparison table as a documented finding.

**Q4. What can your Computer Vision model NOT predict, and how does the UI handle that?**  
*Answer:* Because `ACNE04` only labels acne-like lesion severity, the CNN cannot detect skin type (`oily`/`dry`), allergies, dehydration, pigmentation causes, or medical diseases. The UI presents only non-diagnostic visible blemish observations with uncertainty bands and requires user confirmation before building the Unified Skin Profile.

**Q5. Why were K-Means and Ridge Regression excluded from the final Streamlit app?**  
*Answer:* Empirically, K-Means (`k=4`) achieved a very weak Silhouette Score (`0.0678`) because skincare formulations overlap across multi-label concerns, and 5-fold CV Ridge price regression yielded `R² = 0.2736` (`MAE = PKR 298.76`, `RMSE = PKR 459.04`), proving predicted prices cannot replace verified PKR store prices.

**Q6. How do you guarantee an allergy is never recommended even if TF-IDF similarity is high?**  
*Answer:* `RecommendationEngine.recommend()` executes `IngredientAnalyzer.check_product_safety()` (checking `key_ingredients`, full INCI text, title, and description) **before** ranking. Excluded products are dropped from the candidate pool prior to scoring.

**Q7. How does `"Total skincare routine budget"` differ from `"Total product purchase budget"`?**  
*Answer:* In both modes, individual products exceeding the budget are filtered out and total recommended spend never exceeds `budget_pkr`. Routine budget mode optimizes balanced step coverage (`Cleanser → Targeted/Moisturizer → Sunscreen`, prioritizing Moisturizer first for dryness/redness profiles), whereas purchase budget mode maximizes top-ranked eligible items within the cap.

**Q8. How did you handle missing (`unknown`) values during preprocessing and TF-IDF?**  
*Answer:* We preserved unverified retailer fields as `"unknown"` rather than guessing or treating them as negative signals (`parse_multilabel("unknown") == []`), excluded `"unknown"` tokens from TF-IDF product text, and paired numeric size imputation with an explicit `num_size_known` binary indicator.

**Q9. How is user privacy and security enforced in the database?**  
*Answer:* Passwords are salted and hashed with `bcrypt` (`$2b$`), facial images are processed in memory and never stored (`image_stored=False`), SQLite enforces `PRAGMA foreign_keys=ON`, and `UserService` gates every private read/write/delete on `user_id` ownership—verified by `tests/test_user_isolation.py`.

**Q10. What happens if SQLite is deployed on Streamlit Community Cloud?**  
*Answer:* Cloud container filesystems are ephemeral and reset on sleep/redeploy. Our `config/settings.py` supports `SKINWISE_DATABASE_URL` so production deployments can point to a persistent managed PostgreSQL database (such as Supabase or Neon) without code changes.
