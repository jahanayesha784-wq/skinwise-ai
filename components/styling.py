"""Styling helpers, CSS loader, animated PNG cartoon stickers, journey stepper, and KPI cards."""

from __future__ import annotations

import base64
import html
from pathlib import Path

import streamlit as st

from config.settings import ASSETS_DIR

JOURNEY_STEPS: list[tuple[str, str]] = [
    ("assessment_method", "1. Method"),
    ("assessment_input", "2. Assessment"),
    ("skin_analysis", "3. Skin Report"),
    ("recommendations", "4. Products"),
    ("routine", "5. Routine"),
]


def render_html(markup: str) -> None:
    """Render HTML cleanly on one line so CommonMark never parses indented HTML as code/text."""
    compact = " ".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


def _png_sticker_img(filename: str, anim_cls: str, size_px: int, alt: str) -> str:
    """Load a transparent PNG sticker as a base64 <img> tag allowed cleanly by DOMPurify."""
    sticker_path = ASSETS_DIR / "images" / "stickers" / filename
    if not sticker_path.exists():
        return ""
    b64 = base64.b64encode(sticker_path.read_bytes()).decode("ascii")
    return (
        f'<img src="data:image/png;base64,{b64}" class="{anim_cls}" '
        f'style="width:{int(size_px)}px;height:{int(size_px)}px;display:inline-block;'
        f'vertical-align:middle;flex-shrink:0;" alt="{html.escape(alt)}" />'
    )


_STICKER_SPECS: dict[str, tuple[str, str, int, str]] = {
    "chibi_helper": ("chibi_helper.png", "sw-anim-bounce", 38, "Chibi Skincare Buddy"),
    "pink_blossom": ("pink_blossom.png", "sw-anim-spin", 32, "Pink Blossom Flower"),
    "lavender_daisy": ("lavender_daisy.png", "sw-anim-sway", 32, "Lavender Daisy Flower"),
    "yellow_tulip": ("yellow_tulip.png", "sw-anim-sway", 32, "Yellow Tulip Flower"),
    "sparkle_serum": ("sparkle_serum.png", "sw-anim-float", 36, "Serum Dropper Sticker"),
    "cream_jar": ("cream_jar.png", "sw-anim-bounce", 36, "Cream Jar Sticker"),
    "sun_glow": ("sun_glow.png", "sw-anim-float", 36, "Sun Glow Sticker"),
    "happy_drop": ("happy_drop.png", "sw-anim-float", 36, "Hydrating Droplet Sticker"),
    "sheet_mask": ("sheet_mask.png", "sw-anim-twinkle", 34, "Sheet Mask Sticker"),
}

CARTOON_SVGS: dict[str, str] = {
    key: _png_sticker_img(fname, anim, size, alt)
    for key, (fname, anim, size, alt) in _STICKER_SPECS.items()
}


def load_custom_css() -> None:
    """Inject custom skincare theme CSS into the active Streamlit app."""
    css_path: Path = ASSETS_DIR / "styles.css"
    if css_path.exists():
        raw_css = css_path.read_text(encoding="utf-8")
        compact_css = "\n".join(line.strip() for line in raw_css.splitlines() if line.strip())
        st.markdown(f"<style>{compact_css}</style>", unsafe_allow_html=True)


def render_cartoon_asset(
    filename: str,
    caption: str = "",
    max_width_px: int | None = 340,
    animate: bool = True,
    fixed_height_px: int | None = None,
) -> None:
    """Render a pastel cartoon illustration from assets/images inside an animated frame."""
    img_path = ASSETS_DIR / "images" / filename
    if not img_path.exists():
        return
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    cap_html = (
        f'<div style="font-size:0.8rem;color:#5F5870;margin-top:0.3rem;font-weight:600;">{html.escape(caption)}</div>'
        if caption
        else ""
    )
    anim_cls = "sw-anim-float" if animate else ""
    max_w_css = f"max-width:{int(max_width_px)}px;" if max_width_px else ""
    img_size_css = (
        f"width:100%;height:{int(fixed_height_px)}px;object-fit:contain;display:block;border-radius:16px;"
        if fixed_height_px
        else "width:100%;height:auto;display:block;border-radius:16px;"
    )
    render_html(
        f'<div class="sw-cartoon-frame" style="{max_w_css}width:100%;margin:0 auto 0.65rem auto;">'
        f'<div class="{anim_cls}" style="display:block;">'
        f'<img src="data:image/png;base64,{b64}" style="{img_size_css}" alt="{html.escape(caption or filename)}" />'
        f"</div>{cap_html}</div>"
    )


