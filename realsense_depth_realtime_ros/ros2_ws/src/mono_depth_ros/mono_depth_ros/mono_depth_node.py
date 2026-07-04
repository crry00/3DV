from __future__ import annotations

import json
import time
from pathlib import Path

import rclpy
from cv_bridge import CvBridge
from message_filters import ApproximateTimeSynchronizer, Subscriber
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String

from mono_depth_ros.depth_anything_onnx import (
    DepthAnythingOnnx,
    colorize_depth,
    depth_u16_to_m,
    fit_affine_depth,
)


def declare(node: Node, name: str, default):
    return node.declare_parameter(name, default).value


def resolve_existing_path(path_value: str) -> Path:
    path = Path(path_value).expanduser()
    if path.is_absolute():
        return path

    search_roots = [Path.cwd(), *Path(__file__).resolve().parents]
    seen: set[Path] = set()
    for root in search_roots:
        candidate = (root / path).resolve()
        if candidate in seen:
            continue
        seen.add(candidate)
        if candidate.exists():
            return candidate
    return (Path.cwd() / path).resolve()


class MonoDepthNode(Node):
    def __init__(self) -> None:
        super().__init__("mono_depth_ros")
        self.bridge = CvBridge()

        self.model_path = str(declare(self, "model.path", ""))
        self.model_name = str(declare(self, "model.name", "depth_anything_v2_small"))
        self.input_size = int(declare(self, "model.input_size", 518))
        self.provider = str(declare(self, "model.provider", ""))
        self.intra_op_threads = int(declare(self, "model.intra_op_num_threads", 0))

        self.color_topic = str(declare(self, "input.color_topic", "/camera/camera/color/image_raw"))
        self.depth_topic = str(declare(self, "input.depth_topic", "/camera/camera/aligned_depth_to_color/image_raw"))
        self.depth_scale = float(declare(self, "input.depth_scale", 0.001))
        self.queue_size = int(declare(self, "sync.queue_size", 8))
        self.slop = float(declare(self, "sync.slop", 0.08))
        self.process_every_n = max(1, int(declare(self, "runtime.process_every_n", 1)))
        self.log_every_n = max(1, int(declare(self, "runtime.log_every_n", 10)))
        self.compare_every_n = max(1, int(declare(self, "runtime.compare_every_n", 5)))

        self.out_color_topic = str(declare(self, "output.color_topic", "/mono_depth/color/image_raw"))
        self.out_network_depth_topic = str(declare(self, "output.network_depth_topic", "/mono_depth/network_depth"))
        self.out_network_depth_color_topic = str(declare(self, "output.network_depth_color_topic", "/mono_depth/network_depth_color"))
        self.out_realsense_depth_topic = str(declare(self, "output.realsense_depth_topic", "/mono_depth/realsense_depth"))
        self.out_stats_topic = str(declare(self, "output.stats_topic", "/mono_depth/stats"))

        self.min_depth_m = float(declare(self, "compare.min_depth_m", 0.2))
        self.max_depth_m = float(declare(self, "compare.max_depth_m", 6.0))
        self.compare_stride = int(declare(self, "compare.stride", 4))

        if not self.model_path:
            raise RuntimeError("model.path must be set")
        self.model_path = str(resolve_existing_path(self.model_path))
        self.model = DepthAnythingOnnx(
            self.model_path,
            input_size=self.input_size,
            provider=self.provider,
            intra_op_num_threads=self.intra_op_threads,
        )
        self.get_logger().info(
            f"Loaded {self.model_name}: {self.model_path}, providers={self.model.providers}, "
            f"input_size={self.model.input_size}"
        )

        self.pub_color = self.create_publisher(Image, self.out_color_topic, 10)
        self.pub_network_depth = self.create_publisher(Image, self.out_network_depth_topic, 10)
        self.pub_network_depth_color = self.create_publisher(Image, self.out_network_depth_color_topic, 10)
        self.pub_realsense_depth = self.create_publisher(Image, self.out_realsense_depth_topic, 10)
        self.pub_stats = self.create_publisher(String, self.out_stats_topic, 10)

        self.color_sub = Subscriber(self, Image, self.color_topic)
        self.depth_sub = Subscriber(self, Image, self.depth_topic)
        self.sync = ApproximateTimeSynchronizer(
            [self.color_sub, self.depth_sub],
            queue_size=self.queue_size,
            slop=self.slop,
        )
        self.sync.registerCallback(self.callback)
        self.frame_count = 0
        self.processed_count = 0
        self.t0 = time.perf_counter()

    def _image_msg(self, image, encoding: str, source_msg: Image) -> Image:
        msg = self.bridge.cv2_to_imgmsg(image, encoding=encoding)
        msg.header = source_msg.header
        return msg

    def callback(self, color_msg: Image, depth_msg: Image) -> None:
        self.frame_count += 1
        if (self.frame_count - 1) % self.process_every_n != 0:
            return

        color_bgr = self.bridge.imgmsg_to_cv2(color_msg, desired_encoding="bgr8")
        depth_raw = self.bridge.imgmsg_to_cv2(depth_msg, desired_encoding="passthrough")
        depth_m = depth_u16_to_m(depth_raw, scale=self.depth_scale)

        result = self.model.infer(color_bgr)
        self.processed_count += 1
        now = time.perf_counter()
        elapsed = max(now - self.t0, 1e-6)
        effective_fps = self.processed_count / elapsed

        self.pub_color.publish(self._image_msg(color_bgr, "bgr8", color_msg))
        self.pub_network_depth.publish(self._image_msg(result.relative_depth, "32FC1", color_msg))
        self.pub_network_depth_color.publish(self._image_msg(colorize_depth(result.relative_depth), "bgr8", color_msg))
        self.pub_realsense_depth.publish(self._image_msg(depth_m.astype("float32"), "32FC1", depth_msg))

        compare = {}
        if self.processed_count % self.compare_every_n == 0:
            compare = fit_affine_depth(
                result.relative_depth,
                depth_m,
                self.min_depth_m,
                self.max_depth_m,
                stride=self.compare_stride,
            )

        stats = {
            "model": self.model_name,
            "frame": self.frame_count,
            "processed": self.processed_count,
            "effective_fps": effective_fps,
            **result.timings_ms,
            "compare": compare,
        }
        msg = String()
        msg.data = json.dumps(stats, ensure_ascii=False)
        self.pub_stats.publish(msg)
        if self.processed_count % self.log_every_n == 0:
            self.get_logger().info(
                "model=%s processed=%d fps=%.2f inference=%.1fms total=%.1fms compare=%s"
                % (
                    self.model_name,
                    self.processed_count,
                    effective_fps,
                    result.timings_ms["inference_ms"],
                    result.timings_ms["total_ms"],
                    compare,
                )
            )


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    node = MonoDepthNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
