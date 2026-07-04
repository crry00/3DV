#!/usr/bin/env python3
"""Compute an unrectified SGBM disparity map from a captured HBVCAM pair."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hbv_cam_sdk import colorize_float_image, compute_sgbm_disparity, disparity_to_depth_m


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--left", required=True)
    parser.add_argument("--right", required=True)
    parser.add_argument("--out-dir", default=str(ROOT / "results" / "depth"))
    parser.add_argument("--num-disparities", type=int, default=128)
    parser.add_argument("--block-size", type=int, default=5)
    parser.add_argument("--focal-px", type=float, default=0.0, help="Optional calibrated focal length in pixels")
    parser.add_argument("--baseline-m", type=float, default=0.0, help="Optional calibrated stereo baseline in meters")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    left = cv2.imread(args.left, cv2.IMREAD_COLOR)
    right = cv2.imread(args.right, cv2.IMREAD_COLOR)
    if left is None:
        raise FileNotFoundError(args.left)
    if right is None:
        raise FileNotFoundError(args.right)
    if left.shape != right.shape:
        raise ValueError(f"Left/right shape mismatch: {left.shape} vs {right.shape}")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    disparity = compute_sgbm_disparity(left, right, args.num_disparities, args.block_size)
    valid = np.isfinite(disparity)

    np.save(str(out_dir / "disparity_px.npy"), disparity)
    cv2.imwrite(str(out_dir / "disparity_color.png"), colorize_float_image(disparity))
    payload = {
        "left": args.left,
        "right": args.right,
        "left_shape": list(left.shape),
        "num_disparities": args.num_disparities,
        "block_size": args.block_size,
        "valid_disparity_pixels": int(valid.sum()),
        "valid_disparity_ratio": float(valid.mean()),
        "outputs": {
            "disparity_npy": str(out_dir / "disparity_px.npy"),
            "disparity_color": str(out_dir / "disparity_color.png"),
        },
        "calibration_note": "Metric depth requires calibrated focal length and baseline. Without calibration this output is disparity only.",
    }

    if args.focal_px > 0 and args.baseline_m > 0:
        depth = disparity_to_depth_m(disparity, args.focal_px, args.baseline_m)
        np.save(str(out_dir / "depth_m.npy"), depth)
        cv2.imwrite(str(out_dir / "depth_color.png"), colorize_float_image(depth))
        payload["outputs"]["depth_m"] = str(out_dir / "depth_m.npy")
        payload["outputs"]["depth_color"] = str(out_dir / "depth_color.png")
        payload["focal_px"] = args.focal_px
        payload["baseline_m"] = args.baseline_m

    (out_dir / "depth_meta.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
