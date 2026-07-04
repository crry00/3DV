#!/usr/bin/env python3
"""Shared utilities for RealSense depth-estimation validation."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np


def ensure_parent(path: str | Path) -> Path:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    return output


def save_json(path: str | Path, payload: dict[str, Any]) -> None:
    output = ensure_parent(path)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_image(path: str | Path, flags: int = cv2.IMREAD_UNCHANGED) -> np.ndarray:
    image = cv2.imread(str(path), flags)
    if image is None:
        raise FileNotFoundError(f"Could not read image: {path}")
    return image


def load_depth_m(path: str | Path, scale: float = 0.001) -> np.ndarray:
    input_path = Path(path)
    if input_path.suffix == ".npy":
        depth = np.load(str(input_path)).astype(np.float32)
    else:
        raw = read_image(input_path, cv2.IMREAD_UNCHANGED)
        if raw.ndim == 3:
            raw = raw[:, :, 0]
        if np.issubdtype(raw.dtype, np.integer):
            depth = raw.astype(np.float32) * scale
        else:
            depth = raw.astype(np.float32)
    return depth


def valid_depth_mask(depth_m: np.ndarray, min_depth: float, max_depth: float) -> np.ndarray:
    return np.isfinite(depth_m) & (depth_m >= min_depth) & (depth_m <= max_depth)


def fit_affine_prediction(prediction: np.ndarray, target_m: np.ndarray, mask: np.ndarray) -> dict[str, Any]:
    pred = prediction[mask].astype(np.float64)
    target = target_m[mask].astype(np.float64)
    if pred.size < 100:
        raise ValueError(f"Need at least 100 valid pixels, got {pred.size}")

    design = np.stack([pred, np.ones_like(pred)], axis=1)
    coeff, *_ = np.linalg.lstsq(design, target, rcond=None)
    fitted = prediction.astype(np.float32) * float(coeff[0]) + float(coeff[1])

    return {
        "scale": float(coeff[0]),
        "shift": float(coeff[1]),
        "valid_pixels": int(pred.size),
        "fitted_depth_m": fitted.astype(np.float32),
    }


def compute_metrics(prediction_m: np.ndarray, target_m: np.ndarray, mask: np.ndarray) -> dict[str, float | int]:
    pred = prediction_m[mask].astype(np.float64)
    target = target_m[mask].astype(np.float64)
    eps = 1e-6
    error = pred - target
    ratio = np.maximum(pred / np.maximum(target, eps), target / np.maximum(pred, eps))

    metrics: dict[str, float | int] = {
        "valid_pixels": int(pred.size),
        "mae_m": float(np.mean(np.abs(error))),
        "rmse_m": float(math.sqrt(np.mean(error**2))),
        "abs_rel": float(np.mean(np.abs(error) / np.maximum(target, eps))),
        "delta_1_25": float(np.mean(ratio < 1.25)),
        "delta_1_25_2": float(np.mean(ratio < 1.25**2)),
        "delta_1_25_3": float(np.mean(ratio < 1.25**3)),
    }

    try:
        from scipy.stats import spearmanr

        corr = spearmanr(pred, target).correlation
        metrics["spearman"] = float(corr) if corr is not None else float("nan")
    except Exception:
        metrics["spearman"] = float("nan")

    return metrics


def colorize_depth(depth: np.ndarray, mask: np.ndarray | None = None) -> np.ndarray:
    values = depth[np.isfinite(depth)] if mask is None else depth[mask & np.isfinite(depth)]
    if values.size == 0:
        norm = np.zeros(depth.shape, dtype=np.uint8)
    else:
        lo, hi = np.percentile(values, [2, 98])
        if hi <= lo:
            hi = lo + 1.0
        norm = np.clip((depth - lo) / (hi - lo), 0.0, 1.0)
        norm = (norm * 255.0).astype(np.uint8)
    return cv2.applyColorMap(norm, cv2.COLORMAP_TURBO)


def save_depth_png(path: str | Path, depth_m: np.ndarray, scale: float = 1000.0) -> None:
    output = ensure_parent(path)
    raw = np.clip(depth_m * scale, 0, np.iinfo(np.uint16).max).astype(np.uint16)
    if not cv2.imwrite(str(output), raw):
        raise RuntimeError(f"Failed to write {output}")
