"""
순찰 노드 + 웹 대시보드를 한 번에 실행한다.
(Gazebo 와 Nav2 는 TurtleBot3 공식 launch 로 먼저 띄운다 — README 참고)

    ros2 launch patrol_robot patrol.launch.py
    ros2 launch patrol_robot patrol.launch.py use_sim_time:=false
    ros2 launch patrol_robot patrol.launch.py waypoints_file:=/path/to/my_waypoints.yaml
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    default_waypoints = os.path.join(
        get_package_share_directory('patrol_robot'), 'config', 'waypoints.yaml')

    use_sim_time = LaunchConfiguration('use_sim_time')
    waypoints_file = LaunchConfiguration('waypoints_file')

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true',
                              description='Gazebo 시뮬레이션 시계 사용 여부'),
        DeclareLaunchArgument('waypoints_file', default_value=default_waypoints,
                              description='경유지 파라미터 YAML'),
        Node(
            package='patrol_robot',
            executable='patrol_node',
            name='patrol_node',
            output='screen',
            parameters=[waypoints_file, {'use_sim_time': use_sim_time}],
        ),
        Node(
            package='patrol_robot',
            executable='dashboard_server',
            name='dashboard_node',
            output='screen',
            parameters=[{'use_sim_time': use_sim_time}],
        ),
    ])
