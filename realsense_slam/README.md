# D435i SLAM 工作区

本工作区用于在 Ubuntu 24.04 / ROS 2 Jazzy 上配置 Intel RealSense D435i，并部署可直接运行的 RTAB-Map、OpenVINS 和 ORB-SLAM3。

## 当前状态

| 组件 | 状态 | 说明 |
| --- | --- | --- |
| RealSense SDK / ROS 2 封装包 | 已验证 | D435i `148522071280`，固件 `5.17.0.10`，USB 3.2。RGB、depth、infra 话题约 30 Hz。 |
| RTAB-Map RGB-D SLAM | 已实机验证 | 使用 D435i RGB-D 发布 `/rtabmap/odom`，短时测试约 14-15 Hz。 |
| OpenVINS | 已编译并启动验证 | 已适配 ROS 2 Jazzy。D435i 配置可启动并等待 stereo+IMU 话题。实时 VIO 需要先修复 IMU udev 权限。 |
| ORB-SLAM3 | 已编译并数据集启动验证 | Ubuntu 24.04 下已生成原生示例和 RealSense 示例。EuRoC V1_01_easy 可加载，完整运行受默认文本词袋加载速度影响较大。 |

## 快速命令

每个新终端都先加载隔离环境：

```bash
cd /home/robotlab/桌面/3DV/realsense_slam
source scripts/env.sh
```

检查 D435i RGB-D 数据流：

```bash
./scripts/run_realsense_check.sh
```

运行 RTAB-Map 实机 RGB-D SLAM：

```bash
./scripts/run_realsense_check.sh
# 另一个终端
./scripts/run_rtabmap_live.sh
```

带 RViz 查看 RTAB-Map：

```bash
RTABMAP_RVIZ=true ./scripts/run_rtabmap_live.sh
```

修复 IMU 权限后运行 OpenVINS：

```bash
./scripts/run_realsense_check.sh --imu
# 另一个终端
./scripts/run_openvins_d435i.sh
```

运行 ORB-SLAM3 EuRoC 测试：

```bash
./scripts/run_orbslam3_euroc.sh
```

运行 ORB-SLAM3 原生 D435i stereo-inertial 示例：

```bash
./scripts/run_orbslam3_realsense_native.sh
```

## 文档入口

- [RealSense SDK 与 ROS 2 配置](docs/01_realsense_sdk_ros2.md)
- [SLAM 算法说明](docs/02_slam_algorithms.md)
- [数据集与验证流程](docs/03_datasets_validation.md)
- [常见问题排查](docs/04_troubleshooting.md)
- [验证报告](docs/05_validation_report.md)

## 验证结果

- 结论：当前任务的最小验收已完成。D435i 设备识别、RGB-D 数据流、RTAB-Map 实机 RGB-D SLAM、OpenVINS/ORB-SLAM3 编译与启动验证均有本地证据记录。
- RealSense：`results/realsense_device.txt` 记录 D435i `148522071280`、固件 `5.17.0.10`、USB 3.2；`results/realsense_rgbd_topic_check.txt` 记录 color/depth/infra/RGB-D 话题与约 30 Hz 数据流。
- RTAB-Map：`results/rtabmap_validation.txt` 记录 `/rtabmap/odom` 发布；`results/rtabmap_odom_hz.txt` 记录短时里程计约 14-15 Hz。
- OpenVINS：`results/openvins_validation.txt` 和 `results/openvins_d435i_validation.txt` 记录 ROS 2 Jazzy 下节点可启动并等待 EuRoC 或 D435i stereo+IMU 话题。
- ORB-SLAM3：`results/orbslam3_validation.txt` 记录 EuRoC V1_01_easy 入口、依赖和启动路径验证通过；120 秒窗口内未完整跑完整序列，完整 benchmark 属于后续增强。
- 完整验证报告见 [验证报告](docs/05_validation_report.md)。

## 复现与交付物

- 主要运行脚本：`scripts/run_realsense_check.sh`、`scripts/run_rtabmap_live.sh`、`scripts/run_openvins_d435i.sh`、`scripts/run_orbslam3_euroc.sh`、`scripts/run_orbslam3_realsense_native.sh`。
- 安装与环境脚本：`scripts/env.sh`、`scripts/install_system_deps_sudo.sh`、`scripts/install_local_debs.sh`、`scripts/build_orbslam3_jazzy.sh`、`scripts/fix_realsense_imu_permissions_sudo.sh`。
- 配置交付物：`configs/openvins/d435i/` 和 `configs/orbslam3/RealSense_D435i_local.yaml`。
- 文档交付物：`docs/01_realsense_sdk_ros2.md`、`docs/02_slam_algorithms.md`、`docs/03_datasets_validation.md`、`docs/04_troubleshooting.md`、`docs/05_validation_report.md`。
- 验证交付物：`results/` 和 `logs/` 中的设备、话题、RTAB-Map、OpenVINS、ORB-SLAM3 验证记录。

## 完成总结


### 2026-07-04

完成 D435i RealSense SDK/ROS 2 配置、RTAB-Map 实机 RGB-D SLAM 验证、OpenVINS 与 ORB-SLAM3 启动级验证，并归档运行脚本、配置、验证报告和结果证据。

- 已完成 D435i 在 Ubuntu 24.04 / ROS 2 Jazzy 下的 RealSense SDK/ROS 2 封装配置，并形成 RTAB-Map、OpenVINS、ORB-SLAM3 三类 SLAM/VIO 方案的可复现工作区。
- 当前可直接用于实机验证的主路径是 RTAB-Map RGB-D SLAM；OpenVINS 和 ORB-SLAM3 已完成编译和启动级验证，可作为后续深入标定、长时运行和性能优化的基础。
- 已知边界：OpenVINS 实时 VIO 仍需修复/确认 IMU udev 权限后做完整实机闭环；ORB-SLAM3 EuRoC 完整 benchmark 未在 120 秒窗口内跑完，建议后续引入二进制词袋或放宽首次运行时间。
