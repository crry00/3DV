# SLAM 算法说明

## RTAB-Map

RTAB-Map 是当前最适合先做 D435i 实机验证的方案。它支持 RGB-D、stereo、激光融合、回环检测、地图数据库保存和可视化。

实机运行：

```bash
./scripts/run_realsense_check.sh
# 另一个终端
./scripts/run_rtabmap_live.sh
```

默认关闭 GUI，便于远程或无显示环境稳定运行。打开 RViz：

```bash
RTABMAP_RVIZ=true ./scripts/run_rtabmap_live.sh
```

打开 RTAB-Map 自带可视化窗口：

```bash
RTABMAP_VIZ=true ./scripts/run_rtabmap_live.sh
```

核心原理：

- RGB-D visual odometry 估计相邻帧之间的运动
- 局部地图约束提升短时稳定性
- 视觉词袋检测回环
- 图优化修正累计漂移

适用场景：

- 室内建图
- 机器人导航地图构建
- RGB-D 里程计基线测试
- 快速验证 RealSense 和 ROS 话题链路

## OpenVINS

OpenVINS 是基于 MSCKF 思路的视觉惯性里程计。它利用 IMU 传播和视觉特征观测估计相机/IMU 位姿，不生成稠密地图，更偏 VIO 前端。

已构建包：

```text
ov_core
ov_init
ov_msckf
ov_eval
```

运行 D435i 配置：

```bash
./scripts/run_realsense_check.sh --imu
# 另一个终端
./scripts/run_openvins_d435i.sh
```

D435i 配置文件：

```text
configs/openvins/d435i/estimator_config.yaml
configs/openvins/d435i/kalibr_imu_chain.yaml
configs/openvins/d435i/kalibr_imucam_chain.yaml
```

当前限制：

- 节点可以正常启动并订阅 `/camera/camera/imu`、`/camera/camera/infra1/image_rect_raw`、`/camera/camera/infra2/image_rect_raw`。
- 真正实时 VIO 需要先修复 IMU 权限。
- 高质量结果需要用 Kalibr 标定 D435i 的 stereo camera 和 IMU 外参、时间偏移、噪声参数。

核心原理：

- IMU 积分提供高频运动预测
- 视觉特征轨迹用于修正漂移
- MSCKF 不长期保留全部特征点地图，而是边缘化特征来控制状态规模
- 时间同步和 camera-IMU 标定精度对结果非常关键

## ORB-SLAM3

ORB-SLAM3 是经典特征法 SLAM 系统，支持 monocular、stereo、RGB-D 和 visual-inertial 模式，具备回环、重定位和多地图能力。

构建命令：

```bash
./scripts/build_orbslam3_jazzy.sh
```

Ubuntu 24.04 / Jazzy 适配内容：

- 顶层 CMake 改为优先使用 C++14，以适配 Pangolin 头文件
- bundled Sophus 不再把 GCC 13 / Eigen 警告当成致命错误
- 通过 `scripts/env.sh` 加载本地 Pangolin 库路径

运行 EuRoC：

```bash
./scripts/run_orbslam3_euroc.sh
```

运行原生 D435i 示例：

```bash
./scripts/run_orbslam3_realsense_native.sh
```

本地 D435i stereo-inertial 配置草稿：

```text
configs/orbslam3/RealSense_D435i_local.yaml
```

当前限制：

- ORB-SLAM3 已编译成功，并且可以启动 EuRoC V1_01_easy。
- 默认 `Vocabulary/ORBvoc.txt` 是文本词袋，首次加载很慢；120 秒烟雾测试被 timeout 停止，没有完整跑完整个序列。
- 反复 benchmark 建议加入二进制词袋加载，或允许更长首次运行时间。
- D435i VIO 要得到可靠结果，需要真实 camera-IMU 标定。

核心原理：

- ORB 特征提供稀疏匹配
- 词袋模型用于重定位和回环检测
- Bundle Adjustment 优化位姿和地图点
- IMU 预积分提升尺度、快速运动和短时遮挡下的鲁棒性

## 资料来源

- RTAB-Map ROS：https://github.com/introlab/rtabmap_ros
- RTAB-Map Jazzy 文档：https://docs.ros.org/en/ros2_packages/jazzy/api/rtabmap_ros/
- OpenVINS：https://github.com/rpng/open_vins
- OpenVINS 文档：https://docs.openvins.com/
- ORB-SLAM3：https://github.com/UZ-SLAMLab/ORB_SLAM3
- ORB-SLAM3 论文：https://arxiv.org/abs/2007.11898
