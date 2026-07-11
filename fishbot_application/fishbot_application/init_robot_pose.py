#!/usr/bin/env python3

import math

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator


def make_initial_pose(navigator):
    navigator.declare_parameter('frame_id', 'map')
    navigator.declare_parameter('x', 0.0)
    navigator.declare_parameter('y', 0.0)
    navigator.declare_parameter('yaw', 0.0)

    frame_id = navigator.get_parameter('frame_id').get_parameter_value().string_value
    x = navigator.get_parameter('x').get_parameter_value().double_value
    y = navigator.get_parameter('y').get_parameter_value().double_value
    yaw = navigator.get_parameter('yaw').get_parameter_value().double_value

    initial_pose = PoseStamped()
    initial_pose.header.stamp = navigator.get_clock().now().to_msg()
    initial_pose.header.frame_id = frame_id
    initial_pose.pose.position.x = x
    initial_pose.pose.position.y = y
    initial_pose.pose.orientation.z = math.sin(yaw / 2.0)
    initial_pose.pose.orientation.w = math.cos(yaw / 2.0)

    return initial_pose, x, y, yaw, frame_id


def main():
    rclpy.init()
    navigator = BasicNavigator(node_name='init_robot_pose')
    try:
        initial_pose, x, y, yaw, frame_id = make_initial_pose(navigator)
        navigator.setInitialPose(initial_pose)
        navigator.get_logger().info(
            f'Set initial pose: x={x:.3f}, y={y:.3f}, '
            f'yaw={yaw:.3f}, frame_id={frame_id}')
        navigator.waitUntilNav2Active()
        rclpy.spin(navigator)
    finally:
        navigator.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
