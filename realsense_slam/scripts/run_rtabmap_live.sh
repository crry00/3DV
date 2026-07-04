#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "${ROOT}/scripts/env.sh"
mkdir -p "${ROOT}/results/rtabmap"

ros2 launch rtabmap_launch rtabmap.launch.py \
  frame_id:=camera_link \
  subscribe_rgb:=true \
  subscribe_depth:=true \
  subscribe_rgbd:=false \
  rgb_topic:=/camera/camera/color/image_raw \
  depth_topic:=/camera/camera/aligned_depth_to_color/image_raw \
  camera_info_topic:=/camera/camera/color/camera_info \
  approx_sync:=true \
  approx_sync_max_interval:="${RTABMAP_SYNC_MAX_INTERVAL:-0.05}" \
  qos:=2 \
  visual_odometry:=true \
  odom_args:="${RTABMAP_ODOM_ARGS:---Odom/MinInliers 10 --Vis/MaxFeatures 1200 --Kp/MaxDepth 4.0 --Odom/ResetCountdown 1}" \
  rtabmap_viz:="${RTABMAP_VIZ:-false}" \
  rviz:="${RTABMAP_RVIZ:-false}" \
  database_path:="${ROOT}/results/rtabmap/d435i_live.db" \
  rtabmap_args:="--delete_db_on_start"
