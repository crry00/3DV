from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo, Image

from hbv_cam_ros.calibration import StereoCalibration
from hbv_cam_ros.sdk_loader import load_hbv_sdk


def _declare(node: Node, name: str, default: Any) -> Any:
    return node.declare_parameter(name, default).value


class HBVCamNode(Node):
    def __init__(self) -> None:
        super().__init__("hbv_cam_ros_sdk")
        self.bridge = CvBridge()

        self.repo_root = str(_declare(self, "repo_root", ""))
        self.sdk, self.resolved_repo_root = load_hbv_sdk(self.repo_root)

        self.device = str(_declare(self, "camera.device", ""))
        self.width = int(_declare(self, "camera.width", 1280))
        self.height = int(_declare(self, "camera.height", 480))
        self.fps = int(_declare(self, "camera.fps", 30))
        self.fourcc = str(_declare(self, "camera.fourcc", "MJPG"))
        self.left_frame_id = str(_declare(self, "camera.left_frame_id", "hbv_left_optical_frame"))
        self.right_frame_id = str(_declare(self, "camera.right_frame_id", "hbv_right_optical_frame"))

        self.publish_raw_left = bool(_declare(self, "publish.raw_left", True))
        self.publish_raw_right = bool(_declare(self, "publish.raw_right", True))
        self.publish_rectified_left = bool(_declare(self, "publish.rectified_left", False))
        self.publish_rectified_right = bool(_declare(self, "publish.rectified_right", False))
        self.publish_disparity = bool(_declare(self, "publish.disparity", False))
        self.publish_depth = bool(_declare(self, "publish.depth", False))

        self.topic_left_raw = str(_declare(self, "topics.left_raw", "/hbv_cam/left/image_raw"))
        self.topic_right_raw = str(_declare(self, "topics.right_raw", "/hbv_cam/right/image_raw"))
        self.topic_left_rect = str(_declare(self, "topics.left_rect", "/hbv_cam/left/image_rect"))
        self.topic_right_rect = str(_declare(self, "topics.right_rect", "/hbv_cam/right/image_rect"))
        self.topic_left_info = str(_declare(self, "topics.left_camera_info", "/hbv_cam/left/camera_info"))
        self.topic_right_info = str(_declare(self, "topics.right_camera_info", "/hbv_cam/right/camera_info"))
        self.topic_disparity = str(_declare(self, "topics.disparity", "/hbv_cam/disparity"))
        self.topic_depth = str(_declare(self, "topics.depth", "/hbv_cam/depth/image_raw"))

        self.calibration_path = str(_declare(self, "calibration.stereo_yaml", ""))
        self.require_calibration_for_depth = bool(_declare(self, "calibration.require_calibration_for_depth", True))
        self.publish_raw_without_calibration = bool(_declare(self, "calibration.publish_raw_without_calibration", True))
        self.allow_unrectified_disparity = bool(_declare(self, "calibration.allow_unrectified_disparity", False))
        self.allow_unrectified_depth = bool(_declare(self, "calibration.allow_unrectified_depth", False))

        self.num_disparities = int(_declare(self, "stereo_depth.num_disparities", 128))
        self.block_size = int(_declare(self, "stereo_depth.block_size", 5))
        self.depth_min_m = float(_declare(self, "stereo_depth.depth_min_m", 0.2))
        self.depth_max_m = float(_declare(self, "stereo_depth.depth_max_m", 10.0))
        self.fallback_focal_px = float(_declare(self, "stereo_depth.focal_px", 0.0))
        self.fallback_baseline_m = float(_declare(self, "stereo_depth.baseline_m", 0.0))

        self.calibration = self._load_calibration()
        self._configure_publish_modes()
        self._create_publishers()
        self.camera = self.sdk.HBVStereoCamera(
            device=self.device or None,
            width=self.width,
            height=self.height,
            fps=self.fps,
            fourcc=self.fourcc,
        )
        self.camera.open()
        self.get_logger().info(
            f"Opened HBV camera at {self.camera.path}, actual={self.camera.actual_settings()}, "
            f"repo_root={self.resolved_repo_root}"
        )

        timer_period = 1.0 / max(float(self.fps), 1.0)
        self.timer = self.create_timer(timer_period, self._timer_callback)

    def _load_calibration(self) -> StereoCalibration:
        split_width = self.width // 2
        split_height = self.height
        if not self.calibration_path:
            self.get_logger().warning("No stereo calibration YAML configured.")
            return StereoCalibration.empty(split_width, split_height)

        path = Path(self.calibration_path)
        if not path.is_absolute():
            path = self.resolved_repo_root / path
        if not path.exists():
            self.get_logger().warning(f"Stereo calibration YAML not found: {path}")
            return StereoCalibration.empty(split_width, split_height)

        calibration = StereoCalibration.load(path, split_width, split_height)
        if calibration.width != split_width or calibration.height != split_height:
            self.get_logger().warning(
                f"Calibration image size {calibration.width}x{calibration.height} "
                f"does not match stream split size {split_width}x{split_height}."
            )
        self.get_logger().info(
            f"Loaded stereo calibration: {path}, baseline={calibration.baseline_m:.6f}m, "
            f"quality={calibration.quality}"
        )
        return calibration

    def _configure_publish_modes(self) -> None:
        if self.calibration.is_calibrated:
            return

        if self.publish_rectified_left or self.publish_rectified_right:
            self.get_logger().warning("Rectified image publishing disabled because calibration is missing.")
            self.publish_rectified_left = False
            self.publish_rectified_right = False

        if self.publish_disparity and not self.allow_unrectified_disparity:
            self.get_logger().warning(
                "Disparity publishing disabled because calibration is missing. "
                "Set calibration.allow_unrectified_disparity=true only for smoke tests."
            )
            self.publish_disparity = False

        if self.publish_depth:
            can_depth = (
                self.calibration.is_calibrated
                or (
                    not self.require_calibration_for_depth
                    and self.allow_unrectified_depth
                    and self.fallback_focal_px > 0.0
                    and self.fallback_baseline_m > 0.0
                )
            )
            if not can_depth:
                self.get_logger().warning(
                    "Depth publishing disabled because calibrated focal/baseline are unavailable."
                )
                self.publish_depth = False

        if not self.calibration.is_calibrated and not self.publish_raw_without_calibration:
            raise RuntimeError("Calibration is missing and publish_raw_without_calibration=false.")

    def _create_publishers(self) -> None:
        qos = 10
        self.pub_left_raw = self.create_publisher(Image, self.topic_left_raw, qos) if self.publish_raw_left else None
        self.pub_right_raw = self.create_publisher(Image, self.topic_right_raw, qos) if self.publish_raw_right else None
        self.pub_left_rect = (
            self.create_publisher(Image, self.topic_left_rect, qos) if self.publish_rectified_left else None
        )
        self.pub_right_rect = (
            self.create_publisher(Image, self.topic_right_rect, qos) if self.publish_rectified_right else None
        )
        self.pub_left_info = self.create_publisher(CameraInfo, self.topic_left_info, qos)
        self.pub_right_info = self.create_publisher(CameraInfo, self.topic_right_info, qos)
        self.pub_disparity = self.create_publisher(Image, self.topic_disparity, qos) if self.publish_disparity else None
        self.pub_depth = self.create_publisher(Image, self.topic_depth, qos) if self.publish_depth else None

    def _image_msg(self, frame: np.ndarray, encoding: str, frame_id: str, stamp: Any) -> Image:
        msg = self.bridge.cv2_to_imgmsg(frame, encoding=encoding)
        msg.header.stamp = stamp
        msg.header.frame_id = frame_id
        return msg

    def _publish_info(self, stamp: Any) -> None:
        left_info = self.calibration.camera_info("left", self.left_frame_id, stamp)
        right_info = self.calibration.camera_info("right", self.right_frame_id, stamp)
        self.pub_left_info.publish(left_info)
        self.pub_right_info.publish(right_info)

    def _compute_disparity_inputs(self, left: np.ndarray, right: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        if self.calibration.is_calibrated:
            return self.calibration.rectify(left, right)
        return left, right

    def _compute_depth(self, disparity: np.ndarray) -> np.ndarray:
        if self.calibration.is_calibrated:
            focal_px = self.calibration.focal_px
            baseline_m = self.calibration.baseline_m
        else:
            focal_px = self.fallback_focal_px
            baseline_m = self.fallback_baseline_m
        depth = self.sdk.disparity_to_depth_m(disparity, focal_px, baseline_m)
        depth[(depth < self.depth_min_m) | (depth > self.depth_max_m)] = np.nan
        return depth.astype(np.float32)

    def _timer_callback(self) -> None:
        try:
            _frame, left, right = self.camera.read_stereo(warmup=0)
        except Exception as exc:
            self.get_logger().error(f"Failed to read HBV frame: {exc}")
            return

        stamp = self.get_clock().now().to_msg()
        if self.pub_left_raw is not None:
            self.pub_left_raw.publish(self._image_msg(left, "bgr8", self.left_frame_id, stamp))
        if self.pub_right_raw is not None:
            self.pub_right_raw.publish(self._image_msg(right, "bgr8", self.right_frame_id, stamp))
        self._publish_info(stamp)

        left_for_depth = left
        right_for_depth = right
        if self.pub_left_rect is not None or self.pub_right_rect is not None or self.pub_disparity is not None:
            try:
                left_for_depth, right_for_depth = self._compute_disparity_inputs(left, right)
            except Exception as exc:
                self.get_logger().error(f"Failed to rectify stereo pair: {exc}")
                return

        if self.pub_left_rect is not None:
            self.pub_left_rect.publish(self._image_msg(left_for_depth, "bgr8", self.left_frame_id, stamp))
        if self.pub_right_rect is not None:
            self.pub_right_rect.publish(self._image_msg(right_for_depth, "bgr8", self.right_frame_id, stamp))

        disparity = None
        if self.pub_disparity is not None or self.pub_depth is not None:
            disparity = self.sdk.compute_sgbm_disparity(
                left_for_depth,
                right_for_depth,
                num_disparities=self.num_disparities,
                block_size=self.block_size,
            )
        if self.pub_disparity is not None and disparity is not None:
            self.pub_disparity.publish(self._image_msg(disparity.astype(np.float32), "32FC1", self.left_frame_id, stamp))
        if self.pub_depth is not None and disparity is not None:
            depth = self._compute_depth(disparity)
            self.pub_depth.publish(self._image_msg(depth, "32FC1", self.left_frame_id, stamp))

    def destroy_node(self) -> bool:
        if hasattr(self, "camera"):
            self.camera.close()
        return super().destroy_node()


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    node = HBVCamNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

