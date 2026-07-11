#!/usr/bin/env python3

import math

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult


def make_goal_pose(navigator):
    navigator.declare_parameter('frame_id', 'map')
    navigator.declare_parameter('x', 1.0)
    navigator.declare_parameter('y', 0.0)
    navigator.declare_parameter('yaw', 0.0)

    frame_id = navigator.get_parameter('frame_id').get_parameter_value().string_value
    x = navigator.get_parameter('x').get_parameter_value().double_value
    y = navigator.get_parameter('y').get_parameter_value().double_value
    yaw = navigator.get_parameter('yaw').get_parameter_value().double_value

    goal_pose = PoseStamped()
    goal_pose.header.frame_id = frame_id
    goal_pose.header.stamp = navigator.get_clock().now().to_msg()
    goal_pose.pose.position.x = x
    goal_pose.pose.position.y = y
    goal_pose.pose.orientation.z = math.sin(yaw / 2.0)
    goal_pose.pose.orientation.w = math.cos(yaw / 2.0)

    return goal_pose, x, y, yaw, frame_id


def main():
    rclpy.init()
    navigator = BasicNavigator(node_name='nav_to_pose')

    try:
        goal_pose, x, y, yaw, frame_id = make_goal_pose(navigator)

        navigator.get_logger().info('Waiting for Nav2 to become active...')
        navigator.waitUntilNav2Active()

        navigator.get_logger().info(
            f'Navigating to pose: x={x:.3f}, y={y:.3f}, '
            f'yaw={yaw:.3f}, frame_id={frame_id}')
        navigator.goToPose(goal_pose)

        while not navigator.isTaskComplete():
            feedback = navigator.getFeedback()
            if feedback:
                navigator.get_logger().info(
                    f'Distance remaining: {feedback.distance_remaining:.3f} m')

        result = navigator.getResult()
        if result == TaskResult.SUCCEEDED:
            navigator.get_logger().info('Navigation succeeded')
        elif result == TaskResult.CANCELED:
            navigator.get_logger().warn('Navigation was canceled')
        elif result == TaskResult.FAILED:
            navigator.get_logger().error('Navigation failed')
        else:
            navigator.get_logger().warn(f'Navigation returned result: {result}')
    finally:
        navigator.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
