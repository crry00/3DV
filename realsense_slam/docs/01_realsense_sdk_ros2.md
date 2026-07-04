# RealSense SDK 与 ROS 2 配置

## 环境信息

- 系统：Ubuntu 24.04.4 LTS
- ROS：Jazzy
- 相机：Intel RealSense D435i，序列号 `148522071280`
- 固件：`5.17.0.10`
- USB：3.2
- IMU：BMI085

当前机器无法在自动流程中输入 `sudo` 密码，因此本工作区没有强制改系统环境，而是采用：

```bash
apt-get download
dpkg-deb -x
```

把 ROS deb 包解压到 `local_overlay/`。`scripts/env.sh` 会加载这个本地 overlay，并过滤掉会干扰本项目的 `/opt/MVS` 和旧 Nav2 overlay 路径。

## 本地安装内容

主要本地包：

- `ros-jazzy-librealsense2`
- `ros-jazzy-realsense2-camera`
- `ros-jazzy-realsense2-camera-msgs`
- `ros-jazzy-rtabmap-*`
- `ros-jazzy-pangolin`
- `ros-jazzy-apriltag-msgs`
- OpenVINS 编译结果：`install/`

重新生成本地 overlay：

```bash
./scripts/install_local_debs.sh
source scripts/env.sh
```

如果之后可以正常使用 sudo，也可以走系统安装脚本：

```bash
./scripts/install_system_deps_sudo.sh
```

## 设备检查

```bash
source scripts/env.sh
rs-enumerate-devices --compact
```

实测结果：

```text
Intel RealSense D435I
Serial Number: 148522071280
Firmware Version: 5.17.0.10
Usb Type Descriptor: 3.2
Imu Type: BMI085
```

## ROS 2 RGB-D 启动

```bash
./scripts/run_realsense_check.sh
```

该脚本启用：

- color 640x480@30
- depth 640x480@30
- infra1/infra2 640x480@30
- aligned depth
- RGB-D 组合话题
- 点云
- TF

重要话题：

```text
/camera/camera/color/image_raw
/camera/camera/color/camera_info
/camera/camera/depth/image_rect_raw
/camera/camera/aligned_depth_to_color/image_raw
/camera/camera/infra1/image_rect_raw
/camera/camera/infra2/image_rect_raw
/camera/camera/rgbd
/tf
```

验证结果保存在：

```text
results/realsense_rgbd_topic_check.txt
```

## IMU 权限修复

RGB-D 不需要 sudo 就能正常运行。IMU 当前受 IIO `scan_elements` 权限影响，会出现：

```text
Failed to open scan_element ... Permission denied
```

修复命令：

```bash
./scripts/fix_realsense_imu_permissions_sudo.sh
```

执行后拔插 D435i，再运行：

```bash
./scripts/run_realsense_check.sh --imu
```

预期 IMU 话题：

```text
/camera/camera/imu
```

## 实测内参

本机 D435i 采集到的内参：

- infra1/infra2：`fx=383.6207`，`fy=383.6207`，`cx=319.7635`，`cy=233.5909`，分辨率 640x480
- stereo baseline：约 `0.050183 m`
- color：`fx=606.9722`，`fy=606.1166`，`cx=313.9630`，`cy=246.9334`，分辨率 640x480

保存文件：

```text
results/infra1_camera_info.yaml
results/infra2_camera_info.yaml
results/color_camera_info.yaml
```

## 参考资料

- RealSense ROS wrapper：https://github.com/realsenseai/realsense-ros
- librealsense：https://github.com/IntelRealSense/librealsense
- ROS package index：https://index.ros.org/
