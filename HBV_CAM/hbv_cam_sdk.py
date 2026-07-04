#!/usr/bin/env python3
"""Minimal UVC wrapper for the HBVCAM stereo module."""

from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np


DEFAULT_VENDOR_ID = "1bcf"
DEFAULT_MODEL_ID = "0b15"
DEFAULT_FOURCC = "MJPG"
DEFAULT_WIDTH = 1280
DEFAULT_HEIGHT = 480
DEFAULT_FPS = 30


@dataclass
class VideoDevice:
    path: str
    name: str
    vendor_id: str = ""
    model_id: str = ""
    serial: str = ""
    capabilities: str = ""
    devlinks: list[str] | None = None

    @property
    def stable_path(self) -> str:
        links = self.devlinks or []
        by_id = [item for item in links if item.startswith("/dev/v4l/by-id/")]
        return by_id[0] if by_id else self.path

    @property
    def is_capture(self) -> bool:
        return ":capture:" in self.capabilities

    @property
    def is_hbv_candidate(self) -> bool:
        id_match = self.vendor_id.lower() == DEFAULT_VENDOR_ID and self.model_id.lower() == DEFAULT_MODEL_ID
        text = f"{self.name} {self.serial} {' '.join(self.devlinks or [])}".lower()
        text_match = any(token in text for token in ["hbv", "styt", "usb_camera", "usb camera"])
        return self.is_capture and (id_match or text_match)


