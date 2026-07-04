#!/usr/bin/env bash
set -euo pipefail

sudo usermod -aG video "$USER"

rules="/etc/udev/rules.d/99-realsense-d435i-iio.rules"
sudo tee "${rules}" >/dev/null <<'RULES'
SUBSYSTEM=="video4linux", ATTRS{idVendor}=="8086", ATTRS{idProduct}=="0b3a", GROUP="video", MODE="0660", TAG+="uaccess"
SUBSYSTEM=="usb", ATTR{idVendor}=="8086", ATTR{idProduct}=="0b3a", GROUP="video", MODE="0660", TAG+="uaccess"
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="8086", ATTRS{idProduct}=="0b3a", GROUP="video", MODE="0660", TAG+="uaccess"
SUBSYSTEM=="iio", ATTRS{idVendor}=="8086", ATTRS{idProduct}=="0b3a", GROUP="video", MODE="0660", TAG+="uaccess"
KERNEL=="iio:device*", SUBSYSTEM=="iio", ATTRS{idVendor}=="8086", ATTRS{idProduct}=="0b3a", GROUP="video", MODE="0660", TAG+="uaccess"
KERNEL=="scan_elements", SUBSYSTEM=="iio", ATTRS{idVendor}=="8086", ATTRS{idProduct}=="0b3a", GROUP="video", MODE="0660", TAG+="uaccess"
RULES

sudo udevadm control --reload-rules
sudo udevadm trigger
echo "Rules installed at ${rules}. Replug the D435i, then run scripts/run_realsense_check.sh --imu."
