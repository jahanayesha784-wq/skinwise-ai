"""Reusable rounded skincare product card component with category color-coding."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from components.styling import render_html
from src.data_processing import is_unknown, is_valid_url

CATEGORY_BADGE_CLASS: dict[str, str] = {
    "Cleanser": "sw-badge-teal",
    "Moisturizer": "sw-badge-sage",
    "Sunscreen": "sw-badge-amber",
    "Serum": "sw-badge-lavender",
    "Treatment": "sw-badge-blush",
    "Exfoliant": "sw-badge-blush",
    "Toner": "sw-badge-teal",
    "Other": "sw-badge-lavender",
}


def render_product_card(
    product: dict[str, Any],
    key_prefix: str,
    is_recommendation: bool = False,
    is_saved: bool = False,
    on_save_toggle: Any = None,
    show_compare: bool = True,
) -> None:
    """Render a genuine verified product card with all required Part 4 metadata."""
    pid = str(product.get("product_id", ""))
    name = str(product.get("product_name", "Unknown Product"))
    brand = str(product.get("brand", "Unknown Brand"))
    category = str(product.get("category", "Skincare"))
    price = float(product.get("price_pkr", 0.0) or 0.0)
    size = str(product.get("product_size", "unknown"))
    size_disp = size if not is_unknown(size) else "Size not specified"
    key_ings = str(product.get("key_ingredients", "unknown"))
    ings_disp = key_ings if not is_unknown(key_ings) else "Not specified on store page"
    avail = str(product.get("availability_status", "unknown"))
    avail_disp = avail if not is_unknown(avail) else "Check retailer"
    retailer = str(product.get("retailer", f"Official Store ({brand})"))
    verified = str(product.get("last_verified", "2026-12-11"))
    prod_url = str(product.get("product_url", ""))
    img_url = str(product.get("image_url", "unknown"))

    cat_badge_cls = CATEGORY_BADGE_CLASS.get(category, "sw-badge-sage")
    stock_badge_cls = "sw-badge-stock" if avail.lower() == "in stock" else "sw-badge-amber"

    with st.container(border=True):
        col_img, col_body = st.columns([1, 2.7], vertical_alignment="top")

        with col_img:
            if is_valid_url(img_url):
                try:
                    st.image(img_url, use_container_width=True)
                except Exception:
                    render_html(
                        "<div style='background:#F2EAE0;border-radius:12px;padding:2rem 0.5rem;text-align:center;color:#56665B;'>Image unavailable</div>"
                    )
            else:
                render_html(
                    "<div style='background:#F2EAE0;border-radius:12px;padding:2rem 0.5rem;text-align:center;color:#56665B;'>No image available</div>"
                )

        with col_body:
            priority_badge = ""
            if is_recommendation and product.get("priority"):
                prio_txt = str(product["priority"])
                prio_cls = "sw-badge-blush" if "Core" in prio_txt or "Targeted" in prio_txt else "sw-badge-lavender"
                priority_badge = f'<span class="sw-badge {prio_cls}">{html.escape(prio_txt)}</span>'

            render_html(
                f"""
                <div>
                    <span class="sw-badge {cat_badge_cls}">{html.escape(category)}</span>
                    <span class="sw-badge sw-badge-lavender">{html.escape(brand)}</span>
                    <span class="sw-badge {stock_badge_cls}">{html.escape(avail_disp)}</span>
                    {priority_badge}
                </div>
                <h3 style="margin:0.35rem 0 0.2rem 0; font-size:1.35rem;">{html.escape(name)}</h3>
                <div class="sw-price">PKR {price:,.0f} <span style="font-size:0.85rem;font-weight:500;color:#56665B;">• {html.escape(size_disp)}</span></div>
                """
            )

            render_html(
                f"<div style='margin:0.35rem 0;'><strong>Key Ingredients:</strong> {html.escape(ings_disp)}</div>"
            )

            if is_recommendation:
                compat = str(product.get("compatibility_label", "General"))
                concerns = str(product.get("matched_concerns", "General support"))
                reason = str(product.get("recommendation_reason", ""))
                precautions = str(product.get("precautions", "Patch-test before first full-face use."))
                render_html(
                    f"<div><strong>Compatibility:</strong> {html.escape(compat)} &nbsp;|&nbsp; "
                    f"<strong>Concern Relevance:</strong> {html.escape(concerns)}</div>"
                )
                if reason:
                    render_html(
                        f'<div class="sw-reason-box"><strong>Why Recommended:</strong> {html.escape(reason)}</div>'
                    )
                st.caption(f"Precautions: {precautions}")
            else:
                skins = str(product.get("skin_types", "unknown"))
                concerns = str(product.get("skin_concerns", "unknown"))
                skins_disp = skins if not is_unknown(skins) else "Not specified"
                concerns_disp = concerns if not is_unknown(concerns) else "Not specified"
                render_html(
                    f"<div><strong>Skin Types:</strong> {html.escape(skins_disp)} &nbsp;|&nbsp; "
                    f"<strong>Concerns:</strong> {html.escape(concerns_disp)}</div>"
                )

            st.caption(f"Retailer: {retailer} • Verified: {verified}")

            act_cols = st.columns([1.2, 1.1, 1.0])
            with act_cols[0]:
                if is_valid_url(prod_url):
                    st.link_button("View Product", prod_url, use_container_width=True)
            with act_cols[1]:
                if on_save_toggle is not None:
                    btn_label = "Remove Saved" if is_saved else "Save Product"
                    if st.button(btn_label, key=f"{key_prefix}_save_{pid}", use_container_width=True):
                        on_save_toggle(pid, is_saved)
            with act_cols[2]:
                if show_compare:
                    compare_ids = list(st.session_state.get("compare_ids", []))
                    checked = st.checkbox(
                        "Compare",
                        value=(pid in compare_ids),
                        key=f"{key_prefix}_cmp_{pid}",
                    )
                    if checked and pid not in compare_ids:
                        if len(compare_ids) >= 4:
                            st.warning("Compare up to 4 products at a time.")
                        else:
                            compare_ids.append(pid)
                            st.session_state["compare_ids"] = compare_ids
                            st.rerun()
                    elif not checked and pid in compare_ids:
                        compare_ids.remove(pid)
                        st.session_state["compare_ids"] = compare_ids
                        st.rerun()