def render_hero_cartoon_pair(
    left_file: str,
    left_caption: str,
    right_file: str,
    right_caption: str,
    img_height_px: int = 300,
) -> None:
    """Render two horizontally wide hero cartoon panels filling the space beside the main heading."""
    cards: list[str] = []
    specs = [
        (left_file, left_caption, "1.12"),
        (right_file, right_caption, "1.62"),
    ]
    for fname, cap, flex_val in specs:
        p = ASSETS_DIR / "images" / fname
        if not p.exists():
            continue
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        cards.append(
            f'<div class="sw-hero-cartoon-card" style="flex:{flex_val} 1 0;min-width:190px;">'
            f'<div class="sw-anim-float" style="width:100%;height:{int(img_height_px)}px;overflow:hidden;border-radius:16px;">'
            f'<img src="data:image/png;base64,{b64}" style="width:100%;height:100%;object-fit:cover;object-position:center;display:block;border-radius:16px;" alt="{html.escape(cap)}" />'
            f"</div>"
            f'<div style="font-size:0.8rem;color:#5F5870;margin-top:0.35rem;font-weight:600;">{html.escape(cap)}</div>'
            f"</div>"
        )
    if cards:
        render_html(f'<div class="sw-hero-showcase">{"".join(cards)}</div>')


def render_hero_cartoon_stack(
    top_file: str,
    top_caption: str,
    top_bg: str,
    bottom_file: str,
    bottom_caption: str,
    bottom_bg: str,
    top_height_px: int = 205,
    bottom_height_px: int = 195,
) -> None:
    """Render stacked top/bottom cartoon cards matching background tones with zero clipping."""
    specs = [
        (top_file, top_caption, top_bg, top_height_px),
        (bottom_file, bottom_caption, bottom_bg, bottom_height_px),
    ]
    for idx, (fname, cap, bg_hex, h_px) in enumerate(specs):
        p = ASSETS_DIR / "images" / fname
        if not p.exists():
            continue
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        mb = "12px" if idx == 0 else "0"
        render_html(
            f'<div class="sw-hero-cartoon-card" style="width:100%;background:{bg_hex};padding:0.45rem 0.55rem;margin-bottom:{mb};">'
            f'<div class="sw-anim-float" style="width:100%;height:{int(h_px)}px;display:flex;align-items:center;justify-content:center;">'
            f'<img src="data:image/png;base64,{b64}" style="width:100%;height:100%;object-fit:contain;display:block;border-radius:14px;" alt="{html.escape(cap)}" />'
            f"</div>"
            f'<div style="font-size:0.8rem;color:#5F5870;margin-top:0.2rem;font-weight:600;">{html.escape(cap)}</div>'
            f"</div>"
        )


def render_moving_stickers_bar(label: str = "Pastel Skincare Garden") -> None:
    """Render a playful strip of animated flowers, chibi mascot, and cute skincare stickers."""
    render_html(
        f'<div class="sw-sticker-garden">'
        f'<span class="sw-sticker-chip">{CARTOON_SVGS["chibi_helper"]} <span>{html.escape(label)}</span></span>'
        f'<span class="sw-sticker-chip">{CARTOON_SVGS["pink_blossom"]} <span>Glow Bloom</span></span>'
        f'<span class="sw-sticker-chip">{CARTOON_SVGS["sparkle_serum"]} <span>Serum Care</span></span>'
        f'<span class="sw-sticker-chip">{CARTOON_SVGS["lavender_daisy"]} <span>Calm Daisy</span></span>'
        f'<span class="sw-sticker-chip">{CARTOON_SVGS["cream_jar"]} <span>Barrier Cream</span></span>'
        f'<span class="sw-sticker-chip">{CARTOON_SVGS["yellow_tulip"]} <span>Sunny SPF</span></span>'
        f'<span class="sw-sticker-chip">{CARTOON_SVGS["sheet_mask"]} <span>Hydra Glow</span></span>'
        f"</div>"
    )


