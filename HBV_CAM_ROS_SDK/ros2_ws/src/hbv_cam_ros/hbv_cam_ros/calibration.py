from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import yaml
from sensor_msgs.msg import CameraInfo


def _matrix(values: list[float], rows: int, cols: int) -> np.ndarray:
    array = np.asarray(values, dtype=np.float64)
    if array.size != rows * cols:
        raise ValueError(f"Expected {rows * cols} values, got {array.size}")
    return array.reshape(rows, cols)


def _flat(values: np.ndarray) -> list[float]:
    return [float(item) for item in values.reshape(-1)]


@dataclass
class CameraCalibration:
    k: np.ndarray
    d: np.ndarray
    r: np.ndarray
    p: np.ndarray
    distortion_model: str = "plumb_bob"

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "CameraCalibration":
        return cls(
            k=_matrix(payload.get("camera_matrix", []), 3, 3),
            d=np.asarray(payload.get("distortion_coefficients", []), dtype=np.float64),
            r=_matrix(payload.get("rectification_matrix", []), 3, 3),
            p=_matrix(payload.get("projection_matrix", []), 3, 4),
            distortion_model=str(payload.get("distortion_model", "plumb_bob")),
        )

    def to_camera_info(self, width: int, height: int, frame_id: str) -> CameraInfo:
        msg = CameraInfo()
        msg.header.frame_id = frame_id
        msg.width = int(width)
        msg.height = int(height)
        msg.distortion_model = self.distortion_model
        msg.d = [float(item) for item in self.d.reshape(-1)]
        msg.k = _flat(self.k)
        msg.r = _flat(self.r)
        msg.p = _flat(self.p)
        return msg


class StereoCalibration:
    def __init__(
        self,
        width: int,
        height: int,
        left: CameraCalibration | None = None,
        right: CameraCalibration | None = None,
        baseline_m: float = 0.0,
        q: np.ndarray | None = None,
        quality: dict[str, Any] | None = None,
    ) -> None:
        self.width = width
        self.height = height
        self.left = left
        self.right = right
        self.baseline_m = float(baseline_m)
        self.q = q
        self.quality = quality or {}
        self._left_map: tuple[np.ndarray, np.ndarray] | None = None
        self._right_map: tuple[np.ndarray, np.ndarray] | None = None

    @property
    def is_calibrated(self) -> bool:
        return self.left is not None and self.right is not None and self.baseline_m > 0.0

    @property
    def focal_px(self) -> float:
        if self.left is None:
            return 0.0
        return float(self.left.p[0, 0] or self.left.k[0, 0])

    @classmethod
    def empty(cls, width: int, height: int) -> "StereoCalibration":
        return cls(width=width, height=height)

    @classmethod
    def load(cls, path: str | Path, expected_width: int, expected_height: int) -> "StereoCalibration":
        payload = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        width = int(payload.get("image_width", expected_width))
        height = int(payload.get("image_height", expected_height))
        left = CameraCalibration.from_dict(payload["left"])
        right = CameraCalibration.from_dict(payload["right"])
        stereo = payload.get("stereo", {})
        baseline_m = float(stereo.get("baseline_m", 0.0))
        if baseline_m <= 0.0 and right.p[0, 0] != 0.0:
            baseline_m = abs(float(right.p[0, 3] / right.p[0, 0]))
        q_values = stereo.get("Q", [])
        q = _matrix(q_values, 4, 4) if q_values else None
        return cls(
            width=width,
            height=height,
            left=left,
            right=right,
            baseline_m=baseline_m,
            q=q,
            quality=payload.get("quality", {}),
        )

    def camera_info(self, side: str, frame_id: str, stamp: Any | None = None) -> CameraInfo:
        calibration = self.left if side == "left" else self.right
        if calibration is None:
            msg = CameraInfo()
            msg.header.frame_id = frame_id
            msg.width = int(self.width)
            msg.height = int(self.height)
        else:
            msg = calibration.to_camera_info(self.width, self.height, frame_id)
        if stamp is not None:
            msg.header.stamp = stamp
        return msg

    def prepare_rectification_maps(self, frame_shape: tuple[int, int]) -> None:
        if self.left is None or self.right is None:
            return
        height, width = frame_shape
        image_size = (width, height)
        self._left_map = cv2.initUndistortRectifyMap(
            self.left.k,
            self.left.d,
            self.left.r,
            self.left.p,
            image_size,
            cv2.CV_32FC1,
        )
        self._right_map = cv2.initUndistortRectifyMap(
            self.right.k,
            self.right.d,
            self.right.r,
            self.right.p,
            image_size,
            cv2.CV_32FC1,
        )

    def rectify(self, left_bgr: np.ndarray, right_bgr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        if self._left_map is None or self._right_map is None:
            self.prepare_rectification_maps(left_bgr.shape[:2])
        if self._left_map is None or self._right_map is None:
            raise RuntimeError("Stereo calibration is not available")
        left_rect = cv2.remap(left_bgr, self._left_map[0], self._left_map[1], cv2.INTER_LINEAR)
        right_rect = cv2.remap(right_bgr, self._right_map[0], self._right_map[1], cv2.INTER_LINEAR)
        return left_rect, right_rect

