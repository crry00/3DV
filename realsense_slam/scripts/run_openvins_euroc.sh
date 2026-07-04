#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "${ROOT}/scripts/env.sh"

ros2 launch ov_msckf subscribe.launch.py \
  namespace:=ov_msckf \
  config:=euroc_mav \
  use_stereo:=true \
  max_cameras:=2 \
  verbosity:=INFO
