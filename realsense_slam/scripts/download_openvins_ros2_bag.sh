#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
out="${ROOT}/datasets/raw/openvins_ros2"
mkdir -p "${out}"

cat <<'MSG'
OpenVINS publishes its V1_01_easy ROS 2 bag through Google Drive:
https://drive.google.com/file/d/1LFrdiMU6UBjtFfXPHzjJ4L7iDIXcdhvh/view

If browser login is not needed, install gdown in user space and run:
  python3 -m pip install --user gdown
  python3 -m gdown --folder --remaining-ok --output datasets/raw/openvins_ros2 1LFrdiMU6UBjtFfXPHzjJ4L7iDIXcdhvh

If Google blocks automated download, download it manually into:
  datasets/raw/openvins_ros2/V1_01_easy
MSG
