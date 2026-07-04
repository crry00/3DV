# 为 HBV_CAM 双目相机封装 ROS 2 SDK，支持通过 YAML 选择发布双目图像、矫正图像和计算后的深度图，并补充双目标定流程

## 任务元信息

- 任务ID：HBV_CAM_ROS_SDK
- 状态：ready
- 优先级：P0
- 创建时间：2026-07-04

## 目标

为 HBV_CAM 双目相机封装 ROS 2 SDK，支持通过 YAML 选择发布双目图像、矫正图像和计算后的深度图，并补充双目标定流程

## 验收标准

- 提供 ROS 2 package 或明确的包目录，复用现有 HBV_CAM UVC/V4L2 最小 SDK
- 节点启动时读取 YAML，支持配置设备路径、分辨率、帧率、FOURCC、是否发布左右目、是否发布矫正图、是否计算并发布 disparity/depth
- 发布 sensor_msgs/Image 和 CameraInfo；深度图使用标定参数进行矫正后计算，并明确未标定时的降级行为
- 提供 launch/config 示例、运行命令、topic 列表和实机验证记录
- 补充双目联合标定流程，包括数据采集、内参/畸变、左右外参、极线矫正、YAML 产物和验证指标

## 当前计划

- 已创建 ROS 2 Python package：`HBV_CAM_ROS_SDK/ros2_ws/src/hbv_cam_ros`。
- 已复用 `HBV_CAM/hbv_cam_sdk.py` 的 UVC/V4L2 打开、左右目拆帧和 SGBM 视差能力。
- 已实现默认 YAML 下 raw left/right `sensor_msgs/Image` 与 `CameraInfo` 发布。
- 已实现有标定 YAML 时的 rectified left/right、disparity/depth 发布逻辑；没有标定时默认禁用 depth。
- 已补充联合标定 SOP 和 OpenCV 标定脚本。

## ROS SDK 设计要求

节点启动后读取 YAML，最少支持以下能力：

- `camera.device`：默认使用稳定 by-id 路径。
- `camera.width/height/fps/fourcc`：控制 UVC 取流参数。
- `publish.raw_left/raw_right`：是否发布原始左右目。
- `publish.rectified_left/rectified_right`：是否发布矫正后左右目。
- `publish.disparity/depth`：是否发布 SGBM 视差和米制深度。
- `calibration.stereo_yaml`：标定文件路径。
- `calibration.require_calibration_for_depth`：没有标定时是否禁止发布 depth。
- `stereo_depth.*`：SGBM 参数和深度范围。

建议 topic：

- `/hbv_cam/left/image_raw`
- `/hbv_cam/right/image_raw`
- `/hbv_cam/left/camera_info`
- `/hbv_cam/right/camera_info`
- `/hbv_cam/left/image_rect`
- `/hbv_cam/right/image_rect`
- `/hbv_cam/disparity`
- `/hbv_cam/depth/image_raw`

未标定时的降级行为必须明确：

- 默认只发布 raw left/right。
- 不发布 depth，除非配置显式允许未矫正视差。
- 日志必须提示缺少标定 YAML 或质量指标不达标。

## 联合标定要点

这里的联合标定指左右目同步采集后，共同求解左右外参和极线矫正，不是只分别标定两个单目相机。

推荐流程：

1. 使用最终运行分辨率采集 side-by-side 图像，例如 `1280x480 MJPG@30`。
2. 每帧从同一张 side-by-side 图中拆出左/右图，保证时间同步。
3. 使用棋盘格或 Charuco 板，至少保留 30 组左右都检测成功的样本，建议 50 到 80 组。
4. 分别求左右内参和畸变。
5. 使用共同角点运行 stereo calibration，求 `R`、`T`、`E`、`F`。
6. 运行 stereo rectification，生成 `R1`、`R2`、`P1`、`P2`、`Q`。
7. SDK 用 `R1/R2/P1/P2/Q` 对图像矫正后再计算 disparity/depth。

详细 SOP 见 `docs/stereo_calibration_workflow.md`。

## 构建与默认运行

从仓库根目录执行：

```bash
cd /home/robotlab/桌面/3DV
source /opt/ros/jazzy/setup.bash
cd HBV_CAM_ROS_SDK/ros2_ws
colcon build --packages-select hbv_cam_ros --symlink-install
source install/setup.bash
cd /home/robotlab/桌面/3DV
ros2 launch hbv_cam_ros hbv_cam.launch.py \
  config:=/home/robotlab/桌面/3DV/HBV_CAM_ROS_SDK/config/hbv_cam_ros_sdk.example.yaml
```

默认 YAML 是安全配置：

- 发布 `/hbv_cam/left/image_raw`
- 发布 `/hbv_cam/right/image_raw`
- 发布 `/hbv_cam/left/camera_info`
- 发布 `/hbv_cam/right/camera_info`
- 不发布 rectified/disparity/depth，因为当前还没有 `hbv_stereo_calibration.yaml`

默认 YAML 验证脚本：

```bash
HBV_CAM_ROS_SDK/scripts/validate_default_yaml.sh \
  HBV_CAM_ROS_SDK/results/default_yaml_validation
```

标定完成后，把 `config/hbv_cam_ros_sdk.example.yaml` 中这些开关改成 true：

```yaml
publish:
  rectified_left: true
  rectified_right: true
  disparity: true
  depth: true
calibration:
  stereo_yaml: "HBV_CAM_ROS_SDK/config/hbv_stereo_calibration.yaml"
  require_calibration_for_depth: true
```

