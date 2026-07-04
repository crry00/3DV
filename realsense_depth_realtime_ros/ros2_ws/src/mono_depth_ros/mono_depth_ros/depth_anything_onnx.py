from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import onnxruntime as ort


@dataclass
class InferenceResult:
    relative_depth: np.ndarray
    timings_ms: dict[str, float]
    providers: list[str]


def colorize_depth(depth: np.ndarray) -> np.ndarray:
    finite = np.isfinite(depth)
    values = depth[finite]
    if values.size == 0:
        norm = np.zeros(depth.shape, dtype=np.uint8)
    else:
        lo, hi = np.percentile(values, [2, 98])
        if hi <= lo:
            hi = lo + 1.0
        norm = np.nan_to_num(np.clip((depth - lo) / (hi - lo), 0.0, 1.0), nan=0.0)
        norm = (norm * 255.0).astype(np.uint8)
    return cv2.applyColorMap(norm, cv2.COLORMAP_TURBO)


class DepthAnythingOnnx:
    """ONNX Runtime wrapper for Depth Anything V2 exported with pixel_values input."""

    def __init__(
        self,
        model_path: str | Path,
        input_size: int = 518,
        provider: str = "",
        intra_op_num_threads: int = 0,
    ) -> None:
        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(self.model_path)
        options = ort.SessionOptions()
        if intra_op_num_threads > 0:
            options.intra_op_num_threads = intra_op_num_threads
        providers = [provider, "CPUExecutionProvider"] if provider else ["CPUExecutionProvider"]
        self.session = ort.InferenceSession(str(self.model_path), sess_options=options, providers=providers)
        self.input = self.session.get_inputs()[0]
        self.input_name = self.input.name
        self.input_size = self._resolve_input_size(input_size)

    def _resolve_input_size(self, fallback: int) -> int:
        shape = self.input.shape
        if len(shape) == 4 and isinstance(shape[2], int) and shape[2] > 0:
            return int(shape[2])
        return int(fallback)

    @property
    def providers(self) -> list[str]:
        return list(self.session.get_providers())

    def preprocess(self, image_bgr: np.ndarray) -> np.ndarray:
        rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        resized = cv2.resize(
            rgb,
            (self.input_size, self.input_size),
            interpolation=cv2.INTER_CUBIC,
        ).astype(np.float32)
        resized /= 255.0
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        normalized = (resized - mean) / std
        return np.transpose(normalized, (2, 0, 1))[None, :, :, :].astype(np.float32)

    def infer(self, image_bgr: np.ndarray) -> InferenceResult:
        t0 = time.perf_counter()
        tensor = self.preprocess(image_bgr)
        t1 = time.perf_counter()
        outputs = self.session.run(None, {self.input_name: tensor})
        t2 = time.perf_counter()
        prediction = np.asarray(outputs[0]).squeeze().astype(np.float32)
        if prediction.shape[:2] != image_bgr.shape[:2]:
            prediction = cv2.resize(
                prediction,
                (image_bgr.shape[1], image_bgr.shape[0]),
                interpolation=cv2.INTER_CUBIC,
            )
        t3 = time.perf_counter()
        timings = {
            "preprocess_ms": (t1 - t0) * 1000.0,
            "inference_ms": (t2 - t1) * 1000.0,
            "postprocess_ms": (t3 - t2) * 1000.0,
            "total_ms": (t3 - t0) * 1000.0,
        }
        return InferenceResult(prediction.astype(np.float32), timings, self.providers)


def depth_u16_to_m(depth: np.ndarray, scale: float = 0.001) -> np.ndarray:
    if depth.ndim == 3:
        depth = depth[:, :, 0]
    if np.issubdtype(depth.dtype, np.integer):
        return depth.astype(np.float32) * float(scale)
    return depth.astype(np.float32)


def fit_affine_depth(
    prediction: np.ndarray,
    target_m: np.ndarray,
    min_depth_m: float,
    max_depth_m: float,
    stride: int = 4,
) -> dict[str, Any]:
    if prediction.shape != target_m.shape:
        prediction = cv2.resize(prediction, (target_m.shape[1], target_m.shape[0]), interpolation=cv2.INTER_CUBIC)
    mask = (
        np.isfinite(prediction)
        & np.isfinite(target_m)
        & (target_m >= min_depth_m)
        & (target_m <= max_depth_m)
    )
    if stride > 1:
        stride_mask = np.zeros(mask.shape, dtype=bool)
        stride_mask[::stride, ::stride] = True
        mask &= stride_mask
    valid = int(mask.sum())
    if valid < 100:
        return {"valid_pixels": valid}
    pred = prediction[mask].astype(np.float64)
    target = target_m[mask].astype(np.float64)
    design = np.stack([pred, np.ones_like(pred)], axis=1)
    coeff, *_ = np.linalg.lstsq(design, target, rcond=None)
    fitted = prediction.astype(np.float32) * float(coeff[0]) + float(coeff[1])
    eval_mask = (
        np.isfinite(fitted)
        & np.isfinite(target_m)
        & (target_m >= min_depth_m)
        & (target_m <= max_depth_m)
    )
    error = fitted[eval_mask].astype(np.float64) - target_m[eval_mask].astype(np.float64)
    target_eval = target_m[eval_mask].astype(np.float64)
    return {
        "valid_pixels": int(eval_mask.sum()),
        "fit_pixels": valid,
        "scale": float(coeff[0]),
        "shift": float(coeff[1]),
        "mae_m": float(np.mean(np.abs(error))),
        "rmse_m": float(np.sqrt(np.mean(error**2))),
        "abs_rel": float(np.mean(np.abs(error) / np.maximum(target_eval, 1e-6))),
    }
