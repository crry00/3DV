#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "${ROOT}/scripts/env.sh"

with_imu=false
if [[ "${1:-}" == "--imu" ]]; then
  with_imu=true
fi

rs-enumerate-devices --compact | tee "${ROOT}/results/realsense_device.txt"

args=(
  camera_namespace:=camera
  camera_name:=camera
  enable_color:=true
  enable_depth:=true
  enable_infra1:=true
  enable_infra2:=true
  enable_sync:=true
  align_depth.enable:=true
  pointcloud.enable:=true
  enable_rgbd:=true
  publish_tf:=true
  tf_publish_rate:=15.0
  rgb_camera.color_profile:=640,480,30
  depth_module.depth_profile:=640,480,30
  depth_module.infra_profile:=640,480,30
)

if [[ "${with_imu}" == true ]]; then
  args+=(enable_gyro:=true enable_accel:=true unite_imu_method:=2 gyro_fps:=200 accel_fps:=100)
else
  args+=(enable_gyro:=false enable_accel:=false)
fi

ros2 launch realsense2_camera rs_launch.py "${args[@]}"
