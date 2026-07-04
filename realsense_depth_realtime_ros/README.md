# RealSense 单目深度网络实时 ROS 2 流

- 任务ID：`realsense_depth_realtime_ros`
- 状态：`finished`
- 创建时间：2026-07-04

## 目标

用 RealSense 的 RGB 视频作为单目深度网络输入，在 ROS 2 中同步发布：

- 原始 RGB 图像：`/mono_depth/color/image_raw`
- 网络估计相对深度 float 图：`/mono_depth/network_depth`
- 网络估计相对深度伪彩色图：`/mono_depth/network_depth_color`
- RealSense aligned depth 米制 float 图：`/mono_depth/realsense_depth`
- 每帧统计 JSON：`/mono_depth/stats`

当前实现的核心节点在 `ros2_ws/src/mono_depth_ros`，使用 ONNX Runtime 跑 Depth Anything V2 ONNX 模型。网络输出是相对深度，不是米制绝对深度；文档里的 MAE/RMSE 是将网络输出对 RealSense depth 做一次仿射拟合后的粗略对齐误差，只适合做开销和相对趋势参考。

## 实现内容

- ROS 2 包：`mono_depth_ros`
- 实时节点：`mono_depth_node`
- 默认 launch：`ros2_ws/src/mono_depth_ros/launch/mono_depth.launch.py`
- 默认配置：`config/mono_depth.small.yaml`
- 模型注册表：`config/model_registry.json`
- 模型下载脚本：`scripts/download_depth_models.py`
- 离线对比脚本：`scripts/benchmark_depth_models.py`
- 实机验证脚本：`scripts/validate_realtime_stream.sh`

节点订阅：

- `/camera/camera/color/image_raw`
- `/camera/camera/aligned_depth_to_color/image_raw`

默认输出尺寸保持 RealSense RGB 输入尺寸。当前实机验证为 `640x480`。

## 运行方式

先构建：

```bash
cd /home/robotlab/桌面/3DV
source realsense_slam/scripts/env.sh
cd realsense_depth_realtime_ros/ros2_ws
colcon build --packages-select mono_depth_ros --symlink-install
cd /home/robotlab/桌面/3DV
source realsense_depth_realtime_ros/scripts/env.sh
```

下载默认模型：

```bash
cd /home/robotlab/桌面/3DV
python3 realsense_depth_realtime_ros/scripts/download_depth_models.py --model depth_anything_v2_small
```

启动 RealSense：

```bash
cd /home/robotlab/桌面/3DV
source realsense_slam/scripts/env.sh
ros2 launch realsense2_camera rs_launch.py \
  camera_namespace:=camera \
  camera_name:=camera \
  enable_color:=true \
  enable_depth:=true \
  enable_infra1:=false \
  enable_infra2:=false \
  enable_sync:=true \
  align_depth.enable:=true \
  pointcloud.enable:=false \
  enable_rgbd:=false \
  publish_tf:=false \
  rgb_camera.color_profile:=640,480,30 \
  depth_module.depth_profile:=640,480,30 \
  enable_gyro:=false \
  enable_accel:=false
```

另开终端启动单目深度节点：

```bash
cd /home/robotlab/桌面/3DV
source realsense_depth_realtime_ros/scripts/env.sh
ros2 launch mono_depth_ros mono_depth.launch.py \
  config:=/home/robotlab/桌面/3DV/realsense_depth_realtime_ros/config/mono_depth.small.yaml
```

一键实机验证：

```bash
cd /home/robotlab/桌面/3DV
realsense_depth_realtime_ros/scripts/validate_realtime_stream.sh
```

输出会写到 `results/realtime_small_validation/`。

## 验证结果

验证时间：2026-07-04
配置：`config/mono_depth.small.yaml`
ONNX Runtime provider：`CPUExecutionProvider`

验证脚本确认存在以下输出：

- `/mono_depth/color/image_raw`
- `/mono_depth/network_depth`
- `/mono_depth/network_depth_color`
- `/mono_depth/realsense_depth`
- `/mono_depth/stats`

一次 `/mono_depth/stats` 样例：

```json
{
  "model": "depth_anything_v2_small",
  "effective_fps": 2.40,
  "preprocess_ms": 5.91,
  "inference_ms": 397.24,
  "postprocess_ms": 0.82,
  "total_ms": 403.97,
  "compare": {
    "mae_m": 0.261,
    "rmse_m": 0.430,
    "abs_rel": 0.328
  }
}
```

节点日志显示实时处理大致稳定在 `2.38-2.41 FPS`。多数帧的推理耗时在 `360-430 ms`，偶发到 `490 ms` 左右；端到端耗时多数在 `370-430 ms`。`ros2 topic hz` 的短窗口统计约 `1.8-2.0 Hz`，会受订阅启动时间影响；节点自身统计的有效处理 FPS 更稳定。