然后重新 launch。节点会读取 `R1/R2/P1/P2/Q`，先矫正左右图，再计算 SGBM disparity 和 `32FC1` 米制 depth。

## 标定脚本

采集标定数据：

```bash
python3 HBV_CAM_ROS_SDK/scripts/capture_calibration_dataset.py \
  --count 50 \
  --interval 1.0 \
  --pattern-cols 9 \
  --pattern-rows 6 \
  --square-size-m 0.025 \
  --out-dir HBV_CAM_ROS_SDK/calibration/datasets/latest
```

联合标定并导出 SDK YAML：

```bash
python3 HBV_CAM_ROS_SDK/scripts/calibrate_stereo_from_pairs.py \
  --left-dir HBV_CAM_ROS_SDK/calibration/datasets/latest/left \
  --right-dir HBV_CAM_ROS_SDK/calibration/datasets/latest/right \
  --pattern-cols 9 \
  --pattern-rows 6 \
  --square-size-m 0.025 \
  --output HBV_CAM_ROS_SDK/config/hbv_stereo_calibration.yaml \
  --report HBV_CAM_ROS_SDK/results/stereo_calibration_report.json
```

## 执行记录

- 2026-07-04：创建任务条目，状态设为 `ready`。
- 2026-07-04：新增 `config/hbv_cam_ros_sdk.example.yaml`，定义 ROS SDK 目标配置 schema。
- 2026-07-04：新增 `docs/stereo_calibration_workflow.md`，说明双目联合标定流程、YAML 产物和验证指标。
- 2026-07-04：实现 ROS 2 package `hbv_cam_ros`，包含 `hbv_cam_node`、launch、包内默认 YAML、标定 YAML 解析和 CameraInfo 发布。
- 2026-07-04：实现默认 YAML 实机验证脚本 `scripts/validate_default_yaml.sh`。
- 2026-07-04：实现标定采集脚本 `scripts/capture_calibration_dataset.py` 和 OpenCV 联合标定脚本 `scripts/calibrate_stereo_from_pairs.py`。

## 验证结果

- Python 编译：

```bash
python3 -m py_compile \
  HBV_CAM_ROS_SDK/ros2_ws/src/hbv_cam_ros/hbv_cam_ros/*.py \
  HBV_CAM_ROS_SDK/scripts/*.py \
  HBV_CAM/hbv_cam_sdk.py
```

结果：通过。

- ROS 2 包构建：

```bash
source /opt/ros/jazzy/setup.bash
cd HBV_CAM_ROS_SDK/ros2_ws
colcon build --packages-select hbv_cam_ros --symlink-install
```

结果：通过，`1 package finished`。

- 默认 YAML 实机验证：

```bash
HBV_CAM_ROS_SDK/scripts/validate_default_yaml.sh \
  HBV_CAM_ROS_SDK/results/default_yaml_validation
```

结果：通过。节点打开 `/dev/v4l/by-id/usb-STYT_241029_K_USB_Camera_01.00.00-video-index0`，实际参数为 `1280x480 MJPG@30`。发布 topic 包含：

- `/hbv_cam/left/image_raw`
- `/hbv_cam/right/image_raw`
- `/hbv_cam/left/camera_info`
- `/hbv_cam/right/camera_info`

`CameraInfo` 当前宽高为 `640x480`，未标定时内参矩阵为空/零值，符合安全降级策略。左右图像 `topic hz` 在本次验证中约 `15 Hz`，低于 UVC 报告的 `30 FPS`，需要后续单独排查 ROS 发布/读取循环和设备实际输出节奏。

## 复现与交付物

- `config/hbv_cam_ros_sdk.example.yaml`
- `docs/stereo_calibration_workflow.md`
- `ros2_ws/src/hbv_cam_ros`
- `scripts/validate_default_yaml.sh`
- `scripts/capture_calibration_dataset.py`
- `scripts/calibrate_stereo_from_pairs.py`
- `results/default_yaml_validation/launch_summary.txt`
- `results/default_yaml_validation/topics.txt`
- `results/default_yaml_validation/left_hz.txt`
- `results/default_yaml_validation/right_hz.txt`
- `results/default_yaml_validation/left_camera_info_once.yaml`
- `results/default_yaml_validation/right_camera_info_once.yaml`

## 完成总结

### 2026-07-04

完成 HBV_CAM ROS 2 SDK 第一版：默认 YAML 可实机发布左右目 raw 图和 CameraInfo；已实现标定 YAML 解析、矫正图、SGBM disparity/depth 发布路径和联合标定采集/求解脚本。可靠米制 depth 仍需要实际采集标定板数据生成 hbv_stereo_calibration.yaml 后验证。

## 决策记录

- 2026-07-04：默认目标 ROS 版本沿用本项目已验证环境 ROS 2 Jazzy。
- 2026-07-04：默认以标定 YAML 作为 depth 发布前置条件。原因：未矫正双目直接 SGBM 只能验证链路，不能保证 metric depth。

## 遗留问题

- 需要实际采集标定板数据并生成 `hbv_stereo_calibration.yaml`。
- 需要标定后实机验证 rectified/disparity/depth topic、depth 数值尺度和标定质量指标。
- 默认 YAML 下图像发布约 `15 Hz`，后续如果需要满 `30 FPS`，要排查 OpenCV V4L2 读取、ROS Python 发布频率和 USB 带宽。
