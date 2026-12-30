"""Privacy-first facial image upload and validation component."""

from __future__ import annotations

import streamlit as st

from components.navigation import clear_uploaded_image_state
from components.styling import render_html
from src.image_quality import ImageValidationResult, validate_uploaded_image


def render_image_upload_widget() -> tuple[bool, ImageValidationResult | None, bool]:
    """Render consent check, image uploader, preview, remove/replace, and quality feedback.

    Returns:
        (consent_given, validation_result, analyze_clicked)
    """
    render_html(
        """
        <div class="sw-soft-panel sw-soft-sage">
            <span class="sw-badge sw-badge-stock">Privacy Protected</span>
            <div style="margin-top:0.25rem;">
                <strong>Privacy & Retention Notice:</strong> Your uploaded facial image is processed
                strictly <em>in memory</em> during this session for visual observation. SkinWise AI
                does <strong>not</strong> write your photo to disk, expose it publicly, or log image contents.
            </div>
        </div>
        """
    )

    consent = st.checkbox(
        "I understand that AI visual analysis provides non-diagnostic skincare observations only and consent to in-memory processing of my uploaded photo.",
        value=bool(st.session_state.get("image_consent", False)),
        key="image_consent_checkbox",
    )
    st.session_state["image_consent"] = consent

    if "uploader_nonce" not in st.session_state:
        st.session_state["uploader_nonce"] = 0

    uploaded = st.file_uploader(
        "Upload a clear, front-facing facial photograph (JPG, JPEG, or PNG, max 5 MB)",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=False,
        key=f"facial_image_uploader_{st.session_state['uploader_nonce']}",
        disabled=not consent,
    )

    if uploaded is None:
        return consent, None, False

    file_bytes = uploaded.getvalue()
    validation = validate_uploaded_image(
        file_bytes=file_bytes,
        filename=uploaded.name,
        require_single_face=True,
    )
    st.session_state["image_validation"] = validation

    col_prev, col_diag = st.columns([1.2, 1.5], vertical_alignment="top")
    with col_prev:
        if validation.rgb_array is not None:
            st.image(validation.rgb_array, caption=f"Preview: {uploaded.name}", use_container_width=True)
        elif validation.is_valid:
            st.image(file_bytes, caption=f"Preview: {uploaded.name}", use_container_width=True)
        else:
            st.warning("Preview unavailable because image validation failed.")

        if st.button("Remove / Replace Image", key="remove_replace_img_btn", use_container_width=True):
            clear_uploaded_image_state()
            st.session_state["uploader_nonce"] += 1
            st.rerun()

    with col_diag:
        st.markdown("#### Image Quality & Face Checks")
        if validation.width and validation.height:
            st.write(f"- **Dimensions:** {validation.width} × {validation.height} px ({validation.file_size_mb:.2f} MB)")
        if validation.mean_luminance is not None:
            st.write(f"- **Lighting (Mean Luminance):** {validation.mean_luminance:.1f} / 255")
        if validation.blur_score is not None:
            st.write(f"- **Sharpness (Laplacian Variance):** {validation.blur_score:.1f}")
        st.write(f"- **Detected Frontal Faces:** {validation.face_count}")

        for err in validation.errors:
            st.error(err)
        for warn in validation.warnings:
            st.warning(warn)

    analyze_clicked = False
    if validation.is_valid and consent:
        analyze_clicked = st.button("Analyze Facial Image", type="primary", key="submit_cv_analysis_btn")

    return consent, validation, analyze_clicked
