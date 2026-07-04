#!/usr/bin/env python3
"""Benchmark registered ONNX depth models on one RGB/depth pair."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "realsense_depth_realtime_ros" / "ros2_ws" / "src" / "mono_depth_ros"
sys.path.insert(0, str(PKG))

from mono_depth_ros.depth_anything_onnx import DepthAnythingOnnx, fit_affine_depth


REGISTRY = ROOT / "realsense_depth_realtime_ros" / "config" / "model_registry.json"


def load_registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))["models"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True)
    parser.add_argument("--realsense-depth", default="")
    parser.add_argument("--model", action="append", help="Model key. Repeatable. Defaults to all existing.")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--warmup", type=int, default=1)
    parser.add_argument("--provider", default="")
    parser.add_argument("--output", default="realsense_depth_realtime_ros/results/model_benchmark.json")
    return parser.parse_args()


def load_depth_m(path: str) -> np.ndarray:
    if path.endswith(".npy"):
        return np.load(path).astype(np.float32)
    raw = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if raw is None:
        raise FileNotFoundError(path)
    if raw.ndim == 3:
        raw = raw[:, :, 0]
    if np.issubdtype(raw.dtype, np.integer):
        return raw.astype(np.float32) * 0.001
    return raw.astype(np.float32)


def main() -> int:
    args = parse_args()
    image = cv2.imread(args.image, cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(args.image)
    depth_m = load_depth_m(args.realsense_depth) if args.realsense_depth else None
    registry = load_registry()
    selected = args.model or sorted(registry)
    results = []

    for name in selected:
        if name not in registry:
            raise SystemExit(f"Unknown model {name}")
        info = registry[name]
        model_path = ROOT / info["path"]
        if not model_path.exists():
            print(f"{name}: missing {model_path}, skip")
            continue
        model = DepthAnythingOnnx(
            model_path,
            input_size=int(info.get("input_size", 518)),
            provider=args.provider,
        )
        for _ in range(args.warmup):
            model.infer(image)
        timings = []
        last = None
        for _ in range(args.runs):
            last = model.infer(image)
            timings.append(last.timings_ms)
        summary = {
            "model": name,
            "path": str(model_path),
            "providers": model.providers,
            "runs": args.runs,
            "mean_preprocess_ms": float(np.mean([item["preprocess_ms"] for item in timings])),
            "mean_inference_ms": float(np.mean([item["inference_ms"] for item in timings])),
            "mean_postprocess_ms": float(np.mean([item["postprocess_ms"] for item in timings])),
            "mean_total_ms": float(np.mean([item["total_ms"] for item in timings])),
        }
        if depth_m is not None and last is not None:
            summary["compare"] = fit_affine_depth(last.relative_depth, depth_m, 0.2, 6.0, stride=4)
        results.append(summary)
        print(json.dumps(summary, ensure_ascii=False, indent=2))

    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
