# HBV_CAM 双目联合标定流程

## 目标

为 HBV_CAM 生成 ROS 2 SDK 可直接加载的双目标定 YAML。标定结果必须包含左右相机内参、畸变参数、左右外参、基线、极线矫正矩阵、投影矩阵和验证指标。

## 联合标定定义

这里的联合标定不是只分别标定左右相机，而是：

1. 同一时刻保存左右目图像对。
2. 在每一对图像中检测同一个标定板角点。
3. 先估计左右相机各自内参和畸变。
4. 再用同一批左右角点共同求解右相机相对左相机的 `R`、`T`。
5. 基于 `R`、`T` 做 stereo rectification，得到 `R1`、`R2`、`P1`、`P2`、`Q`。

深度计算必须使用矫正后的左右图像。未矫正图像直接 SGBM 只能作为链路验证，不能作为可靠 metric depth。

## 推荐标定板

- 优先：Charuco 板，角点 ID 稳定，遮挡容忍度高。
- 可选：棋盘格，例如 `9x6` 内角点，方格边长建议 `20mm` 或 `25mm`。
- 标定板必须平整、尺寸已知，并在任务文档中记录 `pattern_size` 和 `square_size_m`。

## 数据采集

采集要求：

- 使用最终运行分辨率采集，例如 `1280x480 MJPG@30`，拆成左右各 `640x480`。
- 左右图像必须来自同一帧 side-by-side 图像，不能分别从两个不同时刻读取。
- 至少采集 30 组有效图像，建议 50 到 80 组。
- 覆盖近、中、远距离，覆盖画面中心、四角和边缘。
- 标定板要有俯仰、偏航、滚转角度变化，不要只正对相机。
- 去掉运动模糊、过曝、角点检测不完整的样本。

建议目录：

```text
HBV_CAM_ROS_SDK/calibration/datasets/<date>/
  left/000001.png
  right/000001.png
  ...
  board.yaml
```

`board.yaml` 示例：

```yaml
type: checkerboard
pattern_cols: 9
pattern_rows: 6
square_size_m: 0.025
```

## OpenCV 标定步骤

1. 对每一组左右图像分别检测角点，并保留左右都成功检测的样本。
2. 用左图角点运行 `calibrateCamera`，得到 `K_left`、`D_left`。
3. 用右图角点运行 `calibrateCamera`，得到 `K_right`、`D_right`。
4. 用左右共同角点运行 `stereoCalibrate`：
   - 初始值使用第 2、3 步的内参。
   - 默认使用 `CALIB_FIX_INTRINSIC` 固定内参，只求左右外参。
   - 输出 `R`、`T`、`E`、`F`。
5. 运行 `stereoRectify`，得到 `R1`、`R2`、`P1`、`P2`、`Q`。
6. 运行 `initUndistortRectifyMap`，在 SDK 启动时预计算 remap 表。

## 验证指标

任务完成时至少记录：

- 左相机 RMS reprojection error。
- 右相机 RMS reprojection error。
- stereo RMS reprojection error。
- 有效样本数和剔除样本数。
- 左右矫正后同名角点的垂直像素误差，建议 mean < 1 px。
- 已知距离物体的深度误差，至少用 3 个距离点验证。

如果 stereo RMS 明显偏高，优先检查：

- 标定板尺寸是否填错。
- 左右图像是否不是同一时刻。
- 左右目顺序是否反了。
- 图像是否未按 side-by-side 中线正确切分。
- 标定板是否弯曲或打印比例不准确。

## ROS 2 YAML 产物

SDK 需要读取一个统一 stereo YAML，建议字段如下：

```yaml
image_width: 640
image_height: 480
left:
  camera_matrix: [fx, 0, cx, 0, fy, cy, 0, 0, 1]
  distortion_model: plumb_bob
  distortion_coefficients: [k1, k2, p1, p2, k3]
  rectification_matrix: [r11, r12, r13, r21, r22, r23, r31, r32, r33]
  projection_matrix: [fxp, 0, cxp, 0, 0, fyp, cyp, 0, 0, 0, 1, 0]
right:
  camera_matrix: [fx, 0, cx, 0, fy, cy, 0, 0, 1]
  distortion_model: plumb_bob
  distortion_coefficients: [k1, k2, p1, p2, k3]
  rectification_matrix: [r11, r12, r13, r21, r22, r23, r31, r32, r33]
  projection_matrix: [fxp, 0, cxp, tx, 0, fyp, cyp, 0, 0, 0, 1, 0]
stereo:
  R: [r11, r12, r13, r21, r22, r23, r31, r32, r33]
  T: [tx_m, ty_m, tz_m]
  baseline_m: 0.0
  Q: [q00, q01, q02, q03, q10, q11, q12, q13, q20, q21, q22, q23, q30, q31, q32, q33]
quality:
  left_rms: 0.0
  right_rms: 0.0
  stereo_rms: 0.0
  rectified_vertical_error_px_mean: 0.0
  valid_pairs: 0
```

ROS `CameraInfo` 中：

- `K` 使用对应相机内参。
- `D` 使用畸变参数。
- `R` 使用 `R1` / `R2`。
- `P` 使用 `P1` / `P2`。
- 右目 `P[3]` 应包含 `-fx * baseline` 形式的平移项。

## SDK 降级规则

- 没有标定 YAML：只允许发布 raw left/right；不发布 depth，除非配置显式允许 `unsafe_unrectified_disparity`。
- 标定 YAML 存在但质量指标不达标：发布 raw 和 rectified，可选择拒绝发布 depth，并打印明确 warning。
- 标定 YAML 通过：发布 raw、rectified、CameraInfo、disparity、depth。

