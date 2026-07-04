#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "${ROOT}/scripts/env.sh"

cd "${ROOT}/src/ORB_SLAM3"

cmake_build() {
  local src_dir="$1"
  local build_dir="$2"
  shift 2
  mkdir -p "${build_dir}"
  cmake -S "${src_dir}" -B "${build_dir}" -DCMAKE_BUILD_TYPE=Release "$@"
  cmake --build "${build_dir}" --parallel "$(nproc)"
}

cmake_build Thirdparty/DBoW2 Thirdparty/DBoW2/build
cmake_build Thirdparty/g2o Thirdparty/g2o/build
cmake_build Thirdparty/Sophus Thirdparty/Sophus/build -DCMAKE_CXX_STANDARD=14 -DCMAKE_CXX_FLAGS="-Wno-error=array-bounds"

tar -xf Vocabulary/ORBvoc.txt.tar.gz -C Vocabulary
cmake_build . build -DCMAKE_CXX_STANDARD=14 -DCMAKE_CXX_FLAGS="-std=c++14"
