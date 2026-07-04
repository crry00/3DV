#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_ROOT="$(cd "${ROOT}/.." && pwd)"
source "${PROJECT_ROOT}/realsense_slam/scripts/env.sh"

out_dir="${1:-${ROOT}/results/sample_ros2_pair}"
mkdir -p "${out_dir}" "${ROOT}/logs"

args=(
  camera_namespace:=camera
  camera_name:=camera
  enable_color:=true
  enable_depth:=true
  enable_infra1:=false
  enable_infra2:=false
  enable_sync:=true
  align_depth.enable:=true
  pointcloud.enable:=false
  enable_rgbd:=true
  publish_tf:=true
  rgb_camera.color_profile:=640,480,30
  depth_module.depth_profile:=640,480,30
  enable_gyro:=false
  enable_accel:=false
)

ros2 launch realsense2_camera rs_launch.py "${args[@]}" \
  > "${ROOT}/logs/realsense_capture_launch.log" 2>&1 &
launch_pid=$!

cleanup() {
  if kill -0 "${launch_pid}" >/dev/null 2>&1; then
    kill "${launch_pid}" >/dev/null 2>&1 || true
    wait "${launch_pid}" >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT

sleep 8
python3 "${ROOT}/scripts/capture_realsense_ros2_pair.py" --out-dir "${out_dir}"
