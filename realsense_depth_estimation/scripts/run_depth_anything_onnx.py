#!/usr/bin/env python3
"""Run Depth Anything V2 ONNX on one RGB image."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from depth_utils import colorize_depth, ensure_parent, save_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=str(ROOT / "models" / "depth_anything_v2_small.onnx"))
    parser.add_argument("--image", required=True)
    parser.add_argument("--out-dir", default=str(ROOT / "results" / "depth_anything_output"))
    parser.add_argument("--input-size", type=int, default=518)
    parser.add_argument("--provider", default="", help="Optional ONNX Runtime provider, e.g. CUDAExecutionProvider")
    return parser.parse_args()


def preprocess(image_bgr: np.ndarray, size: int) -> np.ndarray:
    rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, (size, size), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    normalized = (resized - mean) / std
    return np.transpose(normalized, (2, 0, 1))[None, :, :, :].astype(np.float32)


def main() -> int:
    args = parse_args()
    try:
        import onnxruntime as ort
    except Exception as exc:
        print(f"Missing onnxruntime: {exc}", file=sys.stderr)
        print("Install example: python3 -m pip install --user onnxruntime", file=sys.stderr)
        return 2

    image = cv2.imread(args.image, cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(args.image)
    model = Path(args.model)
    if not model.exists():
        print(f"Missing model: {model}", file=sys.stderr)
        print("Run scripts/download_depth_anything_v2_onnx.py first.", file=sys.stderr)
        return 2

    providers = None
    if args.provider:
        providers = [args.provider, "CPUExecutionProvider"]

    session = ort.InferenceSession(str(model), providers=providers)
    input_meta = session.get_inputs()[0]
    input_name = input_meta.name
    input_shape = input_meta.shape
    input_size = args.input_size
    if len(input_shape) == 4 and isinstance(input_shape[2], int) and input_shape[2] > 0:
        input_size = int(input_shape[2])

    tensor = preprocess(image, input_size)
    started = time.perf_counter()
    outputs = session.run(None, {input_name: tensor})
    elapsed = time.perf_counter() - started

    prediction = np.asarray(outputs[0]).squeeze().astype(np.float32)
    if prediction.shape[:2] != image.shape[:2]:
        prediction = cv2.resize(prediction, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_CUBIC)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path = out_dir / "relative_depth.npy"
    color_path = out_dir / "relative_depth_color.png"
    meta_path = out_dir / "inference_meta.json"

    np.save(str(raw_path), prediction)
    cv2.imwrite(str(ensure_parent(color_path)), colorize_depth(prediction))
    save_json(
        meta_path,
        {
            "model": str(model),
            "image": str(args.image),
            "input_name": input_name,
            "input_shape": [str(item) for item in input_shape],
            "input_size": input_size,
            "providers": session.get_providers(),
            "elapsed_s": elapsed,
            "output_shape": list(prediction.shape),
            "output_min": float(np.nanmin(prediction)),
            "output_max": float(np.nanmax(prediction)),
        },
    )
    print(f"Saved ONNX depth output to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
