#!/usr/bin/env bash
set -eo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_ROOT="$(cd "${ROOT}/.." && pwd)"
OUT_DIR="${1:-${ROOT}/results/realtime_small_validation}"
CONFIG="${2:-${ROOT}/config/mono_depth.small.yaml}"

source "${PROJECT_ROOT}/realsense_slam/scripts/env.sh"
set +u
source "${ROOT}/ros2_ws/install/setup.bash"

mkdir -p "${OUT_DIR}"

realsense_args=(
  camera_namespace:=camera
  camera_name:=camera
  enable_color:=true
  enable_depth:=true
  enable_infra1:=false
  enable_infra2:=false
  enable_sync:=true
  align_depth.enable:=true
  pointcloud.enable:=false
  enable_rgbd:=false
  publish_tf:=false
  rgb_camera.color_profile:=640,480,30
  depth_module.depth_profile:=640,480,30
  enable_gyro:=false
  enable_accel:=false
)

ros2 launch realsense2_camera rs_launch.py "${realsense_args[@]}" > "${OUT_DIR}/realsense_launch.log" 2>&1 &
rs_pid=$!
ros2 launch mono_depth_ros mono_depth.launch.py config:="${CONFIG}" > "${OUT_DIR}/mono_depth_launch.log" 2>&1 &
depth_pid=$!

cleanup() {
  kill "${depth_pid}" >/dev/null 2>&1 || true
  kill "${rs_pid}" >/dev/null 2>&1 || true
  wait "${depth_pid}" >/dev/null 2>&1 || true
  wait "${rs_pid}" >/dev/null 2>&1 || true
}
trap cleanup EXIT

sleep 10
ros2 topic list | sort > "${OUT_DIR}/topics.txt"
timeout 10 ros2 topic hz /mono_depth/network_depth --window 10 > "${OUT_DIR}/network_depth_hz.txt" || true
timeout 10 ros2 topic hz /mono_depth/realsense_depth --window 10 > "${OUT_DIR}/realsense_depth_hz.txt" || true
timeout 5 ros2 topic echo --once --full-length /mono_depth/stats > "${OUT_DIR}/stats_once.yaml" || true
timeout 5 ros2 topic echo --once /mono_depth/network_depth --field height > "${OUT_DIR}/network_depth_height.txt" || true
timeout 5 ros2 topic echo --once /mono_depth/network_depth --field width > "${OUT_DIR}/network_depth_width.txt" || true

required_topics=(
  /mono_depth/color/image_raw
  /mono_depth/network_depth
  /mono_depth/network_depth_color
  /mono_depth/realsense_depth
  /mono_depth/stats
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

clean_ansi() {
  perl -pe 's{\e\[[0-9;?]*[ -/]*[@-~]}{}g; s/[ \t\r]+$//'
}

redact_realsense_log() {
  perl -pe '
    s/(Device with serial number )\S+/$1<redacted>/g;
    s/(Device Serial No:\s*)\S+/$1<redacted>/g;
    s#/sys/devices/\S+#<device-path>#g;
    s#/home/robotlab/\S+#<local-path>#g;
  '
}

sed -n '1,120p' "${OUT_DIR}/mono_depth_launch.log" | clean_ansi > "${OUT_DIR}/mono_depth_launch_summary.txt"
sed -n '1,120p' "${OUT_DIR}/realsense_launch.log" | clean_ansi | redact_realsense_log > "${OUT_DIR}/realsense_launch_summary.txt"
printf 'Realtime validation outputs: %s\n' "${OUT_DIR}"
