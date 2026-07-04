#!/usr/bin/env python3
"""Capture a side-by-side HBVCAM frame and split it into left/right images."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import cv2


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hbv_cam_sdk import DEFAULT_FOURCC, DEFAULT_FPS, DEFAULT_HEIGHT, DEFAULT_WIDTH, HBVStereoCamera


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="")
    parser.add_argument("--width", type=int, default=DEFAULT_WIDTH)
    parser.add_argument("--height", type=int, default=DEFAULT_HEIGHT)
    parser.add_argument("--fps", type=int, default=DEFAULT_FPS)
    parser.add_argument("--fourcc", default=DEFAULT_FOURCC)
    parser.add_argument("--out-dir", default=str(ROOT / "results" / "capture"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with HBVStereoCamera(
        device=args.device or None,
        width=args.width,
        height=args.height,
        fps=args.fps,
        fourcc=args.fourcc,
    ) as camera:
        frame, left, right = camera.read_stereo(warmup=4)
        stamp = time.strftime("%Y%m%d_%H%M%S")
        raw_path = out_dir / f"{stamp}_side_by_side.png"
        left_path = out_dir / f"{stamp}_left.png"
        right_path = out_dir / f"{stamp}_right.png"
        cv2.imwrite(str(raw_path), frame)
        cv2.imwrite(str(left_path), left)
        cv2.imwrite(str(right_path), right)
        meta = {
            "opened_path": camera.path,
            "device": camera.device_info.__dict__,
            "actual": camera.actual_settings(),
            "frame_shape": list(frame.shape),
            "left_shape": list(left.shape),
            "right_shape": list(right.shape),
            "layout": "side_by_side_left_then_right",
            "outputs": {
                "side_by_side": str(raw_path),
                "left": str(left_path),
                "right": str(right_path),
            },
        }
    (out_dir / f"{stamp}_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
