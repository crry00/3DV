# TODO

> 本文件由 `python3 tools/projectctl.py sync-index` 生成。不要在这里回答问题；远程回答请使用飞书 `Questions` 表，本地兜底用 `python3 tools/projectctl.py answer-local`。

## 任务看板

| 任务ID | 状态 | 优先级 | 当前阻塞 | 下一步 | 验收标准 | 任务文档 | 更新时间 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| realsense_slam | finished | P0 | - | 整理剩余验收项，确认是否还需要补充 OpenVINS IMU 权限修复后的实机验证。 | RealSense 设备可稳定发布 RGB、depth、infra 和必要 IMU 数据<br>至少一个 RGB-D SLAM 方案完成实机验证并保留命令、日志和结果<br>至少一个数据集验证流程可复现<br>任务文档包含安装、运行、验证、常见问题和未解决风险 | [realsense_slam/README.md](realsense_slam/README.md) | 2026-07-04 |
| realsense_depth_estimation | finished | P1 | - | 进入任务前先澄清模型偏好、实时性要求和对比数据采集方式。 | 明确选用的单目深度模型、部署方式和运行环境<br>能够读取 RealSense RGB 图像并输出单目深度估计<br>能够与 RealSense depth 对齐或采样对比<br>输出定量指标、可视化结果和鲁棒性结论 | [realsense_depth_estimation/README.md](realsense_depth_estimation/README.md) | 2026-07-04 |
| HBV_CAM | finished | P1 | - | 进入任务前先澄清相机型号、连接方式、系统识别信息和是否允许逆向封装。 | 确认 HBV_CAM 型号、接口、系统识别方式和已有资料<br>优先验证是否存在可用开源 SDK 或协议资料<br>没有现成 SDK 时给出最小可用封装方案<br>实现双目图像获取，并记录深度图计算链路和验证结果 | [HBV_CAM/README.md](HBV_CAM/README.md) | 2026-07-04 |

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
