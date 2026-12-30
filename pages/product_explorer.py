"""Page 9: Verified Pakistani Product Explorer & Side-by-Side Comparison."""

from __future__ import annotations

from typing import Any

import streamlit as st

from components.comparison import render_product_comparison
from components.product_card import render_product_card
from components.styling import render_kpi_cards, render_moving_stickers_bar, render_page_header
from src.data_processing import parse_multilabel
from src.product_catalogue import ProductCatalogue
from src.user_service import UserService


def _unique_tokens(series) -> list[str]:
    vals: set[str] = set()
    for item in series.dropna():
        vals.update(parse_multilabel(item))
    return sorted(vals)


def render(services: dict[str, Any]) -> None:
    """Render searchable, filterable verified catalogue and KNN similar-product lookup."""
    catalogue: ProductCatalogue = services["catalogue"]
    user_svc: UserService = services["user_service"]
    df_all = catalogue.get_all()

    render_page_header(
        title="Pakistani Skincare Product Explorer",
        subtitle="Browse, filter, compare, and open official brand pages for all verified catalogue products.",
        badge=f"{len(df_all)} Verified Products",
        cartoon="cream_jar",
    )
    render_moving_stickers_bar("Explore Cute & Verified Formulas")

    auth_user = st.session_state.get("auth_user")
    saved_ids = set()
    if auth_user:
        df_saved = user_svc.list_saved_products(auth_user["user_id"])
        if not df_saved.empty:
            saved_ids = set(df_saved["product_id"].tolist())

    def _on_save_toggle(pid: str, is_saved: bool) -> None:
        if not auth_user:
            st.warning("Please log in or create an account to save products.")
            return
        if is_saved:
            user_svc.remove_saved_product(auth_user["user_id"], pid)
            st.toast("Removed from Saved Products.")
        else:
            user_svc.save_product(auth_user["user_id"], pid)
            st.toast("Saved to your account!")
        st.rerun()

    with st.expander("Search & Filter Catalogue", expanded=True):
        s_col1, s_col2 = st.columns([2, 1])
        with s_col1:
            search_q = st.text_input("Search by product name, brand, or ingredient", placeholder="e.g., Niacinamide, Jenpharm, Sunscreen")
        with s_col2:
            sort_by = st.selectbox(
                "Sort by",
                options=["Price: Low to High", "Price: High to Low", "Name: A to Z", "Brand: A to Z"],
            )

        f1, f2, f3 = st.columns(3)
        with f1:
            sel_brands = st.multiselect("Brand", options=sorted(df_all["brand"].dropna().unique().tolist()))
            sel_cats = st.multiselect("Category", options=sorted(df_all["category"].dropna().unique().tolist()))
        with f2:
            sel_skins = st.multiselect("Skin Type", options=_unique_tokens(df_all["skin_types"]))
            sel_concerns = st.multiselect("Skin Concern", options=_unique_tokens(df_all["skin_concerns"]))
        with f3:
            sel_ings = st.multiselect("Key Ingredient", options=_unique_tokens(df_all["key_ingredients"]))
            sel_avail = st.multiselect("Availability", options=sorted(df_all["availability_status"].dropna().unique().tolist()))

        min_p = int(df_all["price_pkr"].min())
        max_p = int(df_all["price_pkr"].max())
        price_range = st.slider("PKR Price Range", min_value=min_p, max_value=max_p, value=(min_p, max_p), step=50)

    filtered = catalogue.filter_products(
        search_query=search_q,
        brands=sel_brands,
        categories=sel_cats,
        min_price=price_range[0],
        max_price=price_range[1],
        skin_types=sel_skins,
        concerns=sel_concerns,
        ingredients=sel_ings,
        availability=sel_avail,
        sort_by=sort_by,
    )

    if not filtered.empty:
        avg_p = float(filtered["price_pkr"].mean())
        n_brands = int(filtered["brand"].nunique())
        n_in_stock = int((filtered["availability_status"].astype(str).str.lower() == "in stock").sum())
        render_kpi_cards([
            {"label": "Matching Products", "value": str(len(filtered)), "sub": f"of {len(df_all)} catalogue items", "accent": "sage"},
            {"label": "Average Price", "value": f"PKR {avg_p:,.0f}", "sub": f"Min PKR {filtered['price_pkr'].min():,.0f} – Max {filtered['price_pkr'].max():,.0f}", "accent": "teal"},
            {"label": "Brands Shown", "value": str(n_brands), "sub": "Official Pakistani stores", "accent": "lavender"},
            {"label": "In Stock", "value": str(n_in_stock), "sub": "Verified at collection", "accent": "amber"},
        ])

    # KNN Similar Products Tool
    with st.expander("Find Similar Products (KNN Cosine Retrieval)"):
        prod_options = {f"{r['product_name']} — {r['brand']} (PKR {r['price_pkr']:,.0f})": r["product_id"] for _, r in df_all.iterrows()}
        chosen_label = st.selectbox("Select an anchor product to find closest content-similar alternatives:", options=list(prod_options.keys()))
        if st.button("Find Similar Products", key="explorer_knn_btn", type="primary"):
            sims = catalogue.get_similar_products(prod_options[chosen_label], top_k=3)
            if not sims.empty:
                for _, srow in sims.iterrows():
                    st.write(
                        f"- **{srow['product_name']}** ({srow['brand']}, {srow['category']}) — "
                        f"PKR {srow['price_pkr']:,.0f} | Cosine Similarity: `{srow['similarity_score']}`"
                    )

    render_product_comparison(df_all)

    if filtered.empty:
        st.info("No products match your current filter combination. Try widening the PKR price range or clearing filters.")
        return

    page_size = 8
    total_pages = max(1, (len(filtered) + page_size - 1) // page_size)

    # Clamp stored page number safely so narrowing filters never triggers StreamlitValueAboveMaxError
    prev_page = int(st.session_state.get("explorer_page_num", 1) or 1)
    clamped_page = max(1, min(prev_page, total_pages))
    if prev_page != clamped_page:
        st.session_state["explorer_page_num"] = clamped_page

    if total_pages > 1:
        page_num = int(st.number_input("Page", min_value=1, max_value=total_pages, value=clamped_page, step=1, key="explorer_page_num"))
    else:
        page_num = 1
        st.caption("Showing Page 1 of 1")

    start_idx = (page_num - 1) * page_size
    page_df = filtered.iloc[start_idx:start_idx + page_size]

    for _, row in page_df.iterrows():
        pid = str(row["product_id"])
        render_product_card(
            product=row.to_dict(),
            key_prefix="explorer",
            is_recommendation=False,
            is_saved=(pid in saved_ids),
            on_save_toggle=_on_save_toggle,
            show_compare=True,
        )
