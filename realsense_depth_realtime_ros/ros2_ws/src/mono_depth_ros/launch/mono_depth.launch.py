from __future__ import annotations

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description() -> LaunchDescription:
    default_config = PathJoinSubstitution(
        [FindPackageShare("mono_depth_ros"), "config", "mono_depth.default.yaml"]
    )
    config_arg = DeclareLaunchArgument(
        "config",
        default_value=default_config,
        description="Path to mono_depth_ros YAML config.",
    )
    return LaunchDescription(
        [
            config_arg,
            Node(
                package="mono_depth_ros",
                executable="mono_depth_node",
                name="mono_depth_ros",
                output="screen",
                parameters=[LaunchConfiguration("config")],
            ),
        ]
    )
