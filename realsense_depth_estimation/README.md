# RealSense 单目深度估计与深度对比

## 任务元信息

- 任务ID：realsense_depth_estimation
- 状态：todo
- 优先级：P1
- 创建时间：2026-07-04

## 目标

基于 RealSense 的单目相机部署深度估计网络，并与 RealSense 深度数据进行对比，验证深度估计网络的准确性和鲁棒性。

## 验收标准

- 明确选用的单目深度模型、部署方式和运行环境。
- 能够读取 RealSense RGB 图像并输出单目深度估计。
- 能够与 RealSense depth 对齐或采样对比。
- 输出定量指标、可视化结果和鲁棒性结论。

## 当前计划

- 采用保守默认：Depth Anything V2 Small ONNX，先跑 CPUExecutionProvider，后续如需实时性再切换 GPU/ROS 2 节点。
- 数据来源采用在线 RealSense ROS 2 采集：`color/image_raw` + `aligned_depth_to_color/image_raw`。
- 对比方法采用相对深度到 RealSense metric depth 的仿射拟合，再输出排序相关性和误差指标。

## 执行记录

- 2026-07-04：确认当前环境有 ROS 2 Jazzy、`realsense2_camera`、`cv_bridge`、OpenCV 4.6.0、SciPy 1.11.4；初始缺少 `onnxruntime`、`torch`、`pyrealsense2`。
- 2026-07-04：系统 Python 受 PEP 668 保护，`.venv-depth` 因缺 `python3.12-venv` 创建失败；sudo 需要密码。因此用 `python3 -m pip install --user --break-system-packages onnxruntime` 安装用户级 ONNX Runtime 1.27.0。
- 2026-07-04：下载 `onnx-community/depth-anything-v2-small` 的 ONNX 权重到 `realsense_depth_estimation/models/depth_anything_v2_small.onnx`。该文件约 94.5 MiB，已通过 `.gitignore` 排除，必要时用下载脚本重建。
- 2026-07-04：新增脚本：
  - `scripts/capture_with_realsense_launch.sh`：启动 RealSense ROS 2 节点并采集一组对齐 RGB-D。
  - `scripts/capture_realsense_ros2_pair.py`：订阅 ROS 2 image topic，保存 `rgb.png`、`depth_raw.png`、`depth_m.npy` 和元数据。
  - `scripts/download_depth_anything_v2_onnx.py`：下载选定 ONNX 模型。
  - `scripts/run_depth_anything_onnx.py`：对 RGB 图像推理并保存相对深度。
  - `scripts/compare_depth_to_realsense.py`：对单目相对深度和 RealSense 深度做仿射对齐与指标统计。
  - `scripts/probe_realsense_v4l.py`：备用 V4L2 RGB 流探测脚本。

## 验证结果

- 语法检查：

```bash
python3 -m py_compile realsense_depth_estimation/depth_utils.py realsense_depth_estimation/scripts/*.py
```

结果：通过。

- RealSense 在线采样：

```bash
realsense_depth_estimation/scripts/capture_with_realsense_launch.sh \
  realsense_depth_estimation/results/sample_ros2_pair
```

结果：采集成功。`meta.json` 显示 RGB shape 为 `480x640x3`，aligned depth shape 为 `480x640`，depth encoding 为 `16UC1`，RGB/depth 时间戳差为 `0.0s`。

- Depth Anything V2 Small ONNX 推理：

```bash
python3 realsense_depth_estimation/scripts/run_depth_anything_onnx.py \
  --image realsense_depth_estimation/results/sample_ros2_pair/rgb.png \
  --out-dir realsense_depth_estimation/results/depth_anything_sample
```

结果：CPUExecutionProvider 推理成功，输出 shape 为 `480x640`，单帧耗时约 `0.382s`。

- 与 RealSense depth 对比：

