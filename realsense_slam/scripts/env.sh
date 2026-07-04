#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROS_DISTRO="${ROS_DISTRO:-jazzy}"

set +u
source "/opt/ros/${ROS_DISTRO}/setup.bash"
set -u

filter_colon_path() {
  local value="${1:-}"
  local result=""
  local entry
  IFS=':' read -ra entries <<< "${value}"
  for entry in "${entries[@]}"; do
    [[ -z "${entry}" ]] && continue
    case "${entry}" in
      /opt/MVS/lib/*|/home/robotlab/nav2_ws/install/*) continue ;;
    esac
    if [[ -z "${result}" ]]; then
      result="${entry}"
    else
      result="${result}:${entry}"
    fi
  done
  printf '%s' "${result}"
}

export LD_LIBRARY_PATH="$(filter_colon_path "${LD_LIBRARY_PATH:-}")"
export AMENT_PREFIX_PATH="$(filter_colon_path "${AMENT_PREFIX_PATH:-}")"
export CMAKE_PREFIX_PATH="$(filter_colon_path "${CMAKE_PREFIX_PATH:-}")"

LOCAL_ROS="${WORKSPACE_ROOT}/local_overlay/opt/ros/${ROS_DISTRO}"
if [[ -d "${LOCAL_ROS}" ]]; then
  export AMENT_PREFIX_PATH="${LOCAL_ROS}:${AMENT_PREFIX_PATH:-}"
  export CMAKE_PREFIX_PATH="${LOCAL_ROS}:${CMAKE_PREFIX_PATH:-}"
  export PATH="${LOCAL_ROS}/bin:${PATH}"
  export LD_LIBRARY_PATH="${LOCAL_ROS}/lib:${LOCAL_ROS}/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
  export PYTHONPATH="${LOCAL_ROS}/lib/python3.12/site-packages:${PYTHONPATH:-}"
fi

if [[ -f "${WORKSPACE_ROOT}/install/setup.bash" ]]; then
  set +u
  source "${WORKSPACE_ROOT}/install/setup.bash"
  set -u
fi

export RMW_IMPLEMENTATION="${RMW_IMPLEMENTATION:-rmw_fastrtps_cpp}"
export RCUTILS_COLORIZED_OUTPUT="${RCUTILS_COLORIZED_OUTPUT:-1}"
