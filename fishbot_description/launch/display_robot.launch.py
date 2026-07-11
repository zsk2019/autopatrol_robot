from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

import os


def generate_launch_description():
    package_share_dir = get_package_share_directory('fishbot_description')
    default_urdf_path = os.path.join(package_share_dir, 'urdf', 'first_robot.urdf.xacro')
    default_rviz_cfg_path = os.path.join(
        package_share_dir, 'config', 'rviz', 'display_model.rviz'
    )

    urdf_path_arg = DeclareLaunchArgument(
        'model_path',
        default_value=default_urdf_path,
        description='Path to the robot URDF file',
    )

    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{
            'robot_description': [
                Command(['xacro ', LaunchConfiguration('model_path')])
            ],
        }],
    )

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', default_rviz_cfg_path],
    )

    return LaunchDescription([
        urdf_path_arg,
        robot_state_publisher_node,
        rviz_node,
    ])
