# 常见问题排查

## 自动流程中无法使用 sudo

本工作区采用本地 deb 解压方式安装依赖：

```bash
apt-get download <packages>
dpkg-deb -x package.deb local_overlay/
```

每个终端都先执行：

```bash
source scripts/env.sh
```

## RealSense IMU 权限不足

现象：

```text
Failed to open scan_element ... Permission denied
```

原因：

- D435i 的 IMU 通过 Linux IIO 暴露，当前用户没有对应 `scan_elements` 写权限。

修复：

```bash
./scripts/fix_realsense_imu_permissions_sudo.sh
```

然后拔插相机，再运行：

```bash
./scripts/run_realsense_check.sh --imu
```

## RTAB-Map libusb 符号错误

现象：

```text
libpcl_io.so.1.14: undefined symbol: libusb_set_option
```

原因：

- `/opt/MVS/lib/64/libusb-1.0.so.0` 排在系统 `libusb` 前面，PCL 加载到了不兼容的库。

已应用修复：

- `scripts/env.sh` 会过滤 `/opt/MVS/lib/*`。

检查命令：

```bash
source scripts/env.sh
ldd local_overlay/opt/ros/jazzy/lib/rtabmap_odom/rgbd_odometry | grep libusb
```

预期结果：

```text
/lib/x86_64-linux-gnu/libusb-1.0.so.0
```

## RTAB-Map 缺少 apriltag_msgs

现象：

```text
libapriltag_msgs__rosidl_typesupport_cpp.so: cannot open shared object file
```

修复：

```bash
apt-get download ros-jazzy-apriltag-msgs
dpkg-deb -x ros-jazzy-apriltag-msgs_*.deb local_overlay/
```

`scripts/install_local_debs.sh` 已经包含该包。

## RTAB-Map 内点不足

现象：

```text
Registration failed: "Not enough inliers 7/20 ..."
Odom: quality=0
```

含义：

- RGB-D odometry 找到了特征匹配，但通过几何一致性验证的内点太少。
- 常见原因包括运动过快、画面模糊、白墙/地板/显示器等低纹理区域、光照差、深度无效、RGB-depth 时间同步不理想，或者启动后相机还没稳定就开始运动。

已在 `scripts/run_rtabmap_live.sh` 中加入的稳健参数：

```text
approx_sync_max_interval=0.05
Odom/MinInliers=10
Vis/MaxFeatures=1200
Kp/MaxDepth=4.0
Odom/ResetCountdown=1
```

使用调参后的默认配置：

```bash
./scripts/run_realsense_check.sh
RTABMAP_RVIZ=true ./scripts/run_rtabmap_live.sh
```

困难场景可以临时降低内点阈值：

```bash
RTABMAP_ODOM_ARGS="--Odom/MinInliers 6 --Vis/MaxFeatures 1500 --Kp/MaxDepth 4.0 --Odom/ResetCountdown 1" ./scripts/run_rtabmap_live.sh
```

运行时检查：

```bash
ros2 topic hz /camera/camera/color/image_raw
ros2 topic hz /camera/camera/aligned_depth_to_color/image_raw
ros2 topic echo --once /rtabmap/odom
```

操作建议：

- 启动后让相机静止 2-3 秒。
- 缓慢移动，避免快速旋转。
- 让画面中有纹理明显的物体。
- 避免只看白墙、地板、显示器、反光物体或暗处。
- 让主要结构位于 0.4-4 m 深度范围内。

## ORB-SLAM3 缺 Pangolin 库

现象：

```text
libpango_windowing.so.0: cannot open shared object file
```

已应用修复：

- `ros-jazzy-pangolin` 已解压到 `local_overlay`
- ORB 运行脚本已经 source `scripts/env.sh`

## ORB-SLAM3 在 Ubuntu 24.04 上编译失败

已遇到的问题：

- Sophus 因 GCC 13 / Eigen 警告被 `-Werror` 当成错误
- Pangolin 头文件需要 C++14 符号

已应用修复：

- ORB-SLAM3 顶层 CMake 优先使用 `-std=c++14`
- Sophus CMake 使用 C++14，并关闭 `-Werror=array-bounds`

重新编译：

```bash
./scripts/build_orbslam3_jazzy.sh
```

## 旧 ROS overlay 干扰

本机 shell 中存在旧的 Nav2 overlay。`scripts/env.sh` 会过滤：

```text
/home/robotlab/nav2_ws/install/*
```

这样可以避免本项目加载到其他工作区的包和库。