```bash
python3 realsense_depth_estimation/scripts/compare_depth_to_realsense.py \
  --prediction realsense_depth_estimation/results/depth_anything_sample/relative_depth.npy \
  --realsense-depth realsense_depth_estimation/results/sample_ros2_pair/depth_m.npy \
  --out-dir realsense_depth_estimation/results/depth_compare_sample
```

结果：对一帧实验室场景完成对比。仿射拟合后有效像素 `131165`，MAE `0.339m`，RMSE `0.545m`，AbsRel `0.479`，Spearman `0.959`，`delta_1_25` 为 `0.300`。这说明当前单目模型在该样本上的远近排序较稳定，但绝对 metric depth 需要 RealSense 拟合或额外标定，不能直接作为未标定距离输出。

## 复现与交付物

- 模型选择：Depth Anything V2 Small ONNX。
  - 官方项目：https://github.com/DepthAnything/Depth-Anything-V2
  - ONNX 权重：https://huggingface.co/onnx-community/depth-anything-v2-small
- 安装/下载：

```bash
python3 -m pip install --user --break-system-packages onnxruntime
python3 realsense_depth_estimation/scripts/download_depth_anything_v2_onnx.py
```

- 在线采集并验证：

```bash
realsense_depth_estimation/scripts/capture_with_realsense_launch.sh \
  realsense_depth_estimation/results/sample_ros2_pair
python3 realsense_depth_estimation/scripts/run_depth_anything_onnx.py \
  --image realsense_depth_estimation/results/sample_ros2_pair/rgb.png \
  --out-dir realsense_depth_estimation/results/depth_anything_sample
python3 realsense_depth_estimation/scripts/compare_depth_to_realsense.py \
  --prediction realsense_depth_estimation/results/depth_anything_sample/relative_depth.npy \
  --realsense-depth realsense_depth_estimation/results/sample_ros2_pair/depth_m.npy \
  --out-dir realsense_depth_estimation/results/depth_compare_sample
```

- 关键结果文件：
  - `results/sample_ros2_pair/rgb.png`
  - `results/sample_ros2_pair/depth_raw.png`
  - `results/sample_ros2_pair/depth_m.npy`
  - `results/depth_anything_sample/relative_depth.npy`
  - `results/depth_anything_sample/relative_depth_color.png`
  - `results/depth_compare_sample/metrics.json`
  - `results/depth_compare_sample/fitted_depth_color.png`
  - `logs/realsense_capture_launch.log`

## 完成总结


### 2026-07-04

完成 RealSense 在线 RGB-D 采集、Depth Anything V2 Small ONNX 单目推理、与 RealSense metric depth 的仿射对齐和指标对比；当前为单帧实验室样本，后续需多场景鲁棒性统计。

已完成 RealSense 单目深度估计的最小可用链路：在线采集 RealSense 对齐 RGB-D、运行 Depth Anything V2 Small ONNX、将相对深度与 RealSense metric depth 对齐并输出定量指标和可视化。当前验证是单帧实验室样本，结论只能说明链路可运行且相对深度排序较稳定；若要作为鲁棒性评估，需要补充多场景、多光照、多距离和动态样本。

## 决策记录

- 2026-07-04：未等待用户澄清模型偏好，按保守默认选择 Depth Anything V2 Small ONNX。原因：当前无 `torch`，ONNX 部署成本最低；Small 模型便于先完成可复现实机链路。
- 2026-07-04：默认先用 CPUExecutionProvider。原因：ONNX Runtime GPU 需要额外 CUDA/CuDNN 版本匹配，当前验收目标优先保证可运行和可复现。
- 2026-07-04：对比采用仿射尺度拟合。原因：Depth Anything V2 输出相对深度，不是未标定 metric depth。

## 遗留问题

- 需要多帧/多场景统计后才能给出严格鲁棒性结论。
- 如果目标是实时机器人节点，建议后续追加 ROS 2 node 封装、GPU provider、帧率统计和失败回退策略。
- 当前没有为单目模型做 metric 标定；直接使用输出数值作为米制距离是不成立的。
