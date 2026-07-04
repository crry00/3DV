# HBV_CAM SDK 与双目深度链路

## 任务元信息

- 任务ID：HBV_CAM
- 状态：todo
- 优先级：P1
- 创建时间：2026-07-04

## 目标

为 HBV_CAM 寻找或封装 SDK 接口，完成相机基本操作、双目图像获取和后端深度图计算。

## 验收标准

- 确认 HBV_CAM 型号、接口、系统识别方式和已有资料。
- 优先验证是否存在可用开源 SDK 或协议资料。
- 没有现成 SDK 时给出最小可用封装方案。
- 实现双目图像获取，并记录深度图计算链路和验证结果。

## 当前计划

- 型号按本目录资料确认为 `HBVCAM-4M2214HD-2 V11`，接口为 USB 2.0 UVC。
- SDK 路线采用 OpenCV/V4L2 最小封装：设备枚举、稳定 by-id 路径、MJPG/YUYV 参数设置、左右目拆帧和 SGBM 视差。
- 深度图先输出未标定视差；如果后续提供焦距和基线，再输出 metric depth。

## 执行记录

- 2026-07-04：读取 `相机参数说明.md`，确认该模组为 USB 2.0、Linux UVC、OV4689 双目模组，支持 YUY2/MJPEG。资料推荐高分辨率走 MJPEG。
- 2026-07-04：公开资料核对到 `HBVCAM-4M2214HD-2 V11` 官方产品页，页面标注 Linux with UVC、MJPEG/YUY2 输出和 `1280x480 MJPEG 30 FPS` 等传输规格。未找到必须依赖的公开专有 SDK；对 UVC 相机，Linux 下可直接走 V4L2。
- 2026-07-04：实机枚举到 USB 设备 `1bcf:0b15 Sunplus Innovation Technology Inc. USB Camera`。
- 2026-07-04：系统识别：
  - 采集接口：`/dev/video6`
  - 非采集接口：`/dev/video7`
  - 稳定路径：`/dev/v4l/by-id/usb-STYT_241029_K_USB_Camera_01.00.00-video-index0`
  - driver：`uvcvideo`
  - serial：`STYT_241029_K_USB_Camera_01.00.00`
- 2026-07-04：新增 `hbv_cam_sdk.py`，实现 UVC 设备枚举、HBV 候选设备匹配、OpenCV/V4L2 打开、side-by-side 左右目拆分、SGBM 视差和可选 metric depth 转换。
- 2026-07-04：新增脚本：
  - `scripts/probe_hbv_cam.py`
  - `scripts/capture_stereo_pair.py`
  - `scripts/compute_stereo_depth.py`

## 验证结果

- 语法检查：

```bash
python3 -m py_compile HBV_CAM/hbv_cam_sdk.py HBV_CAM/scripts/*.py
```

结果：通过。

- 模式探测：

```bash
python3 - <<'PY' | tee HBV_CAM/results/mode_probe.txt
import cv2, time
path='/dev/v4l/by-id/usb-STYT_241029_K_USB_Camera_01.00.00-video-index0'
settings=[('MJPG',1280,480),('MJPG',2560,720),('MJPG',2160,1080),('YUYV',1280,480)]
for fourcc,w,h in settings:
    cap=cv2.VideoCapture(path, cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*fourcc))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
    cap.set(cv2.CAP_PROP_FPS, 30)
    time.sleep(0.2)
    ok, frame = cap.read()
    got=(int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)), cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FOURCC)))
    print(fourcc,w,h,'opened',cap.isOpened(),'read',ok,'shape',None if not ok else frame.shape,'got',got)
    cap.release()
PY
```

结果：`1280x480 MJPG@30`、`2560x720 MJPG@30`、`2160x1080 MJPG@30`、`1280x480 YUYV@10` 均能打开并读取；与 USB2.0 下 MJPEG 更适合高帧率的预期一致。

- 双目采集：

