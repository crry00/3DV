#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "${ROOT}/scripts/env.sh"
DATASET="${1:-${ROOT}/datasets/raw/euroc/V1_01_easy/mav0}"
TIMES="${2:-${ROOT}/src/ORB_SLAM3/Examples/Stereo-Inertial/EuRoC_TimeStamps/V101.txt}"

cd "${ROOT}/src/ORB_SLAM3"
exec ./Examples/Stereo-Inertial/stereo_inertial_euroc \
  Vocabulary/ORBvoc.txt \
  Examples/Stereo-Inertial/EuRoC.yaml \
  "${DATASET}" \
  "${TIMES}" \
  "${ROOT}/results/orbslam3_euroc_v101"
