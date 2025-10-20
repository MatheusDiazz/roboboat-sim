
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import TimerAction
import os
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    pkg_share = get_package_share_directory('localization_pkg')
    config_path = os.path.join(pkg_share, 'config', 'ekf.yaml')

    ekf_node = Node(
       package='robot_localization',
        executable='ekf_node',
        name='ekf_localization_node',
        output='screen',
        parameters=[config_path, {'use_sim_time': True}],
        remappings=[('/clock', '/clock')],
        arguments=['--ros-args', '--qos-reliability', 'best_effort']
    )

    # Delay EKF startup by 10 s to allow /clock to appear
    delayed_ekf = TimerAction(period=10.0, actions=[ekf_node])

    return LaunchDescription([delayed_ekf])
