from __future__ import annotations

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description() -> LaunchDescription:
    default_config = PathJoinSubstitution(
        [FindPackageShare("hbv_cam_ros"), "config", "hbv_cam_ros_sdk.default.yaml"]
    )
    config_arg = DeclareLaunchArgument(
        "config",
        default_value=default_config,
        description="Path to the HBV camera ROS SDK YAML config.",
    )
    return LaunchDescription(
        [
            config_arg,
            SetEnvironmentVariable("HBV_CAM_REPO_ROOT", os.getcwd()),
            Node(
                package="hbv_cam_ros",
                executable="hbv_cam_node",
                name="hbv_cam_ros_sdk",
                output="screen",
                parameters=[LaunchConfiguration("config")],
            ),
        ]
    )

