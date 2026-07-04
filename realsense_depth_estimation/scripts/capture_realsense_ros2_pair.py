#!/usr/bin/env python3
"""Capture one aligned RealSense RGB/depth pair from ROS 2 topics."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from depth_utils import ensure_parent, save_json


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--color-topic", default="/camera/camera/color/image_raw")
    parser.add_argument("--depth-topic", default="/camera/camera/aligned_depth_to_color/image_raw")
    parser.add_argument("--out-dir", default=str(ROOT / "results" / "sample_ros2_pair"))
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--max-dt", type=float, default=0.08, help="Maximum RGB/depth timestamp delta in seconds")
    return parser.parse_args()


def ros_time_to_float(stamp: object) -> float:
    return float(stamp.sec) + float(stamp.nanosec) * 1e-9


def main() -> int:
    args = parse_args()
    try:
        import rclpy
        from cv_bridge import CvBridge
        from sensor_msgs.msg import Image
    except Exception as exc:
        print(f"Missing ROS 2 Python dependencies: {exc}", file=sys.stderr)
        print("Run this through: source realsense_slam/scripts/env.sh", file=sys.stderr)
        return 2

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rclpy.init()
    node = rclpy.create_node("capture_realsense_ros2_pair")
    bridge = CvBridge()
    state: dict[str, tuple[float, np.ndarray, object] | None] = {"color": None, "depth": None}

    def color_cb(msg: Image) -> None:
        try:
            image = bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
        except Exception:
            image = bridge.imgmsg_to_cv2(msg)
        state["color"] = (ros_time_to_float(msg.header.stamp), image, msg)

    def depth_cb(msg: Image) -> None:
        image = bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
        state["depth"] = (ros_time_to_float(msg.header.stamp), image, msg)

    node.create_subscription(Image, args.color_topic, color_cb, 10)
    node.create_subscription(Image, args.depth_topic, depth_cb, 10)

    deadline = time.time() + args.timeout
    saved = False
    try:
        while time.time() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
            if state["color"] is None or state["depth"] is None:
                continue
            color_stamp, color, color_msg = state["color"]
            depth_stamp, depth, depth_msg = state["depth"]
            if abs(color_stamp - depth_stamp) > args.max_dt:
                continue

            rgb_path = out_dir / "rgb.png"
            depth_raw_path = out_dir / "depth_raw.png"
            depth_npy_path = out_dir / "depth_m.npy"
            meta_path = out_dir / "meta.json"

            depth_raw = depth
            if depth_raw.ndim == 3:
                depth_raw = depth_raw[:, :, 0]
            depth_raw = depth_raw.astype(np.float32 if np.issubdtype(depth_raw.dtype, np.floating) else depth_raw.dtype)

            if np.issubdtype(depth_raw.dtype, np.floating):
                depth_m = depth_raw.astype(np.float32)
                depth_png = np.clip(depth_m * 1000.0, 0, 65535).astype(np.uint16)
            else:
                depth_png = depth_raw.astype(np.uint16)
                depth_m = depth_png.astype(np.float32) * 0.001

            cv2.imwrite(str(ensure_parent(rgb_path)), color)
            cv2.imwrite(str(ensure_parent(depth_raw_path)), depth_png)
            np.save(str(depth_npy_path), depth_m)

            save_json(
                meta_path,
                {
                    "color_topic": args.color_topic,
                    "depth_topic": args.depth_topic,
                    "color_stamp": color_stamp,
                    "depth_stamp": depth_stamp,
                    "timestamp_delta_s": abs(color_stamp - depth_stamp),
                    "color_shape": list(color.shape),
                    "depth_shape": list(depth_m.shape),
                    "depth_encoding": getattr(depth_msg, "encoding", ""),
                    "color_encoding": getattr(color_msg, "encoding", ""),
                    "depth_unit_assumption": "uint16 millimeters or float meters",
                },
            )
            saved = True
            print(f"Saved RGB/depth pair to {out_dir}")
            break
    finally:
        node.destroy_node()
        rclpy.shutdown()

    if not saved:
        print(
            f"Timed out waiting for synchronized frames on {args.color_topic} and {args.depth_topic}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
