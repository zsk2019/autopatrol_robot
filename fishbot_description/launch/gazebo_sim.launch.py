import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    SetEnvironmentVariable,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    package_share_dir = get_package_share_directory('fishbot_description')
    default_model_path = os.path.join(
        package_share_dir, 'urdf', 'fishbot', 'fishbot.urdf.xacro'
    )
    default_world_path = os.path.join(
        package_share_dir, 'worlds', 'room_world.sdf'
    )

    model_arg = DeclareLaunchArgument(
        'model',
        default_value=default_model_path,
        description='Path to the robot model xacro file',
    )

    world_arg = DeclareLaunchArgument(
        'world',
        default_value=default_world_path,
        description='Path to the Gazebo world file',
    )

    spawn_z_arg = DeclareLaunchArgument(
        'spawn_z',
        default_value='0.002',
        description='Initial robot spawn height',
    )

    robot_description = ParameterValue(
        Command(['xacro ', LaunchConfiguration('model')]),
        value_type=str,
    )

    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'robot_description': robot_description,
        }],
    )

    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('ros_gz_sim'),
                'launch',
                'gz_sim.launch.py',
            ])
        ),
        launch_arguments={
            'gz_args': ['-r ', LaunchConfiguration('world')],
        }.items(),
    )

    spawn_robot_node = Node(
        package='ros_gz_sim',
        executable='create',
        output='screen',
        parameters=[{
            'topic': 'robot_description',
            'name': 'fishbot',
            'x': 0.0,
            'y': 0.0,
            'z': LaunchConfiguration('spawn_z'),
        }],
    )

    bridge_node = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        output='screen',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            '/scan_raw@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/imu_raw@sensor_msgs/msg/Imu[gz.msgs.IMU',
            '/depth_camera@sensor_msgs/msg/Image[gz.msgs.Image',
            '/depth_camera/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked',
        ],
        remappings=[
            ('/imu_raw', '/imu'),
            ('/depth_camera', '/camera/depth/image_raw'),
            ('/depth_camera/points', '/camera/depth/points'),
        ],
        parameters=[{
            'qos_overrides./tf_static.publisher.durability': 'transient_local',
        }],
    )

    joint_state_broadcaster_spawner = Node(
        package='controller_manager',
        executable='spawner',
        output='screen',
        arguments=[
            'joint_state_broadcaster',
            '--controller-manager',
            '/controller_manager',
            '--controller-manager-timeout',
            '30',
        ],
    )

    diff_drive_controller_spawner = Node(
        package='controller_manager',
        executable='spawner',
        output='screen',
        arguments=[
            'diff_drive_controller',
            '--controller-manager',
            '/controller_manager',
            '--controller-manager-timeout',
            '30',
        ],
    )

    normalize_scan_node = Node(
        package='fishbot_description',
        executable='normalize_scan.py',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'input_topic': '/scan_raw',
            'output_topic': '/scan',
            'frame_id': 'laser_link',
        }],
    )

    normalize_odom_node = Node(
        package='fishbot_description',
        executable='normalize_odom.py',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'input_topic': '/diff_drive_controller/odom',
            'output_topic': '/odom',
            'odom_frame': 'odom',
            'base_frame': 'base_footprint',
        }],
    )

    cmd_vel_to_stamped_node = Node(
        package='fishbot_description',
        executable='cmd_vel_to_stamped.py',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'input_topic': '/cmd_vel',
            'output_topic': '/diff_drive_controller/cmd_vel',
            'frame_id': 'base_footprint',
        }],
    )

    return LaunchDescription([
        SetEnvironmentVariable('FASTDDS_BUILTIN_TRANSPORTS', 'UDPv4'),
        SetEnvironmentVariable('LIBGL_ALWAYS_SOFTWARE', '1'),
        model_arg,
        world_arg,
        spawn_z_arg,
        robot_state_publisher_node,
        gazebo_launch,
        bridge_node,
        TimerAction(
            period=3.0,
            actions=[spawn_robot_node],
        ),
        TimerAction(
            period=5.0,
            actions=[
                joint_state_broadcaster_spawner,
                diff_drive_controller_spawner,
            ],
        ),
        TimerAction(
            period=6.0,
            actions=[
                normalize_scan_node,
                normalize_odom_node,
                cmd_vel_to_stamped_node,
            ],
        ),
    ])
