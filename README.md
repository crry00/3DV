# 3DV Project Workspace

这是一个面向 3D Vision / RGB-D / 双目视觉实验与工程封装的项目工作区。当前重点是围绕 RealSense、UVC 双目相机、单目深度网络、SLAM/VIO 和 ROS 2 实时发布链路，形成可复现的脚本、SDK、验证结果和任务归档。

本仓库的另一个核心特点是：项目管理不是只靠聊天记录，而是由 Agent 执行、仓库文档沉淀、飞书 Lark 远程协作三者组成一个闭环。需求不清楚时，Agent 会把问题写入本地任务系统并同步到飞书；用户可以在远程或手机端回答，Agent 再拉取回答继续执行。

## 项目方向

当前项目围绕以下 3DV 工作展开：

- RealSense D435i RGB-D 数据流、RTAB-Map、OpenVINS、ORB-SLAM3 验证。
- RealSense RGB 单目深度网络推理，并与 RealSense depth 做对比。
- RealSense + Depth Anything V2 的 ROS 2 实时视频流节点。
- HBV UVC 双目相机的最小 SDK、左右目拆帧、视差计算。
- HBV 双目相机 ROS 2 SDK、YAML 配置、CameraInfo、标定流程和深度发布链路。

## 已完成模块

| 模块 | 说明 | 文档 |
| --- | --- | --- |
| RealSense SLAM | D435i RealSense SDK / ROS 2、RTAB-Map、OpenVINS、ORB-SLAM3 验证工作区 | [realsense_slam/README.md](realsense_slam/README.md) |
| RealSense 深度估计 | Depth Anything V2 Small ONNX 单帧推理，与 RealSense depth 做仿射拟合对比 | [realsense_depth_estimation/README.md](realsense_depth_estimation/README.md) |
| RealSense 实时网络深度 | ROS 2 节点同步发布原图、网络深度、网络伪彩色深度、RealSense depth 和推理统计 | [realsense_depth_realtime_ros/README.md](realsense_depth_realtime_ros/README.md) |
| HBV 相机最小 SDK | UVC/V4L2 枚举、MJPG/YUYV 取流、左右目拆分、SGBM 视差链路 | [HBV_CAM/README.md](HBV_CAM/README.md) |
| HBV ROS 2 SDK | YAML 驱动的双目图像、CameraInfo、矫正图、disparity/depth 发布和联合标定 SOP | [HBV_CAM_ROS_SDK/README.md](HBV_CAM_ROS_SDK/README.md) |

完整完成记录见 [FINISH.md](FINISH.md)。未完成任务和开放问题见 [TODO.md](TODO.md)。

## 快速入口

查看项目状态：

```bash
cd /home/robotlab/桌面/3DV
python3 tools/projectctl.py status
python3 tools/projectctl.py validate
```

运行 RealSense 单目网络深度 ROS 2 节点：

```bash
cd /home/robotlab/桌面/3DV
source realsense_depth_realtime_ros/scripts/env.sh

ros2 launch mono_depth_ros mono_depth.launch.py \
  config:=/home/robotlab/桌面/3DV/realsense_depth_realtime_ros/config/mono_depth.small.yaml
```

运行 RealSense 单目网络深度一键验证：

```bash
cd /home/robotlab/桌面/3DV
realsense_depth_realtime_ros/scripts/validate_realtime_stream.sh
```

运行 HBV 双目 ROS 2 SDK 默认配置：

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

## Agent + Lark 协作特色

本仓库内置了项目完成系统，目标是让 Agent 可以持续推进项目，而不是把关键信息散落在对话里。

核心文件：

- [RULE.md](RULE.md)：项目执行规则、状态机、模糊需求处理方式。
- `.project-system/tasks.json`：结构化任务事实源。
- `.project-system/questions.json`：结构化问题队列。
- [TODO.md](TODO.md)：自动生成的未完成任务看板。
- [FINISH.md](FINISH.md)：自动生成的完成任务归档。
- 每个任务自己的 `README.md`：过程、命令、验证结果、完成总结和遗留问题。

协作流程：

1. 用户提出目标，Agent 创建或更新项目级任务。
2. Agent 执行代码、实验、验证和文档沉淀。
3. 遇到影响方向或验收标准的模糊点，Agent 用 `projectctl.py ask` 创建问题。
4. 问题同步到飞书 Base 的 `Questions` 表，用户可远程回答。
5. Agent 拉取回答并写回任务文档的决策记录。
6. 任务完成后必须补齐对应任务 README，再进入 [FINISH.md](FINISH.md)。

常用命令：

```bash
# 查看任务和问题状态
python3 tools/projectctl.py status

# 生成或刷新 TODO.md / FINISH.md
python3 tools/projectctl.py sync-index

# 校验任务系统数据和完成任务文档
python3 tools/projectctl.py validate

# 同步本地任务和问题到飞书 Base
python3 tools/projectctl.py sync-lark

# 拉取飞书回答并应用到本地任务文档
python3 tools/projectctl.py apply-answers
```

## 任务完成标准

项目级任务不是“代码能跑一下”就结束。完成前至少需要：

- 有对应任务 README。
- 写清目标、验收标准、执行记录、验证结果、复现命令和完成总结。
- 有实际验证证据，例如 topic 列表、日志、benchmark JSON、图像结果或标定结果。
- 通过 `python3 tools/projectctl.py validate`。
- 如启用飞书，运行 `python3 tools/projectctl.py sync-lark` 同步状态。

## 仓库约定

- ROS 2 版本：Jazzy。
- 主要系统环境：Ubuntu 24.04。
- 大模型权重、构建目录、日志和本地密钥不提交。
- 需要长期复用的结论写入仓库文档，不只保留在聊天里。
- 新的 3DV 子任务优先新增独立目录和任务 README，避免把多个实验混在一个脚本里。
