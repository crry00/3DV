#!/usr/bin/env bash
set -eo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_ROOT="$(cd "${ROOT}/.." && pwd)"
OUT_DIR="${1:-${ROOT}/results/default_yaml_validation}"
CONFIG="${2:-${ROOT}/config/hbv_cam_ros_sdk.example.yaml}"

source /opt/ros/jazzy/setup.bash
source "${ROOT}/ros2_ws/install/setup.bash"

mkdir -p "${OUT_DIR}"
ros2 launch hbv_cam_ros hbv_cam.launch.py config:="${CONFIG}" > "${OUT_DIR}/launch.log" 2>&1 &
launch_pid=$!

cleanup() {
  kill "${launch_pid}" >/dev/null 2>&1 || true
  wait "${launch_pid}" >/dev/null 2>&1 || true
}
trap cleanup EXIT

sleep 5
ros2 topic list | sort > "${OUT_DIR}/topics.txt"
timeout 8 ros2 topic hz /hbv_cam/left/image_raw --window 10 > "${OUT_DIR}/left_hz.txt" || true
timeout 8 ros2 topic hz /hbv_cam/right/image_raw --window 10 > "${OUT_DIR}/right_hz.txt" || true
timeout 5 ros2 topic echo --once /hbv_cam/left/camera_info > "${OUT_DIR}/left_camera_info_once.yaml" || true
timeout 5 ros2 topic echo --once /hbv_cam/right/camera_info > "${OUT_DIR}/right_camera_info_once.yaml" || true

required_topics=(
  /hbv_cam/left/image_raw
  /hbv_cam/right/image_raw
  /hbv_cam/left/camera_info
  /hbv_cam/right/camera_info
)

missing=0
for topic in "${required_topics[@]}"; do
  if ! grep -qx "${topic}" "${OUT_DIR}/topics.txt"; then
    printf 'Missing topic: %s\n' "${topic}" >&2
    missing=1
  fi
done

if [[ "${missing}" -ne 0 ]]; then
  exit 1
fi

printf 'Default YAML validation outputs: %s\n' "${OUT_DIR}"

