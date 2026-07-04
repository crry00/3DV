#!/usr/bin/env python3
"""Capture synchronized left/right calibration pairs from the HBVCAM module."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import yaml


def find_repo_root() -> Path:
    for candidate in [Path.cwd(), *Path(__file__).resolve().parents]:
        if (candidate / "HBV_CAM" / "hbv_cam_sdk.py").exists():
            return candidate
    raise RuntimeError("Run from repository root or keep this script inside the 3DV repository.")


ROOT = find_repo_root()
sys.path.insert(0, str(ROOT / "HBV_CAM"))

from hbv_cam_sdk import DEFAULT_FOURCC, DEFAULT_FPS, DEFAULT_HEIGHT, DEFAULT_WIDTH, HBVStereoCamera


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="")
    parser.add_argument("--width", type=int, default=DEFAULT_WIDTH)
    parser.add_argument("--height", type=int, default=DEFAULT_HEIGHT)
    parser.add_argument("--fps", type=int, default=DEFAULT_FPS)
    parser.add_argument("--fourcc", default=DEFAULT_FOURCC)
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--out-dir", default="HBV_CAM_ROS_SDK/calibration/datasets/latest")
    parser.add_argument("--pattern-cols", type=int, default=9)
    parser.add_argument("--pattern-rows", type=int, default=6)
    parser.add_argument("--square-size-m", type=float, default=0.025)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    out_dir = ROOT / args.out_dir
    left_dir = out_dir / "left"
    right_dir = out_dir / "right"
    left_dir.mkdir(parents=True, exist_ok=True)
    right_dir.mkdir(parents=True, exist_ok=True)

    board = {
        "type": "checkerboard",
        "pattern_cols": args.pattern_cols,
        "pattern_rows": args.pattern_rows,
        "square_size_m": args.square_size_m,
    }
    (out_dir / "board.yaml").write_text(yaml.safe_dump(board, sort_keys=False), encoding="utf-8")

    records = []
    with HBVStereoCamera(
        device=args.device or None,
        width=args.width,
        height=args.height,
        fps=args.fps,
        fourcc=args.fourcc,
    ) as camera:
        for index in range(args.count):
            frame, left, right = camera.read_stereo(warmup=2 if index == 0 else 0)
            stem = f"{index + 1:06d}"
            side_path = out_dir / f"{stem}_side_by_side.png"
            left_path = left_dir / f"{stem}.png"
            right_path = right_dir / f"{stem}.png"
            cv2.imwrite(str(side_path), frame)
            cv2.imwrite(str(left_path), left)
            cv2.imwrite(str(right_path), right)
            records.append(
                {
                    "index": index + 1,
                    "side_by_side": str(side_path.relative_to(ROOT)),
                    "left": str(left_path.relative_to(ROOT)),
                    "right": str(right_path.relative_to(ROOT)),
                    "timestamp_s": time.time(),
                }
            )
            print(f"Captured {stem}: {left_path} {right_path}")
            if index + 1 < args.count:
                time.sleep(args.interval)

    meta = {
        "camera": {
            "device": args.device or "auto",
            "width": args.width,
            "height": args.height,
            "fps": args.fps,
            "fourcc": args.fourcc,
        },
        "board": board,
        "pairs": records,
    }
    (out_dir / "dataset_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

