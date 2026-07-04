from glob import glob
from setuptools import find_packages, setup


package_name = "hbv_cam_ros"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
        (f"share/{package_name}/launch", glob("launch/*.launch.py")),
        (f"share/{package_name}/config", glob("config/*.yaml")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="robotlab",
    maintainer_email="robotlab@example.com",
    description="ROS 2 wrapper for the HBVCAM UVC stereo camera.",
    license="MIT",
    entry_points={
        "console_scripts": [
            "hbv_cam_node = hbv_cam_ros.hbv_cam_node:main",
        ],
    },
)

