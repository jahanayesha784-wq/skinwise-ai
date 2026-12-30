"""In-memory facial image validation and quality assessment for SkinWise AI.

Performs file-type, size, corruption, resolution, lighting, blur, and OpenCV
face-count checks purely in memory without writing user facial images to disk
or logging image contents.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from config.settings import (
    ALLOWED_IMAGE_EXTENSIONS,
    MAX_IMAGE_DIMENSION,
    MAX_IMAGE_FILE_SIZE_MB,
    MIN_IMAGE_HEIGHT,
    MIN_IMAGE_WIDTH,
)

SUPPORTED_PIL_FORMATS: set[str] = {"JPEG", "PNG"}
DARK_LUMA_THRESHOLD = 45.0
BRIGHT_LUMA_THRESHOLD = 225.0
BLUR_LAPLACIAN_THRESHOLD = 45.0


@dataclass
class ImageValidationResult:
    """Structured result of validating an uploaded facial image."""

    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    width: int | None = None
    height: int | None = None
    file_size_mb: float = 0.0
    mean_luminance: float | None = None
    blur_score: float | None = None
    face_count: int = 0
    face_boxes: list[tuple[int, int, int, int]] = field(default_factory=list)
    rgb_array: np.ndarray | None = None


def _get_face_cascade() -> cv2.CascadeClassifier:
    """Load OpenCV's bundled frontal-face Haar cascade classifier."""
    cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(str(cascade_path))
    if cascade.empty():
        raise RuntimeError(f"Failed to load OpenCV Haar cascade from {cascade_path}")
    return cascade


def detect_faces(rgb_image: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Detect frontal faces in an RGB numpy image; returns list of (x, y, w, h)."""
    gray = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2GRAY)
    gray = cv2.equalizeHist(gray)
    cascade = _get_face_cascade()
    min_side = max(48, int(min(rgb_image.shape[:2]) * 0.15))
    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(min_side, min_side),
    )
    if len(faces) == 0:
        return []
    return [(int(x), int(y), int(w), int(h)) for (x, y, w, h) in faces]


def validate_uploaded_image(
    file_bytes: bytes | None,
    filename: str | None = None,
    require_single_face: bool = True,
    face_detector: Any = None,
) -> ImageValidationResult:
    """Validate an uploaded image in memory for format, size, resolution, lighting, blur, and faces.

    Args:
        file_bytes: Raw uploaded bytes. Never persisted or logged.
        filename: Original filename used for extension check.
        require_single_face: If True, 0 faces or >1 faces fail validation with clear guidance.
        face_detector: Optional callable(rgb_array) -> list[(x, y, w, h)] for dependency injection in tests.
    """
    errors: list[str] = []
    warnings: list[str] = []

    # 1. Empty upload check
    if not file_bytes:
        return ImageValidationResult(
            is_valid=False,
            errors=["The uploaded file is empty. Please upload a clear JPG or PNG facial photo."],
        )

    # 2. Extension check (if filename provided)
    if filename:
        ext = Path(filename).suffix.lower().lstrip(".")
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            return ImageValidationResult(
                is_valid=False,
                errors=[f"Unsupported file format '.{ext}'. Please upload a JPG, JPEG, or PNG image."],
            )

    # 3. File size check
    file_size_mb = round(len(file_bytes) / (1024 * 1024), 3)
    if file_size_mb > MAX_IMAGE_FILE_SIZE_MB:
        return ImageValidationResult(
            is_valid=False,
            file_size_mb=file_size_mb,
            errors=[
                f"File size ({file_size_mb:.2f} MB) exceeds the {MAX_IMAGE_FILE_SIZE_MB:.1f} MB limit."
            ],
        )

    # 4. Corrupted / actual image format check via Pillow
    try:
        with Image.open(io.BytesIO(file_bytes)) as img_check:
            img_format = (img_check.format or "").upper()
            img_check.verify()
        if img_format not in SUPPORTED_PIL_FORMATS:
            return ImageValidationResult(
                is_valid=False,
                file_size_mb=file_size_mb,
                errors=[f"Invalid image content ({img_format or 'unknown'}). Only JPG and PNG are supported."],
            )
        with Image.open(io.BytesIO(file_bytes)) as img_opened:
            img_rgb = ImageOps.exif_transpose(img_opened).convert("RGB")
            rgb_array = np.asarray(img_rgb, dtype=np.uint8)
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        return ImageValidationResult(
            is_valid=False,
            file_size_mb=file_size_mb,
            errors=["The uploaded image appears corrupted or unreadable. Please try another photo."],
        )

    height, width = rgb_array.shape[:2]

    # 5. Dimension & resolution checks
    if width < MIN_IMAGE_WIDTH or height < MIN_IMAGE_HEIGHT:
        errors.append(
            f"Image resolution ({width}x{height}) is too low. Minimum required is {MIN_IMAGE_WIDTH}x{MIN_IMAGE_HEIGHT}."
        )
    if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
        errors.append(
            f"Image dimensions ({width}x{height}) exceed the maximum supported {MAX_IMAGE_DIMENSION}x{MAX_IMAGE_DIMENSION}."
        )

    # 6. Lighting & blur checks
    gray = cv2.cvtColor(rgb_array, cv2.COLOR_RGB2GRAY)
    mean_luminance = float(np.mean(gray))
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    if mean_luminance < DARK_LUMA_THRESHOLD:
        warnings.append(
            "The photo appears too dark (poor lighting). Retaking in natural daylight may improve visual accuracy."
        )
    elif mean_luminance > BRIGHT_LUMA_THRESHOLD:
        warnings.append(
            "The photo appears overexposed/washed out. Softer indirect lighting is recommended."
        )

    if blur_score < BLUR_LAPLACIAN_THRESHOLD:
        warnings.append(
            "The photo appears slightly blurry or low-detail. Hold the camera steady for clearer skin texture."
        )

    # 7. Face detection check
    detector_fn = face_detector or detect_faces
    face_boxes = detector_fn(rgb_array)
    face_count = len(face_boxes)

    if face_count == 0:
        msg = "No clear face was detected. Please upload a front-facing photo with good lighting."
        if require_single_face:
            errors.append(msg)
        else:
            warnings.append(msg)
    elif face_count > 1:
        msg = f"Multiple faces ({face_count}) were detected. Please upload a photo containing only your face."
        if require_single_face:
            errors.append(msg)
        else:
            warnings.append(msg)

    return ImageValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        width=width,
        height=height,
        file_size_mb=file_size_mb,
        mean_luminance=round(mean_luminance, 2),
        blur_score=round(blur_score, 2),
        face_count=face_count,
        face_boxes=face_boxes,
        rgb_array=rgb_array if len(errors) == 0 else None,
    )
