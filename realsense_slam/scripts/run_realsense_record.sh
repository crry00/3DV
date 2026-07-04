#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "${ROOT}/scripts/env.sh"

stamp="$(date +%Y%m%d_%H%M%S)"
out="${ROOT}/datasets/recordings/d435i_${stamp}"
mkdir -p "$(dirname "${out}")"

ros2 bag record -o "${out}" \
  /camera/camera/color/image_raw \
  /camera/camera/color/camera_info \
  /camera/camera/depth/image_rect_raw \
  /camera/camera/depth/camera_info \
  /camera/camera/infra1/image_rect_raw \
  /camera/camera/infra1/camera_info \
  /camera/camera/infra2/image_rect_raw \
  /camera/camera/infra2/camera_info \
  /camera/camera/imu \
  /tf /tf_static
