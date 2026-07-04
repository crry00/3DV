# FINISH

> 本文件由 `python3 tools/projectctl.py sync-index` 生成。只记录已完成或已归档任务。

## 完成任务

| 任务ID | 状态 | 成果文档 | 完成证据 | 更新时间 |
| --- | --- | --- | --- | --- |
| realsense_slam | finished | [realsense_slam/README.md](realsense_slam/README.md) | realsense_slam/docs/05_validation_report.md<br>realsense_slam/results/realsense_rgbd_topic_check.txt<br>realsense_slam/results/rtabmap_validation.txt<br>realsense_slam/results/openvins_d435i_validation.txt<br>realsense_slam/results/orbslam3_validation.txt | 2026-07-04 |
| realsense_depth_estimation | finished | [realsense_depth_estimation/README.md](realsense_depth_estimation/README.md) | realsense_depth_estimation/results/sample_ros2_pair/meta.json<br>realsense_depth_estimation/results/depth_anything_sample/inference_meta.json<br>realsense_depth_estimation/results/depth_compare_sample/metrics.json | 2026-07-04 |
| HBV_CAM | finished | [HBV_CAM/README.md](HBV_CAM/README.md) | HBV_CAM/results/probe_1280x480/probe.json<br>HBV_CAM/results/mode_probe.txt<br>HBV_CAM/results/capture_1280x480/20260704_144725_meta.json<br>HBV_CAM/results/depth_1280x480/depth_meta.json | 2026-07-04 |
| HBV_CAM_ROS_SDK | finished | [HBV_CAM_ROS_SDK/README.md](HBV_CAM_ROS_SDK/README.md) | HBV_CAM_ROS_SDK/results/default_yaml_validation/topics.txt<br>HBV_CAM_ROS_SDK/results/default_yaml_validation/left_hz.txt<br>HBV_CAM_ROS_SDK/results/default_yaml_validation/right_hz.txt<br>HBV_CAM_ROS_SDK/results/default_yaml_validation/left_camera_info_once.yaml<br>HBV_CAM_ROS_SDK/results/default_yaml_validation/right_camera_info_once.yaml<br>HBV_CAM_ROS_SDK/ros2_ws/src/hbv_cam_ros/package.xml<br>HBV_CAM_ROS_SDK/scripts/calibrate_stereo_from_pairs.py | 2026-07-04 |
| realsense_depth_realtime_ros | finished | [realsense_depth_realtime_ros/README.md](realsense_depth_realtime_ros/README.md) | realsense_depth_realtime_ros/README.md<br>realsense_depth_realtime_ros/results/realtime_small_validation/topics.txt<br>realsense_depth_realtime_ros/results/realtime_small_validation/stats_once.yaml<br>realsense_depth_realtime_ros/results/realtime_small_validation/mono_depth_launch_summary.txt<br>realsense_depth_realtime_ros/results/model_benchmark_small_base_q4.json<br>realsense_depth_realtime_ros/ros2_ws/src/mono_depth_ros/package.xml<br>realsense_depth_realtime_ros/scripts/benchmark_depth_models.py | 2026-07-04 |

## 归档要求

- 每个完成任务必须在任务 Markdown 中保留目标、关键过程、验证结果、遗留问题和可复现命令。
- 项目级提交前运行 `python3 tools/projectctl.py validate` 和必要的任务验证命令。
- 如果任务已同步到飞书，运行 `python3 tools/projectctl.py sync-lark` 更新远程状态。
