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

- 创建 ROS 2 Python package，建议包名 `hbv_cam_ros`，节点名 `hbv_cam_node`。
- 复用 `HBV_CAM/hbv_cam_sdk.py` 的 UVC/V4L2 打开、左右目拆帧和 SGBM 视差能力，避免重新写相机底层访问。
- 先实现 raw left/right `sensor_msgs/Image` 发布，再实现 `CameraInfo`、rectified left/right、disparity/depth。
- 配置入口使用 `config/hbv_cam_ros_sdk.example.yaml` 的字段，后续实现时可以直接复制为默认配置。
- 标定流程按 `docs/stereo_calibration_workflow.md` 执行，标定产物输出为统一 stereo YAML。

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

## 执行记录

- 2026-07-04：创建任务条目，状态设为 `ready`。
- 2026-07-04：新增 `config/hbv_cam_ros_sdk.example.yaml`，定义 ROS SDK 目标配置 schema。
- 2026-07-04：新增 `docs/stereo_calibration_workflow.md`，说明双目联合标定流程、YAML 产物和验证指标。

## 验证结果

- 待验证

## 复现与交付物

- `config/hbv_cam_ros_sdk.example.yaml`
- `docs/stereo_calibration_workflow.md`

## 完成总结

- 待任务完成时补充

## 决策记录

- 2026-07-04：默认目标 ROS 版本沿用本项目已验证环境 ROS 2 Jazzy。
- 2026-07-04：默认以标定 YAML 作为 depth 发布前置条件。原因：未矫正双目直接 SGBM 只能验证链路，不能保证 metric depth。

## 遗留问题

- 需要实现 ROS 2 package。
- 需要实际采集标定板数据并生成 `hbv_stereo_calibration.yaml`。
- 需要实机验证 topic、帧率、CameraInfo、depth 数值尺度和标定质量指标。
