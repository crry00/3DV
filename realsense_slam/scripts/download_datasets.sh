#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "${ROOT}/datasets/raw/euroc" "${ROOT}/datasets/raw/tum_rgbd"

if [[ ! -d "${ROOT}/datasets/raw/euroc/V1_01_easy" ]]; then
  cd "${ROOT}/datasets/raw/euroc"
  wget -c -O V1_01_easy.zip \
    http://robotics.ethz.ch/~asl-datasets/ijrr_euroc_mav_dataset/vicon_room1/V1_01_easy/V1_01_easy.zip \
    || wget -c -O V1_01_easy.zip \
    https://huggingface.co/datasets/pepijn223/euroc-mirror/resolve/main/V1_01_easy.zip
  unzip -n V1_01_easy.zip -d V1_01_easy
fi

if [[ ! -d "${ROOT}/datasets/raw/tum_rgbd/rgbd_dataset_freiburg1_desk" ]]; then
  cd "${ROOT}/datasets/raw/tum_rgbd"
  wget -c https://cvg.cit.tum.de/rgbd/dataset/freiburg1/rgbd_dataset_freiburg1_desk.tgz
  tar -xzf rgbd_dataset_freiburg1_desk.tgz
fi

echo "Datasets ready under ${ROOT}/datasets/raw"
