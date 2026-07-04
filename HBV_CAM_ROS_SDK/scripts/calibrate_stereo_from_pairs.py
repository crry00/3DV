#!/usr/bin/env python3
"""Run checkerboard stereo calibration and export the HBV ROS SDK stereo YAML."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--left-dir", required=True)
    parser.add_argument("--right-dir", required=True)
    parser.add_argument("--pattern-cols", type=int, required=True, help="Checkerboard inner-corner columns")
    parser.add_argument("--pattern-rows", type=int, required=True, help="Checkerboard inner-corner rows")
    parser.add_argument("--square-size-m", type=float, required=True)
    parser.add_argument("--output", default="HBV_CAM_ROS_SDK/config/hbv_stereo_calibration.yaml")
    parser.add_argument("--report", default="HBV_CAM_ROS_SDK/results/stereo_calibration_report.json")
    parser.add_argument("--min-valid-pairs", type=int, default=15)
    return parser.parse_args()


def list_images(path: Path) -> list[Path]:
    suffixes = {".png", ".jpg", ".jpeg", ".bmp"}
    return [item for item in sorted(path.iterdir()) if item.suffix.lower() in suffixes]


def object_points(pattern_cols: int, pattern_rows: int, square_size_m: float) -> np.ndarray:
    points = np.zeros((pattern_cols * pattern_rows, 3), np.float32)
    grid = np.mgrid[0:pattern_cols, 0:pattern_rows].T.reshape(-1, 2)
    points[:, :2] = grid * square_size_m
    return points


def detect_corners(image_path: Path, pattern_size: tuple[int, int]) -> tuple[bool, np.ndarray | None, tuple[int, int]]:
    image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise FileNotFoundError(image_path)
    ok, corners = cv2.findChessboardCorners(
        image,
        pattern_size,
        flags=cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE,
    )
    if not ok or corners is None:
        return False, None, image.shape[::-1]
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-4)
    refined = cv2.cornerSubPix(image, corners, (11, 11), (-1, -1), criteria)
    return True, refined, image.shape[::-1]


def matrix_list(matrix: np.ndarray) -> list[float]:
    return [float(item) for item in matrix.reshape(-1)]


def rms_reprojection_error(
    objpoints: list[np.ndarray],
    imgpoints: list[np.ndarray],
    rvecs: tuple[np.ndarray, ...],
    tvecs: tuple[np.ndarray, ...],
    k: np.ndarray,
    d: np.ndarray,
) -> float:
    total_error = 0.0
    total_points = 0
    for obj, img, rvec, tvec in zip(objpoints, imgpoints, rvecs, tvecs):
        projected, _ = cv2.projectPoints(obj, rvec, tvec, k, d)
        error = cv2.norm(img, projected, cv2.NORM_L2)
        total_error += error * error
        total_points += len(obj)
    return float(np.sqrt(total_error / max(total_points, 1)))


def rectified_vertical_error(
    left_points: list[np.ndarray],
    right_points: list[np.ndarray],
    k_left: np.ndarray,
    d_left: np.ndarray,
    k_right: np.ndarray,
    d_right: np.ndarray,
    r1: np.ndarray,
    r2: np.ndarray,
    p1: np.ndarray,
    p2: np.ndarray,
) -> dict[str, float]:
    errors = []
    for left, right in zip(left_points, right_points):
        left_rect = cv2.undistortPoints(left, k_left, d_left, R=r1, P=p1)
        right_rect = cv2.undistortPoints(right, k_right, d_right, R=r2, P=p2)
        errors.extend(np.abs(left_rect[:, 0, 1] - right_rect[:, 0, 1]).tolist())
    values = np.asarray(errors, dtype=np.float64)
    return {
        "mean": float(np.mean(values)),
        "median": float(np.median(values)),
        "max": float(np.max(values)),
    }


def main() -> int:
    args = parse_args()
    left_images = list_images(Path(args.left_dir))
    right_images = list_images(Path(args.right_dir))
    if len(left_images) != len(right_images):
        raise SystemExit(f"left/right image count mismatch: {len(left_images)} vs {len(right_images)}")

    pattern_size = (args.pattern_cols, args.pattern_rows)
    obj_template = object_points(args.pattern_cols, args.pattern_rows, args.square_size_m)
    objpoints: list[np.ndarray] = []
    left_points: list[np.ndarray] = []
    right_points: list[np.ndarray] = []
    rejected: list[dict[str, str]] = []
    image_size: tuple[int, int] | None = None

    for left_path, right_path in zip(left_images, right_images):
        ok_left, corners_left, size_left = detect_corners(left_path, pattern_size)
        ok_right, corners_right, size_right = detect_corners(right_path, pattern_size)
        if size_left != size_right:
            rejected.append({"left": str(left_path), "right": str(right_path), "reason": "image size mismatch"})
            continue
        image_size = size_left
        if not ok_left or not ok_right or corners_left is None or corners_right is None:
            rejected.append({"left": str(left_path), "right": str(right_path), "reason": "corner detection failed"})
            continue
        objpoints.append(obj_template.copy())
        left_points.append(corners_left)
        right_points.append(corners_right)

    if image_size is None:
        raise SystemExit("No readable image pairs found.")
    if len(objpoints) < args.min_valid_pairs:
        raise SystemExit(f"Need at least {args.min_valid_pairs} valid pairs, got {len(objpoints)}")

    left_rms_raw, k_left, d_left, rvecs_left, tvecs_left = cv2.calibrateCamera(
        objpoints,
        left_points,
        image_size,
        None,
        None,
    )
    right_rms_raw, k_right, d_right, rvecs_right, tvecs_right = cv2.calibrateCamera(
        objpoints,
        right_points,
        image_size,
        None,
        None,
    )
    flags = cv2.CALIB_FIX_INTRINSIC
    stereo_rms, k_left, d_left, k_right, d_right, r, t, e, f = cv2.stereoCalibrate(
        objpoints,
        left_points,
        right_points,
        k_left,
        d_left,
        k_right,
        d_right,
        image_size,
        flags=flags,
    )
    r1, r2, p1, p2, q, _roi1, _roi2 = cv2.stereoRectify(k_left, d_left, k_right, d_right, image_size, r, t)
    vertical_error = rectified_vertical_error(left_points, right_points, k_left, d_left, k_right, d_right, r1, r2, p1, p2)
    left_rms = rms_reprojection_error(objpoints, left_points, rvecs_left, tvecs_left, k_left, d_left)
    right_rms = rms_reprojection_error(objpoints, right_points, rvecs_right, tvecs_right, k_right, d_right)
    baseline_m = float(np.linalg.norm(t))

    output_payload: dict[str, Any] = {
        "image_width": int(image_size[0]),
        "image_height": int(image_size[1]),
        "left": {
            "camera_matrix": matrix_list(k_left),
            "distortion_model": "plumb_bob",
            "distortion_coefficients": matrix_list(d_left),
            "rectification_matrix": matrix_list(r1),
            "projection_matrix": matrix_list(p1),
        },
        "right": {
            "camera_matrix": matrix_list(k_right),
            "distortion_model": "plumb_bob",
            "distortion_coefficients": matrix_list(d_right),
            "rectification_matrix": matrix_list(r2),
            "projection_matrix": matrix_list(p2),
        },
        "stereo": {
            "R": matrix_list(r),
            "T": matrix_list(t),
            "baseline_m": baseline_m,
            "Q": matrix_list(q),
        },
        "quality": {
            "left_rms": float(left_rms),
            "left_rms_raw": float(left_rms_raw),
            "right_rms": float(right_rms),
            "right_rms_raw": float(right_rms_raw),
            "stereo_rms": float(stereo_rms),
            "rectified_vertical_error_px_mean": vertical_error["mean"],
            "rectified_vertical_error_px_median": vertical_error["median"],
            "rectified_vertical_error_px_max": vertical_error["max"],
            "valid_pairs": int(len(objpoints)),
            "rejected_pairs": int(len(rejected)),
            "pattern_cols": int(args.pattern_cols),
            "pattern_rows": int(args.pattern_rows),
            "square_size_m": float(args.square_size_m),
        },
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(yaml.safe_dump(output_payload, sort_keys=False), encoding="utf-8")

    report = {
        "output": str(output),
        "image_size": image_size,
        "valid_pairs": len(objpoints),
        "rejected": rejected,
        "quality": output_payload["quality"],
    }
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["quality"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

