import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import TimerAction
from launch_ros.actions import Node


def generate_launch_description():
    package_share = get_package_share_directory('autopatrol_robot')
    patrol_config = os.path.join(package_share, 'config', 'patrol_config.yaml')

    speaker_node = Node(
        package='autopatrol_robot',
        executable='speaker_node',
        name='speaker',
        output='screen',
    )

    patrol_node = Node(
        package='autopatrol_robot',
        executable='patrol_node',
        name='patrol_node',
        output='screen',
        parameters=[patrol_config],
    )

    return LaunchDescription([
        speaker_node,
        TimerAction(period=1.0, actions=[patrol_node]),
    ])
