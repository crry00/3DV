# TODO

> 本文件由 `python3 tools/projectctl.py sync-index` 生成，只显示未完成任务。不要在这里回答问题；远程回答请使用飞书 `Questions` 表，本地兜底用 `python3 tools/projectctl.py answer-local`。

## 任务看板

| 任务ID | 状态 | 优先级 | 当前阻塞 | 下一步 | 验收标准 | 任务文档 | 更新时间 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| HBV_CAM_ROS_SDK | ready | P0 | - | 创建 ROS 2 包骨架、YAML 配置 schema 和标定流程文档；先实现左右目 Image+CameraInfo 发布，再接入矫正与 SGBM depth。 | 提供 ROS 2 package 或明确的包目录，复用现有 HBV_CAM UVC/V4L2 最小 SDK<br>节点启动时读取 YAML，支持配置设备路径、分辨率、帧率、FOURCC、是否发布左右目、是否发布矫正图、是否计算并发布 disparity/depth<br>发布 sensor_msgs/Image 和 CameraInfo；深度图使用标定参数进行矫正后计算，并明确未标定时的降级行为<br>提供 launch/config 示例、运行命令、topic 列表和实机验证记录<br>补充双目联合标定流程，包括数据采集、内参/畸变、左右外参、极线矫正、YAML 产物和验证指标 | [HBV_CAM_ROS_SDK/README.md](HBV_CAM_ROS_SDK/README.md) | 2026-07-04 |

## 开放问题

暂无开放问题。

## 状态说明

- `todo`: 已登记，尚未进入澄清或执行。
- `clarifying`: AI 正在拆解需求，可能会生成非阻塞问题。
- `ready`: 需求足够明确，可以开工。
- `in_progress`: 正在执行。
- `blocked_user`: 有阻塞问题等待用户回答。
- `verifying`: 已完成主要实现，正在验证或整理证据。
- `finished`: 已达到完成标准，等待归档。
- `archived`: 已写入 FINISH 并完成项目级归档。
