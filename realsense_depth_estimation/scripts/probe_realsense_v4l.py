#!/usr/bin/env python3
"""Probe RealSense V4L2 streams and optionally save a frame."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2


ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--indices", nargs="*", type=int, default=list(range(0, 8)))
    parser.add_argument("--out-dir", default=str(ROOT / "results" / "v4l_probe"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for index in args.indices:
        cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
        record = {"index": index, "opened": bool(cap.isOpened()), "read": False}
        if cap.isOpened():
            ok, frame = cap.read()
            record["read"] = bool(ok)
            if ok:
                record["shape"] = list(frame.shape)
                frame_path = out_dir / f"video{index}_frame.png"
                cv2.imwrite(str(frame_path), frame)
                record["frame_path"] = str(frame_path)
        cap.release()
        records.append(record)
    (out_dir / "probe.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(records, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
