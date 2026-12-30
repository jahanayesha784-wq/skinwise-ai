"""Side-by-side product comparison table component."""

from __future__ import annotations

import pandas as pd
import streamlit as st


def render_product_comparison(df_catalogue: pd.DataFrame) -> None:
    """Render side-by-side comparison for products selected in session_state['compare_ids']."""
    compare_ids: list[str] = st.session_state.get("compare_ids", [])
    if not compare_ids:
        return

    st.markdown("### Side-by-Side Product Comparison")
    subset = df_catalogue[df_catalogue["product_id"].isin(compare_ids)].copy()
    if subset.empty:
        st.session_state["compare_ids"] = []
        return

    col_hdr, col_clr = st.columns([4, 1])
    with col_hdr:
        st.caption(f"Comparing {len(subset)} selected verified products (max 4).")
    with col_clr:
        if st.button("Clear Comparison", key="clear_compare_btn", use_container_width=True):
            st.session_state["compare_ids"] = []
            st.rerun()

    display_fields = [
        ("Brand", "brand"),
        ("Category", "category"),
        ("Price (PKR)", "price_pkr"),
        ("Size", "product_size"),
        ("Key Ingredients", "key_ingredients"),
        ("Skin Types", "skin_types"),
        ("Skin Concerns", "skin_concerns"),
        ("Fragrance-Free", "fragrance_free"),
        ("Availability", "availability_status"),
        ("Last Verified", "last_verified"),
        ("Product URL", "product_url"),
    ]

    table_data: dict[str, list[str]] = {"Attribute": [label for label, _ in display_fields]}
    for _, row in subset.iterrows():
        col_name = f"{row['product_name']} ({row['product_id']})"
        vals = []
        for _, col in display_fields:
            v = row.get(col, "unknown")
            if col == "price_pkr":
                vals.append(f"PKR {float(v):,.0f}")
            else:
                vals.append(str(v))
        table_data[col_name] = vals

    comp_df = pd.DataFrame(table_data).set_index("Attribute")
    st.dataframe(comp_df, use_container_width=True)
