"""Computer Vision inference module for SkinWise AI.

Loads the trained PyTorch checkpoint (`models/computer_vision/acne_observer.pt`)
lazily on CPU and produces non-diagnostic visible blemish observations with
uncertainty cues and explicit medical/scope limitations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from config.settings import CV_MODELS_DIR
from src.image_preprocessing import DEFAULT_IMAGE_SIZE, preprocess_rgb_to_numpy

DEFAULT_CHECKPOINT_PATH: Path = CV_MODELS_DIR / "acne_observer.pt"

CV_LIMITATIONS: list[str] = [
    "Trained on ACNE04 clinical facial crops; everyday smartphone lighting, angles, and skin-tone differences can affect predictions.",
    "Only evaluates visible acne-like lesion patterns—cannot determine skin type (oily/dry), allergies, pigmentation causes, dehydration, or medical diseases.",
    "Outputs are non-diagnostic visual observations that must be reviewed and confirmed or corrected by you before generating recommendations.",
]

CV_DISCLAIMER: str = (
    "SkinWise AI provides cosmetic decision-support observations only. "
    "It does not diagnose acne, rosacea, eczema, or any medical condition. "
    "Consult a qualified dermatologist for persistent or severe skin concerns."
)


@dataclass
class SkinImageAnalysisResult:
    """Structured result from the facial skin image observation model."""

    success: bool
    predicted_observation: str = "Unavailable"
    confidence: float = 0.0
    uncertainty_level: str = "Uncertain"
    class_probabilities: dict[str, float] = field(default_factory=dict)
    suggested_concerns: list[str] = field(default_factory=list)
    explanation: str = ""
    limitations: list[str] = field(default_factory=lambda: list(CV_LIMITATIONS))
    disclaimer: str = CV_DISCLAIMER
    model_arch: str = ""
    error_message: str = ""


def _import_torch_and_models():
    """Import PyTorch/TorchVision lazily and neutralize Streamlit's torch.classes watcher hook."""
    import torch
    import torch.nn as nn
    from torchvision import models

    try:
        torch.classes.__path__ = []
    except Exception:
        pass
    return torch, nn, models


def _build_inference_backbone(arch: str, num_classes: int) -> Any:
    """Construct the exact classifier architecture without re-downloading ImageNet weights."""
    _, nn, models = _import_torch_and_models()
    if arch == "mobilenet_v2":
        model = models.mobilenet_v2(weights=None)
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(nn.Dropout(0.3), nn.Linear(in_features, num_classes))
        return model
    if arch == "resnet18":
        model = models.resnet18(weights=None)
        model.fc = nn.Sequential(nn.Dropout(0.3), nn.Linear(model.fc.in_features, num_classes))
        return model
    raise ValueError(f"Unsupported CV checkpoint architecture: {arch}")


class SkinImageAnalyzer:
    """CPU-compatible wrapper around the trained ACNE04 observation CNN."""

    def __init__(self, checkpoint_path: Path | None = None) -> None:
        self.checkpoint_path: Path = checkpoint_path or DEFAULT_CHECKPOINT_PATH
        self.model: Any = None
        self.class_names: list[str] = []
        self.arch: str = ""
        self.image_size: int = DEFAULT_IMAGE_SIZE

    def load(self) -> None:
        """Load trained checkpoint weights onto CPU."""
        if not self.checkpoint_path.exists():
            raise FileNotFoundError(
                f"Trained CV model artifact not found at {self.checkpoint_path}. "
                "Please run notebooks/06_computer_vision_experiments.ipynb first."
            )
        torch, _, _ = _import_torch_and_models()
        ckpt: dict[str, Any] = torch.load(self.checkpoint_path, map_location="cpu", weights_only=False)
        self.arch = str(ckpt["arch"])
        self.class_names = list(ckpt["class_names"])
        self.image_size = int(ckpt.get("image_size", DEFAULT_IMAGE_SIZE))
        model = _build_inference_backbone(self.arch, num_classes=len(self.class_names))
        model.load_state_dict(ckpt["state_dict"])
        model.eval()
        self.model = model

    def analyze_rgb(
        self,
        rgb_array: np.ndarray,
        face_box: tuple[int, int, int, int] | None = None,
    ) -> SkinImageAnalysisResult:
        """Run CPU inference on a validated RGB facial image array."""
        try:
            torch, _, _ = _import_torch_and_models()
            if self.model is None:
                self.load()
            assert self.model is not None

            chw = preprocess_rgb_to_numpy(
                rgb_array,
                target_size=self.image_size,
                face_box=face_box,
            )
            tensor = torch.from_numpy(chw).unsqueeze(0)
            with torch.no_grad():
                logits = self.model(tensor)
                probs = torch.softmax(logits, dim=1).squeeze(0).numpy()

            prob_map = {name: round(float(p), 4) for name, p in zip(self.class_names, probs)}
            best_idx = int(np.argmax(probs))
            pred_label = self.class_names[best_idx]
            confidence = float(probs[best_idx])

            if confidence >= 0.75:
                uncertainty = "Higher model confidence (still requires your confirmation)"
            elif confidence >= 0.55:
                uncertainty = "Moderate confidence — review carefully before confirming"
            else:
                uncertainty = "Low confidence / uncertain — please rely on your own assessment"

            suggested_concerns: list[str] = []
            if pred_label != "Minimal / Clear" and confidence >= 0.50:
                suggested_concerns.append("Acne / Pimples")

            explanation = (
                f"Visual analysis ({self.arch}) observed '{pred_label}' with "
                f"{confidence * 100:.1f}% model probability based on surface texture and visible lesion patterns."
            )

            return SkinImageAnalysisResult(
                success=True,
                predicted_observation=pred_label,
                confidence=round(confidence, 4),
                uncertainty_level=uncertainty,
                class_probabilities=prob_map,
                suggested_concerns=suggested_concerns,
                explanation=explanation,
                model_arch=self.arch,
            )
        except Exception as exc:
            return SkinImageAnalysisResult(
                success=False,
                error_message=f"Image analysis could not complete: {exc}. You may continue with Manual Skin Assessment.",
            )
