#!/usr/bin/env bash

MONO_DEPTH_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_ROOT="$(cd "${MONO_DEPTH_ROOT}/.." && pwd)"

source "${PROJECT_ROOT}/realsense_slam/scripts/env.sh"

# colcon generated setup scripts read optional shell variables that may be
# unset. Disable nounset before sourcing them.
set +u
source "${MONO_DEPTH_ROOT}/ros2_ws/install/setup.bash"