结论：当前机器 CPU 上可以跑实时视频流，但不是 30Hz 实时。它适合在线观察、低频感知辅助和模型开销评估；如果要接入闭环控制或高频规划，需要 CUDA/TensorRT/OpenVINO、降低输入分辨率、隔帧推理，或换更轻量模型。

## 模型对比

离线对比命令：

```bash
cd /home/robotlab/桌面/3DV
python3 realsense_depth_realtime_ros/scripts/download_depth_models.py \
  --model depth_anything_v2_small \
  --model depth_anything_v2_base_q4

python3 realsense_depth_realtime_ros/scripts/benchmark_depth_models.py \
  --image realsense_depth_estimation/results/sample_ros2_pair/rgb.png \
  --realsense-depth realsense_depth_estimation/results/sample_ros2_pair/depth_m.npy \
  --model depth_anything_v2_small \
  --model depth_anything_v2_base_q4 \
  --runs 5 \
  --warmup 1 \
  --output realsense_depth_realtime_ros/results/model_benchmark_small_base_q4.json
```

CPU 单帧结果：

| 模型 | 推理耗时 | 端到端耗时 | MAE | RMSE | AbsRel |
| --- | ---: | ---: | ---: | ---: | ---: |
| `depth_anything_v2_small` | 366.2 ms | 373.1 ms | 0.341 m | 0.545 m | 0.485 |
| `depth_anything_v2_base_q4` | 987.5 ms | 993.6 ms | 0.365 m | 0.568 m | 0.515 |

当前推荐默认使用 `depth_anything_v2_small`。`depth_anything_v2_base_q4` 在当前 CPU 上更慢，且这张样本的拟合误差没有改善；它保留为统一接口对比模型，不建议作为实时默认配置。

`depth_anything_v2_base` full ONNX 已在注册表中保留，脚本会做 Content-Length 校验和重试。当前网络环境下载 full Base 时曾出现截断，未纳入本次验证。

MiDaS / DPT 也有公开模型，但输入预处理和输出语义与当前 Depth Anything V2 ONNX wrapper 不完全一致。本次没有把它们硬塞进同一个脚本，避免得到不可解释的横向结果；后续若需要，应新增独立 adapter 后再纳入统一 benchmark。

## 配置说明

主要参数在 YAML 中：

- `model.path`：ONNX 模型路径，支持相对仓库路径和绝对路径。
- `model.provider`：ONNX Runtime provider。当前本机验证为 CPU；如果安装 GPU 版 ONNX Runtime，可改为对应 provider。
- `runtime.process_every_n`：隔帧处理。设为 `2` 表示每两组同步图像推理一次，降低负载但降低网络深度输出频率。
- `runtime.log_every_n`：每多少个处理帧打印一次耗时。
- `runtime.compare_every_n`：每多少个处理帧计算一次与 RealSense depth 的仿射拟合误差。
- `compare.min_depth_m` / `compare.max_depth_m`：参与误差拟合的 RealSense depth 范围。

## 验收状态

- 已实现 ROS 2 节点订阅 RealSense color 与 aligned depth。
- 已发布原图、网络 float 深度、网络伪彩色深度、RealSense depth 和 JSON 统计。
- 已提供默认 YAML、launch、模型下载、离线 benchmark 和实机验证脚本。
- 已验证 Depth Anything V2 Small 实时流。
- 已下载并 benchmark Depth Anything V2 Base Q4 作为同接口对比模型。
- 已输出 CPU 开销分析和默认模型选择建议。

## 完成总结

本任务已完成一个可直接运行的 RealSense 单目深度 ROS 2 实时流系统。默认配置使用 Depth Anything V2 Small ONNX，能够同步发布原图、网络相对深度、网络伪彩色深度、RealSense aligned depth 和每帧耗时统计。实机验证确认节点在当前 CPU provider 下稳定处理约 `2.4 FPS`，主要瓶颈是 ONNX 推理本身。

模型对比已纳入同接口的 Depth Anything V2 Small 和 Base Q4。当前机器上 Small 的单帧端到端耗时约 `373 ms`，Base Q4 约 `994 ms`，因此默认推荐 Small。full Base 模型保留在下载注册表中，但本次网络环境曾出现截断下载，已通过脚本增加 Content-Length 校验和重试机制。

## 后续建议

- 如果要接近相机 30Hz，优先做 TensorRT 或 CUDA provider 路径，而不是继续堆更大的单目网络。
- 如果要将网络深度转米制，需要引入尺度恢复策略，不能直接把相对深度当真实距离。
- 如果要公平比较 MiDaS / DPT，需要为每个模型写独立 adapter，并固定输入尺寸、色彩空间、输出归一化和评价方式。