def _udev_properties(path: str) -> dict[str, str]:
    try:
        result = subprocess.run(
            ["udevadm", "info", "--query=property", f"--name={path}"],
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
    except FileNotFoundError:
        return {}
    props: dict[str, str] = {}
    for line in result.stdout.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        props[key] = value
    return props


def list_video_devices() -> list[VideoDevice]:
    devices: list[VideoDevice] = []
    for node in sorted(Path("/sys/class/video4linux").glob("video*")):
        name_path = node / "name"
        dev_path = f"/dev/{node.name}"
        name = name_path.read_text(encoding="utf-8", errors="replace").strip() if name_path.exists() else ""
        props = _udev_properties(dev_path)
        devices.append(
            VideoDevice(
                path=dev_path,
                name=name,
                vendor_id=props.get("ID_VENDOR_ID", props.get("ID_USB_VENDOR_ID", "")),
                model_id=props.get("ID_MODEL_ID", props.get("ID_USB_MODEL_ID", "")),
                serial=props.get("ID_SERIAL", props.get("ID_USB_SERIAL", "")),
                capabilities=props.get("ID_V4L_CAPABILITIES", ""),
                devlinks=props.get("DEVLINKS", "").split() or [],
            )
        )
    return devices


def find_hbv_device(preferred: str | None = None) -> VideoDevice:
    devices = list_video_devices()
    if preferred:
        for device in devices:
            links = device.devlinks or []
            if preferred == device.path or preferred in links:
                return device
        return VideoDevice(path=preferred, name="preferred device")

    candidates = [device for device in devices if device.is_hbv_candidate]
    if not candidates:
        raise RuntimeError("No HBV/UVC stereo capture device found")
    return candidates[0]


def fourcc_code(value: str) -> int:
    if len(value) != 4:
        raise ValueError(f"FOURCC must be 4 characters, got {value!r}")
    return cv2.VideoWriter_fourcc(*value)


def decode_fourcc(value: float) -> str:
    raw = int(value)
    chars = [chr((raw >> 8 * i) & 0xFF) for i in range(4)]
    return "".join(chars)


class HBVStereoCamera:
    """OpenCV/V4L2 based access to side-by-side HBVCAM frames."""

    def __init__(
        self,
        device: str | None = None,
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
        fps: int = DEFAULT_FPS,
        fourcc: str = DEFAULT_FOURCC,
    ) -> None:
        self.device_info = find_hbv_device(device)
        self.path = self.device_info.stable_path
        self.width = width
        self.height = height
        self.fps = fps
        self.fourcc = fourcc
        self.capture: cv2.VideoCapture | None = None

    def open(self) -> None:
        cap = cv2.VideoCapture(self.path, cv2.CAP_V4L2)
        cap.set(cv2.CAP_PROP_FOURCC, fourcc_code(self.fourcc))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        cap.set(cv2.CAP_PROP_FPS, self.fps)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not cap.isOpened():
            raise RuntimeError(f"Could not open camera: {self.path}")
        self.capture = cap

    def close(self) -> None:
        if self.capture is not None:
            self.capture.release()
            self.capture = None

    def __enter__(self) -> "HBVStereoCamera":
        self.open()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def actual_settings(self) -> dict[str, Any]:
        if self.capture is None:
            return {}
        return {
            "width": int(self.capture.get(cv2.CAP_PROP_FRAME_WIDTH)),
            "height": int(self.capture.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            "fps": float(self.capture.get(cv2.CAP_PROP_FPS)),
            "fourcc": decode_fourcc(self.capture.get(cv2.CAP_PROP_FOURCC)),
        }

    def read_frame(self, warmup: int = 2) -> np.ndarray:
        if self.capture is None:
            raise RuntimeError("Camera is not open")
        frame = None
        for _ in range(max(1, warmup + 1)):
            ok, frame = self.capture.read()
            if not ok:
                frame = None
        if frame is None:
            raise RuntimeError(f"Camera opened but no frame was read: {self.path}")
        return frame

    def read_stereo(self, warmup: int = 2) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        frame = self.read_frame(warmup=warmup)
        left, right = split_side_by_side(frame)
        return frame, left, right


def split_side_by_side(frame: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if frame.ndim != 3:
        raise ValueError(f"Expected color side-by-side frame, got shape {frame.shape}")
    height, width = frame.shape[:2]
    if width % 2 != 0:
        raise ValueError(f"Side-by-side frame width must be even, got {width}")
    half = width // 2
    left = frame[:, :half].copy()
    right = frame[:, half:].copy()
    if left.shape[:2] != right.shape[:2]:
        raise ValueError(f"Split produced mismatched left/right shapes: {left.shape}, {right.shape}")
    return left, right


def compute_sgbm_disparity(
    left_bgr: np.ndarray,
    right_bgr: np.ndarray,
    num_disparities: int = 128,
    block_size: int = 5,
) -> np.ndarray:
    if num_disparities % 16 != 0:
        num_disparities = ((num_disparities // 16) + 1) * 16
    block_size = max(3, block_size | 1)
    left_gray = cv2.cvtColor(left_bgr, cv2.COLOR_BGR2GRAY)
    right_gray = cv2.cvtColor(right_bgr, cv2.COLOR_BGR2GRAY)
    matcher = cv2.StereoSGBM_create(
        minDisparity=0,
        numDisparities=num_disparities,
        blockSize=block_size,
        P1=8 * block_size * block_size,
        P2=32 * block_size * block_size,
        disp12MaxDiff=1,
        uniquenessRatio=8,
        speckleWindowSize=80,
        speckleRange=2,
        preFilterCap=63,
        mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY,
    )
    disparity = matcher.compute(left_gray, right_gray).astype(np.float32) / 16.0
    disparity[disparity <= 0.0] = np.nan
    return disparity


def disparity_to_depth_m(disparity_px: np.ndarray, focal_px: float, baseline_m: float) -> np.ndarray:
    if focal_px <= 0 or baseline_m <= 0:
        raise ValueError("focal_px and baseline_m must be positive")
    depth = (focal_px * baseline_m) / disparity_px
    depth[~np.isfinite(depth)] = np.nan
    return depth.astype(np.float32)


def colorize_float_image(image: np.ndarray) -> np.ndarray:
    valid = image[np.isfinite(image)]
    if valid.size == 0:
        norm = np.zeros(image.shape, dtype=np.uint8)
    else:
        lo, hi = np.percentile(valid, [2, 98])
        if hi <= lo:
            hi = lo + 1.0
        norm = np.nan_to_num(np.clip((image - lo) / (hi - lo), 0.0, 1.0), nan=0.0)
        norm = (norm * 255.0).astype(np.uint8)
    return cv2.applyColorMap(norm, cv2.COLORMAP_TURBO)


def save_json(path: str | Path, payload: dict[str, Any]) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def device_dicts() -> list[dict[str, Any]]:
    return [asdict(device) | {"stable_path": device.stable_path, "is_capture": device.is_capture} for device in list_video_devices()]
