#!/usr/bin/env python3
"""Probe the HBVCAM UVC stereo camera and save one frame."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hbv_cam_sdk import DEFAULT_FOURCC, DEFAULT_FPS, DEFAULT_HEIGHT, DEFAULT_WIDTH, HBVStereoCamera, device_dicts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="")
    parser.add_argument("--width", type=int, default=DEFAULT_WIDTH)
    parser.add_argument("--height", type=int, default=DEFAULT_HEIGHT)
    parser.add_argument("--fps", type=int, default=DEFAULT_FPS)
    parser.add_argument("--fourcc", default=DEFAULT_FOURCC)
    parser.add_argument("--out-dir", default=str(ROOT / "results" / "probe"))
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
        frame, left, right = camera.read_stereo()
        cv2.imwrite(str(out_dir / "frame_side_by_side.png"), frame)
        cv2.imwrite(str(out_dir / "left.png"), left)
        cv2.imwrite(str(out_dir / "right.png"), right)
        payload = {
            "devices": device_dicts(),
            "selected_device": camera.device_info.__dict__,
            "opened_path": camera.path,
            "requested": {
                "width": args.width,
                "height": args.height,
                "fps": args.fps,
                "fourcc": args.fourcc,
            },
            "actual": camera.actual_settings(),
            "frame_shape": list(frame.shape),
            "left_shape": list(left.shape),
            "right_shape": list(right.shape),
            "outputs": {
                "frame": str(out_dir / "frame_side_by_side.png"),
                "left": str(out_dir / "left.png"),
                "right": str(out_dir / "right.png"),
            },
        }

    (out_dir / "probe.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