def render_page_header(title: str, subtitle: str = "", badge: str = "", cartoon: str | None = None) -> None:
    """Render a layered pastel skincare page header card with animated stickers and flowers."""
    badge_html = f'<div class="sw-pill">{html.escape(badge)}</div>' if badge else ""
    sub_html = (
        f"<p style='color:#544A68;font-size:1.02rem;margin:0.35rem 0 0 0;'>{html.escape(subtitle)}</p>"
        if subtitle
        else ""
    )
    sticker_html = CARTOON_SVGS.get(cartoon or "chibi_helper", "")
    flowers_html = (
        f'<div style="display:flex;align-items:center;gap:0.35rem;">'
        f'{CARTOON_SVGS["pink_blossom"]}{CARTOON_SVGS["lavender_daisy"]}{CARTOON_SVGS["yellow_tulip"]}'
        f"</div>"
    )
    render_html(
        f'<div class="sw-page-header">'
        f'<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:0.5rem;">'
        f"{badge_html}{flowers_html}"
        f"</div>"
        f'<div style="display:flex;align-items:center;gap:0.9rem;margin-top:0.2rem;">'
        f"{sticker_html}"
        f"<div>"
        f'<h1 style="margin:0;font-size:2.25rem;line-height:1.15;">{html.escape(title)}</h1>'
        f"{sub_html}"
        f"</div>"
        f"</div>"
        f"</div>"
    )


def render_journey_stepper(active_key: str) -> None:
    """Render a pastel color-coded visual progress bar across the core user journey."""
    ordered_keys = [k for k, _ in JOURNEY_STEPS]
    active_idx = ordered_keys.index(active_key) if active_key in ordered_keys else -1
    pills: list[str] = []
    for idx, (_, label) in enumerate(JOURNEY_STEPS):
        if idx < active_idx:
            cls = "sw-step sw-step-done"
            prefix = "✓ "
        elif idx == active_idx:
            cls = "sw-step sw-step-active"
            prefix = ""
        else:
            cls = "sw-step"
            prefix = ""
        pills.append(f'<span class="{cls}">{prefix}{html.escape(label)}</span>')
    render_html(f'<div class="sw-stepper">{"".join(pills)}</div>')


def render_kpi_cards(items: list[dict[str, str]]) -> None:
    """Render a responsive row of pastel accent-colored KPI stat cards."""
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        accent = item.get("accent", "lavender")
        sub_html = (
            f'<div class="sw-stat-sub">{html.escape(item["sub"])}</div>'
            if item.get("sub")
            else ""
        )
        with col:
            render_html(
                f'<div class="sw-stat-box sw-stat-{html.escape(accent)}">'
                f'<div class="sw-stat-label">{html.escape(item.get("label", ""))}</div>'
                f'<div class="sw-stat-value">{html.escape(item.get("value", ""))}</div>'
                f"{sub_html}"
                f"</div>"
            )


def render_disclaimer_banner(text: str | None = None) -> None:
    """Display the mandatory cosmetic decision-support & non-diagnostic disclaimer."""
    msg = text or (
        "<strong>Decision-Support Notice:</strong> SkinWise AI offers evidence-informed skincare guidance "
        "and non-diagnostic visual observations only. It does not diagnose medical skin conditions or replace a dermatologist."
    )
    render_html(f'<div class="sw-disclaimer">{msg}</div>')
