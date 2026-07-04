#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
src_bag="${1:-${ROOT}/datasets/raw/euroc/V1_01_easy.bag}"
dst="${2:-${ROOT}/datasets/raw/openvins_ros2/V1_01_easy}"

python3 -m pip install --user "rosbags>=0.10.0"
export PATH="${HOME}/.local/bin:${PATH}"
mkdir -p "$(dirname "${dst}")"
rosbags-convert "${src_bag}" --dst "${dst}"
