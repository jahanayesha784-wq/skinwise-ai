"""Automated tests for facial image validation, quality checks, and preprocessing."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageDraw

from src.image_preprocessing import crop_face_region, preprocess_rgb_to_numpy
from src.image_quality import validate_uploaded_image


def _encode_pil(img: Image.Image, fmt: str = "JPEG") -> bytes:
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def _make_textured_rgb(width: int = 320, height: int = 320, fill: int = 135) -> Image.Image:
    rng = np.random.default_rng(42)
    arr = np.clip(rng.normal(loc=fill, scale=22, size=(height, width, 3)), 0, 255).astype(np.uint8)
    img = Image.fromarray(arr)
    draw = ImageDraw.Draw(img)
    draw.rectangle([80, 80, 240, 240], outline=(40, 40, 40), width=3)
    return img


def test_empty_upload_rejected() -> None:
    res = validate_uploaded_image(b"", "selfie.jpg")
    assert res.is_valid is False
    assert any("empty" in e.lower() for e in res.errors)


def test_unsupported_extension_rejected() -> None:
    img = _make_textured_rgb()
    res = validate_uploaded_image(_encode_pil(img, "PNG"), "selfie.gif")
    assert res.is_valid is False
    assert any("unsupported" in e.lower() for e in res.errors)


def test_corrupted_image_rejected() -> None:
    res = validate_uploaded_image(b"not-a-valid-jpeg-stream", "broken.jpg")
    assert res.is_valid is False
    assert any("corrupted" in e.lower() for e in res.errors)


def test_low_resolution_image_rejected() -> None:
    small = _make_textured_rgb(width=120, height=120)
    res = validate_uploaded_image(
        _encode_pil(small, "PNG"),
        "tiny.png",
        require_single_face=False,
    )
    assert res.is_valid is False
    assert any("too low" in e.lower() for e in res.errors)


def test_large_file_size_rejected() -> None:
    oversized = b"\xff\xd8\xff" + (b"\x00" * (6 * 1024 * 1024))
    res = validate_uploaded_image(oversized, "huge.jpg")
    assert res.is_valid is False
    assert any("exceeds" in e.lower() for e in res.errors)


def test_poor_lighting_and_blur_produce_warnings() -> None:
    dark_img = Image.new("RGB", (300, 300), color=(10, 10, 10))
    res = validate_uploaded_image(
        _encode_pil(dark_img, "PNG"),
        "dark.png",
        require_single_face=True,
        face_detector=lambda _arr: [(50, 50, 180, 180)],
    )
    assert res.is_valid is True
    assert any("dark" in w.lower() for w in res.warnings)
    assert any("blurry" in w.lower() for w in res.warnings)


def test_no_face_and_multiple_faces_handled() -> None:
    img = _make_textured_rgb()
    raw = _encode_pil(img, "PNG")

    no_face_res = validate_uploaded_image(raw, "blank.png", require_single_face=True, face_detector=lambda _a: [])
    assert no_face_res.is_valid is False
    assert no_face_res.face_count == 0
    assert any("no clear face" in e.lower() for e in no_face_res.errors)

    multi_res = validate_uploaded_image(
        raw,
        "group.png",
        require_single_face=True,
        face_detector=lambda _a: [(10, 10, 80, 80), (150, 10, 80, 80)],
    )
    assert multi_res.is_valid is False
    assert multi_res.face_count == 2
    assert any("multiple faces" in e.lower() for e in multi_res.errors)


def test_valid_single_face_image_and_preprocessing_output() -> None:
    img = _make_textured_rgb()
    res = validate_uploaded_image(
        _encode_pil(img, "JPEG"),
        "valid.jpg",
        require_single_face=True,
        face_detector=lambda _a: [(60, 60, 180, 180)],
    )
    assert res.is_valid is True
    assert res.face_count == 1
    assert res.rgb_array is not None

    cropped = crop_face_region(res.rgb_array, res.face_boxes[0])
    assert cropped.shape[0] > 180 and cropped.shape[1] > 180

    tensor_np = preprocess_rgb_to_numpy(res.rgb_array, target_size=224, face_box=res.face_boxes[0])
    assert tensor_np.shape == (3, 224, 224)
    assert tensor_np.dtype == np.float32
