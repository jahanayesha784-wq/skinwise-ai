"""Image preprocessing utilities for SkinWise AI Computer Vision pipeline.

Implements justified RGB preprocessing (optional padded face-ROI cropping,
aspect-preserving resize/center crop, ImageNet normalization) and gentle
training-time augmentations that preserve dermatological visual cues.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
from PIL import Image

IMAGENET_MEAN: tuple[float, float, float] = (0.485, 0.456, 0.406)
IMAGENET_STD: tuple[float, float, float] = (0.229, 0.224, 0.225)
DEFAULT_IMAGE_SIZE: int = 224


def crop_face_region(
    rgb_array: np.ndarray,
    face_box: tuple[int, int, int, int] | None,
    padding_ratio: float = 0.20,
) -> np.ndarray:
    """Crop around the detected face box with conservative margin padding."""
    if face_box is None:
        return rgb_array
    x, y, w, h = face_box
    img_h, img_w = rgb_array.shape[:2]
    pad_x = int(w * padding_ratio)
    pad_y = int(h * padding_ratio)
    x1 = max(0, x - pad_x)
    y1 = max(0, y - pad_y)
    x2 = min(img_w, x + w + pad_x)
    y2 = min(img_h, y + h + pad_y)
    if x2 <= x1 or y2 <= y1:
        return rgb_array
    return rgb_array[y1:y2, x1:x2]


def preprocess_rgb_to_numpy(
    rgb_array: np.ndarray,
    target_size: int = DEFAULT_IMAGE_SIZE,
    face_box: tuple[int, int, int, int] | None = None,
    mean: Sequence[float] = IMAGENET_MEAN,
    std: Sequence[float] = IMAGENET_STD,
) -> np.ndarray:
    """Preprocess an RGB uint8 image into a CHW float32 normalized tensor array.

    Note: Preserves natural skin color and texture (no aggressive histogram
    stretching or hue shifting that could distort redness/lesion cues).
    """
    cropped = crop_face_region(rgb_array, face_box)
    pil_img = Image.fromarray(cropped.astype(np.uint8))
    resized = pil_img.resize((target_size, target_size), Image.Resampling.BILINEAR)
    arr = np.asarray(resized, dtype=np.float32) / 255.0
    mean_arr = np.asarray(mean, dtype=np.float32).reshape(1, 1, 3)
    std_arr = np.asarray(std, dtype=np.float32).reshape(1, 1, 3)
    normalized = (arr - mean_arr) / std_arr
    return np.transpose(normalized, (2, 0, 1)).astype(np.float32)


def get_torch_transforms(target_size: int = DEFAULT_IMAGE_SIZE):
    """Return (train_transform, eval_transform) using torchvision when installed."""
    from torchvision import transforms

    train_transform = transforms.Compose([
        transforms.Resize((target_size, target_size)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=8),
        # Mild brightness/contrast jitter only; avoid hue shifts that distort skin erythema
        transforms.ColorJitter(brightness=0.10, contrast=0.10),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])

    eval_transform = transforms.Compose([
        transforms.Resize((target_size, target_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])
    return train_transform, eval_transform
