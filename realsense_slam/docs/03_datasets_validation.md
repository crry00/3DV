# 数据集与验证流程

## 已下载数据集

自动下载脚本：

```bash
./scripts/download_datasets.sh
```

数据保存位置：

```text
datasets/raw/
```

已下载：

- EuRoC MAV `V1_01_easy`
- TUM RGB-D `rgbd_dataset_freiburg1_desk`

当前数据目录大小约：

```text
3.9G
```

配置过程中 ETH EuRoC 官方下载端点在当前网络路径下返回 `502 Bad Gateway`，所以脚本使用了 Hugging Face 镜像作为 `V1_01_easy` 的备用下载源。

## 验证命令

RealSense RGB-D：

```bash
./scripts/run_realsense_check.sh
./scripts/check_realsense_topics.sh
```

RTAB-Map 实机：

```bash
./scripts/run_realsense_check.sh
./scripts/run_rtabmap_live.sh
```

OpenVINS 启动验证：

```bash
./scripts/run_openvins_euroc.sh
./scripts/run_openvins_d435i.sh
```

ORB-SLAM3 EuRoC：

```bash
./scripts/run_orbslam3_euroc.sh
```

## 验证结果文件

```text
results/realsense_rgbd_topic_check.txt
results/rtabmap_validation.txt
results/rtabmap_odom_hz.txt
results/openvins_validation.txt
results/openvins_d435i_validation.txt
results/orbslam3_validation.txt
results/orbslam3_euroc_validation.log
```

## 录制自己的 D435i 数据

修复 IMU 权限后：

```bash
./scripts/run_realsense_check.sh --imu
# 另一个终端
./scripts/run_realsense_record.sh
```

录制结果保存在：

```text
datasets/recordings/
```

建议录制流程：

- 启动后静止 10-20 秒
- 缓慢平移
- 加入 yaw/pitch/roll 姿态激励
- 绕一圈回到起始区域，方便测试回环
- 第一次测试避免快速运动、强反光、白墙、纯地面和低纹理场景

## 数据集资料

- EuRoC MAV：https://projects.asl.ethz.ch/datasets/doku.php?id=kmavvisualinertialdatasets
- TUM RGB-D：https://cvg.cit.tum.de/data/datasets/rgbd-dataset
