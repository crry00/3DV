#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROS_DISTRO="${ROS_DISTRO:-jazzy}"
mkdir -p "${ROOT}/apt_pkgs" "${ROOT}/local_overlay"

packages=(
  "ros-${ROS_DISTRO}-librealsense2"
  "ros-${ROS_DISTRO}-realsense2-camera-msgs"
  "ros-${ROS_DISTRO}-realsense2-description"
  "ros-${ROS_DISTRO}-realsense2-camera"
  "ros-${ROS_DISTRO}-rtabmap"
  "ros-${ROS_DISTRO}-rtabmap-conversions"
  "ros-${ROS_DISTRO}-rtabmap-demos"
  "ros-${ROS_DISTRO}-rtabmap-examples"
  "ros-${ROS_DISTRO}-rtabmap-launch"
  "ros-${ROS_DISTRO}-rtabmap-msgs"
  "ros-${ROS_DISTRO}-rtabmap-odom"
  "ros-${ROS_DISTRO}-rtabmap-python"
  "ros-${ROS_DISTRO}-rtabmap-rviz-plugins"
  "ros-${ROS_DISTRO}-rtabmap-slam"
  "ros-${ROS_DISTRO}-rtabmap-sync"
  "ros-${ROS_DISTRO}-rtabmap-util"
  "ros-${ROS_DISTRO}-rtabmap-viz"
  "ros-${ROS_DISTRO}-apriltag-msgs"
  "ros-${ROS_DISTRO}-gtsam"
  "ros-${ROS_DISTRO}-libg2o"
  "ros-${ROS_DISTRO}-libpointmatcher"
  "ros-${ROS_DISTRO}-pcl-ros"
  "ros-${ROS_DISTRO}-pcl-conversions"
  "ros-${ROS_DISTRO}-laser-geometry"
  "ros-${ROS_DISTRO}-image-geometry"
  "ros-${ROS_DISTRO}-imu-filter-madgwick"
  "ros-${ROS_DISTRO}-image-pipeline"
  "ros-${ROS_DISTRO}-rmw-cyclonedds-cpp"
  "ros-${ROS_DISTRO}-tf-transformations"
  "ros-${ROS_DISTRO}-tf2-tools"
  "ros-${ROS_DISTRO}-image-transport-plugins"
  "ros-${ROS_DISTRO}-compressed-image-transport"
)

cd "${ROOT}/apt_pkgs"
apt-get download "${packages[@]}"
for deb in ./*.deb; do
  dpkg-deb -x "${deb}" "${ROOT}/local_overlay"
done

echo "Local ROS overlay extracted to ${ROOT}/local_overlay"
echo "Use: source ${ROOT}/scripts/env.sh"
