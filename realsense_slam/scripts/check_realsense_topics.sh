#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "${ROOT}/scripts/env.sh"

out="${ROOT}/results/realsense_rgbd_topic_check.txt"
{
  echo "TOPICS"
  ros2 topic list | sort | grep -E "camera|tf" || true
  echo "HZ_COLOR"
  timeout 6 ros2 topic hz /camera/camera/color/image_raw --window 20 || true
  echo "HZ_DEPTH"
  timeout 6 ros2 topic hz /camera/camera/depth/image_rect_raw --window 20 || true
  echo "HZ_INFRA1"
  timeout 6 ros2 topic hz /camera/camera/infra1/image_rect_raw --window 20 || true
  echo "HZ_IMU"
  timeout 6 ros2 topic hz /camera/camera/imu --window 50 || true
} | tee "${out}"
