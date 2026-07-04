#!/usr/bin/env bash
set -euo pipefail

ROS_DISTRO="${ROS_DISTRO:-jazzy}"
sudo apt-get update
sudo apt-get install -y \
  "ros-${ROS_DISTRO}-realsense2-camera" \
  "ros-${ROS_DISTRO}-realsense2-camera-msgs" \
  "ros-${ROS_DISTRO}-realsense2-description" \
  "ros-${ROS_DISTRO}-librealsense2" \
  "ros-${ROS_DISTRO}-rtabmap-ros" \
  "ros-${ROS_DISTRO}-rtabmap-demos" \
  "ros-${ROS_DISTRO}-imu-filter-madgwick" \
  "ros-${ROS_DISTRO}-image-pipeline" \
  "ros-${ROS_DISTRO}-rmw-cyclonedds-cpp" \
  "ros-${ROS_DISTRO}-tf-transformations" \
  "ros-${ROS_DISTRO}-tf2-tools" \
  "ros-${ROS_DISTRO}-image-transport-plugins" \
  "ros-${ROS_DISTRO}-compressed-image-transport" \
  python3-rosdep python3-vcstool python3-pip \
  wget curl unzip tar jq git-lfs \
  libeigen3-dev libboost-all-dev libceres-dev libsuitesparse-dev \
  libopencv-dev libpcl-dev libgoogle-glog-dev libgflags-dev \
  libglew-dev libgtk-3-dev libssl-dev

sudo usermod -aG video "$USER"
echo "System packages installed. Log out and back in if group membership changed."