```bash
python3 HBV_CAM/scripts/probe_hbv_cam.py \
  --width 1280 --height 480 --fourcc MJPG --fps 30 \
  --out-dir HBV_CAM/results/probe_1280x480
python3 HBV_CAM/scripts/capture_stereo_pair.py \
  --width 1280 --height 480 --fourcc MJPG --fps 30 \
  --out-dir HBV_CAM/results/capture_1280x480
```

结果：打开稳定 by-id 路径成功，实际参数为 `1280x480 MJPG@30`；side-by-side 原图 shape 为 `480x1280x3`，左/右目各为 `480x640x3`。

- 后端视差计算：

```bash
left=$(ls -t HBV_CAM/results/capture_1280x480/*_left.png | head -n1)
right=${left/_left.png/_right.png}
python3 HBV_CAM/scripts/compute_stereo_depth.py \
  --left "$left" --right "$right" \
  --out-dir HBV_CAM/results/depth_1280x480 \
  --num-disparities 128 --block-size 5
```

结果：SGBM 视差图生成成功。当前样本有效视差像素 `119076`，有效比例 `0.388`。由于未做双目标定和极线矫正，该结果作为链路验证和粗视差可视化，不作为最终 metric depth。

## 复现与交付物

- 最小 SDK：`HBV_CAM/hbv_cam_sdk.py`
- 探测脚本：`HBV_CAM/scripts/probe_hbv_cam.py`
- 采集脚本：`HBV_CAM/scripts/capture_stereo_pair.py`
- 视差/深度脚本：`HBV_CAM/scripts/compute_stereo_depth.py`
- 关键结果：
  - `HBV_CAM/results/probe_1280x480/probe.json`
  - `HBV_CAM/results/probe_1280x480/frame_side_by_side.png`
  - `HBV_CAM/results/probe_1280x480/left.png`
  - `HBV_CAM/results/probe_1280x480/right.png`
  - `HBV_CAM/results/capture_1280x480/*_side_by_side.png`
  - `HBV_CAM/results/capture_1280x480/*_left.png`
  - `HBV_CAM/results/capture_1280x480/*_right.png`
  - `HBV_CAM/results/depth_1280x480/disparity_px.npy`
  - `HBV_CAM/results/depth_1280x480/disparity_color.png`
  - `HBV_CAM/results/depth_1280x480/depth_meta.json`
- 资料来源：
  - 本地资料：`HBV_CAM/相机参数说明.md`
  - 官方产品页：https://www.hbvcamera.com/4-mega-pixel-usb-cameras/4m-pixel-hd-dual-lens-3d-synchronous-cmos-camera-module.html

## 完成总结


### 2026-07-04

完成 HBV_CAM UVC/V4L2 最小 SDK、双目 side-by-side 采集、左右目拆分和 SGBM 视差链路；当前缺少标定参数，因此输出未标定视差而非可靠米制深度。

已完成 HBV_CAM 的最小可用 SDK 封装和双目处理链路。当前相机可通过 Linux UVC/V4L2 打开，`1280x480 MJPG@30` 能稳定读取并拆分为左右目 `640x480` 图像；后端已能基于 OpenCV SGBM 输出视差图。由于缺少该相机的标定参数，当前只完成未标定视差，不把结果声明为可靠米制深度。

## 决策记录

- 2026-07-04：采用 UVC/V4L2 封装而不是等待厂商 SDK。原因：设备明确支持 Linux UVC，实机可直接从 `/dev/video6` 读取；当前验收目标是基本操作、双目取流和后端深度链路。
- 2026-07-04：默认使用 `1280x480 MJPG@30`。原因：该分辨率可拆为左右目 `640x480`，带宽和处理成本最低，适合先完成可复现验证。
- 2026-07-04：深度输出默认停在 disparity。原因：没有焦距、基线和畸变/外参标定时，metric depth 不可信。

## 遗留问题

- 需要棋盘格/Charuco 标定，获得左右相机内参、畸变、R/T、基线和 rectification map。
- 标定完成后再把 `compute_stereo_depth.py` 扩展为先矫正再 SGBM，并传入 `--focal-px`、`--baseline-m` 输出米制深度。
- 当前 SGBM 样本受场景纹理、曝光和未矫正影响，有效视差比例只有约 `38.8%`，不能代表最终算法质量。
