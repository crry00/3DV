# 验证报告

生成时间：2026-05-19 16:43 CST

工作区：

```text
/home/robotlab/桌面/realsense_slam
```

## RealSense

命令：

```bash
source scripts/env.sh
rs-enumerate-devices --compact
./scripts/run_realsense_check.sh
./scripts/check_realsense_topics.sh
```

结果：

- 已识别 D435i
- 固件版本为 `5.17.0.10`，与推荐版本一致
- USB 3.2
- RGB、depth、infra1、infra2、aligned depth 和 RGB-D 话题均发布
- RGB-D 链路已在不启用 IMU 的情况下验证通过

证据文件：

```text
results/realsense_device.txt
results/realsense_rgbd_topic_check.txt
logs/realsense_intrinsics_launch.log
```

## RTAB-Map 实机 RGB-D

命令：

```bash
./scripts/run_realsense_check.sh
./scripts/run_rtabmap_live.sh
```

结果：

- `/rtabmap/odom` 已发布
- 短时测试里程计频率约 14-15 Hz

证据文件：

```text
results/rtabmap_validation.txt
results/rtabmap_odom_hz.txt
results/rtabmap_odom_once.txt
logs/rtabmap_live_validation.log
```

## OpenVINS

命令：

```bash
colcon build --packages-select ov_core ov_init ov_msckf ov_eval
./scripts/run_openvins_euroc.sh
./scripts/run_openvins_d435i.sh
```

结果：

- OpenVINS 已在 ROS 2 Jazzy 下编译通过
- 已修复 Jazzy 下头文件包含路径兼容问题
- EuRoC 启动验证中节点保持运行，并订阅 `/imu0`、`/cam0/image_raw`、`/cam1/image_raw`
- D435i 启动验证中节点保持运行，并订阅 `/camera/camera/imu`、`/camera/camera/infra1/image_rect_raw`、`/camera/camera/infra2/image_rect_raw`
- 实时 VIO 需要先修复 IMU udev 权限

证据文件：

```text
results/openvins_validation.txt
results/openvins_startup.log
results/openvins_d435i_validation.txt
results/openvins_d435i_startup.log
```

## ORB-SLAM3

命令：

```bash
./scripts/build_orbslam3_jazzy.sh
./scripts/run_orbslam3_euroc.sh
```

结果：

- ORB-SLAM3 核心库和示例程序已编译成功
- 已生成 EuRoC、TUM、RealSense D435i 相关示例
- EuRoC V1_01_easy 数据被 stereo-inertial 入口找到并加载
- 120 秒验证窗口内被 timeout 停止，主要原因是默认文本词袋启动较慢，没有完整跑完整个序列

证据文件：

```text
src/ORB_SLAM3/lib/libORB_SLAM3.so
src/ORB_SLAM3/Examples/Stereo-Inertial/stereo_inertial_euroc
src/ORB_SLAM3/Examples/Stereo-Inertial/stereo_inertial_realsense_D435i
results/orbslam3_validation.txt
results/orbslam3_euroc_validation.log
```

## 后续建议

1. 执行 `scripts/fix_realsense_imu_permissions_sudo.sh`，拔插 D435i 后验证 `/camera/camera/imu`。
2. 使用 Kalibr 对 D435i stereo camera 和 IMU 做精确标定。
3. 为 ORB-SLAM3 增加二进制词袋加载，或放宽首次运行时间以完成 EuRoC benchmark。
4. 在目标场景中长时间运行 RTAB-Map，并检查 `results/rtabmap/d435i_live.db` 中的漂移和回环效果。
