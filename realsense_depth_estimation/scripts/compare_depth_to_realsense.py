#!/usr/bin/env python3
"""Compare a relative monocular depth map with RealSense metric depth."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from depth_utils import (
    colorize_depth,
    compute_metrics,
    ensure_parent,
    fit_affine_prediction,
    load_depth_m,
    save_depth_png,
    save_json,
    valid_depth_mask,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prediction", required=True, help="Relative depth .npy from run_depth_anything_onnx.py")
    parser.add_argument("--realsense-depth", required=True, help="RealSense depth .npy/.png")
    parser.add_argument("--out-dir", default=str(ROOT / "results" / "depth_compare"))
    parser.add_argument("--depth-scale", type=float, default=0.001, help="Scale for uint depth images")
    parser.add_argument("--min-depth", type=float, default=0.2)
    parser.add_argument("--max-depth", type=float, default=6.0)
    parser.add_argument("--stride", type=int, default=2, help="Subsample stride for fitting/evaluation")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    prediction = np.load(args.prediction).astype(np.float32)
    target = load_depth_m(args.realsense_depth, scale=args.depth_scale)
    if prediction.shape != target.shape:
        prediction = cv2.resize(prediction, (target.shape[1], target.shape[0]), interpolation=cv2.INTER_CUBIC)

    mask = valid_depth_mask(target, args.min_depth, args.max_depth) & np.isfinite(prediction)
    if args.stride > 1:
        stride_mask = np.zeros(mask.shape, dtype=bool)
        stride_mask[:: args.stride, :: args.stride] = True
        mask &= stride_mask

    fit = fit_affine_prediction(prediction, target, mask)
    fitted = fit["fitted_depth_m"]
    eval_mask = valid_depth_mask(target, args.min_depth, args.max_depth) & np.isfinite(fitted)
    metrics = compute_metrics(fitted, target, eval_mask)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    np.save(str(out_dir / "fitted_depth_m.npy"), fitted)
    save_depth_png(out_dir / "fitted_depth_raw_mm.png", fitted)
    cv2.imwrite(str(ensure_parent(out_dir / "fitted_depth_color.png")), colorize_depth(fitted, eval_mask))
    cv2.imwrite(str(ensure_parent(out_dir / "realsense_depth_color.png")), colorize_depth(target, eval_mask))

    save_json(
        out_dir / "metrics.json",
        {
            "prediction": str(args.prediction),
            "realsense_depth": str(args.realsense_depth),
            "fit": {key: value for key, value in fit.items() if key != "fitted_depth_m"},
            "metrics": metrics,
            "valid_depth_range_m": [args.min_depth, args.max_depth],
            "note": "Metric depth is obtained by affine fitting relative monocular output to RealSense depth.",
        },
    )
    print(f"Saved comparison metrics to {out_dir / 'metrics.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
