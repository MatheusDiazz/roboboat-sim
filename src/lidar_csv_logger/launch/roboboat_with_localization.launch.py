#!/usr/bin/env python3
"""
Roboboat Launch File with Robot Localization
Launches Gazebo simulation with complete sensor suite and dual EKF localization
"""

from launch import LaunchDescription
from launch.actions import ExecuteProcess
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    # Get package directories
    lidar_csv_logger_dir = get_package_share_directory('lidar_csv_logger')

    # Path to roboboat SDF world file
    roboboat_sdf = os.path.join(
        os.getenv("HOME"), "ros2_ws", "src", "lidar_csv_logger", "worlds", "roboboatTest.sdf"
    )

    # Path to robot_localization config file
    localization_config = os.path.join(
        lidar_csv_logger_dir, 'config', 'dual_ekf_navsat_roboboat.yaml'
    )

    return LaunchDescription([
        # ========== Gazebo Simulation ==========
        ExecuteProcess(
            cmd=["gz", "sim", "-r", "-v4", roboboat_sdf],
            output="screen",
            name="gazebo"
        ),

        # ========== Sensor Bridges (Gazebo -> ROS2) ==========

        # Bridge LiDAR point cloud
        ExecuteProcess(
            cmd=[
                "ros2", "run", "ros_gz_bridge", "parameter_bridge",
                "/lidar/points@sensor_msgs/msg/PointCloud2@gz.msgs.PointCloudPacked"
            ],
            output="screen",
            name="lidar_bridge"
        ),

        # Bridge IMU sensor
        ExecuteProcess(
            cmd=[
                "ros2", "run", "ros_gz_bridge", "parameter_bridge",
                "/imu@sensor_msgs/msg/Imu@gz.msgs.IMU"
            ],
            output="screen",
            name="imu_bridge"
        ),

        # Bridge GPS sensor
        ExecuteProcess(
            cmd=[
                "ros2", "run", "ros_gz_bridge", "parameter_bridge",
                "/gps/fix@sensor_msgs/msg/NavSatFix@gz.msgs.NavSat"
            ],
            output="screen",
            name="gps_bridge"
        ),

        # Bridge RGB camera
        ExecuteProcess(
            cmd=[
                "ros2", "run", "ros_gz_bridge", "parameter_bridge",
                "/rs_front/image@sensor_msgs/msg/Image@gz.msgs.Image"
            ],
            output="screen",
            name="rgb_camera_bridge"
        ),

        # Bridge depth camera
        ExecuteProcess(
            cmd=[
                "ros2", "run", "ros_gz_bridge", "parameter_bridge",
                "/rs_front/depth_image@sensor_msgs/msg/Image@gz.msgs.Image"
            ],
            output="screen",
            name="depth_camera_bridge"
        ),

        # Bridge camera point cloud
        ExecuteProcess(
            cmd=[
                "ros2", "run", "ros_gz_bridge", "parameter_bridge",
                "/rs_front/points@sensor_msgs/msg/PointCloud2@gz.msgs.PointCloudPacked"
            ],
            output="screen",
            name="camera_pointcloud_bridge"
        ),

        # ========== Robot Localization Nodes ==========

        # EKF for local odometry (odom frame)
        # Fuses: IMU only
        # Publishes: /odometry/local
        Node(
            package='robot_localization',
            executable='ekf_node',
            name='ekf_filter_node_odom',
            output='screen',
            parameters=[localization_config],
            remappings=[
                ('odometry/filtered', 'odometry/local')
            ]
        ),

        # EKF for global odometry (map frame)
        # Fuses: IMU + GPS (via navsat_transform)
        # Publishes: /odometry/global
        Node(
            package='robot_localization',
            executable='ekf_node',
            name='ekf_filter_node_map',
            output='screen',
            parameters=[localization_config],
            remappings=[
                ('odometry/filtered', 'odometry/global')
            ]
        ),

        # Navsat Transform Node
        # Converts GPS lat/lon to local odometry frame
        # Subscribes: /gps/fix, /imu
        # Publishes: /odometry/gps, /gps/filtered
        Node(
            package='robot_localization',
            executable='navsat_transform_node',
            name='navsat_transform',
            output='screen',
            parameters=[localization_config],
            remappings=[
                ('imu', '/imu'),
                ('gps/fix', '/gps/fix'),
                ('odometry/filtered', 'odometry/global')
            ]
        ),

        # ========== Data Logger ==========

        # Roboboat logger for recording sensor data
        Node(
            package='lidar_csv_logger',
            executable='roboboat_logger',
            name='roboboat_logger',
            output='screen'
        ),
    ])
