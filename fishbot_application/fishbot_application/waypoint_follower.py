#!/usr/bin/env python3

import math

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult


def make_pose(navigator, frame_id, x, y, yaw):
    pose = PoseStamped()
    pose.header.frame_id = frame_id
    pose.header.stamp = navigator.get_clock().now().to_msg()
    pose.pose.position.x = x
    pose.pose.position.y = y
    pose.pose.orientation.z = math.sin(yaw / 2.0)
    pose.pose.orientation.w = math.cos(yaw / 2.0)
    return pose


def parse_waypoint(text):
    values = [value.strip() for value in text.split(',')]
    if len(values) != 3:
        raise ValueError(f'Waypoint "{text}" must use format x,y,yaw')

    return float(values[0]), float(values[1]), float(values[2])


def make_waypoints(navigator):
    navigator.declare_parameter('frame_id', 'map')
    navigator.declare_parameter('waypoints', ['1.0,0.0,0.0', '1.0,1.0,1.57'])

    frame_id = navigator.get_parameter('frame_id').get_parameter_value().string_value
    waypoint_texts = navigator.get_parameter(
        'waypoints').get_parameter_value().string_array_value

    waypoints = []
    for waypoint_text in waypoint_texts:
        x, y, yaw = parse_waypoint(waypoint_text)
        waypoints.append(make_pose(navigator, frame_id, x, y, yaw))

    return waypoints, waypoint_texts, frame_id


def main():
    rclpy.init()
    navigator = BasicNavigator(node_name='waypoint_follower')

    try:
        waypoints, waypoint_texts, frame_id = make_waypoints(navigator)
        if not waypoints:
            navigator.get_logger().error('No waypoints provided')
            return

        navigator.get_logger().info('Waiting for Nav2 to become active...')
        navigator.waitUntilNav2Active()

        navigator.get_logger().info(
            f'Following {len(waypoints)} waypoints in {frame_id}: '
            f'{list(waypoint_texts)}')
        navigator.followWaypoints(waypoints)

        while not navigator.isTaskComplete():
            feedback = navigator.getFeedback()
            if feedback:
                navigator.get_logger().info(
                    f'Current waypoint: {feedback.current_waypoint + 1}/'
                    f'{len(waypoints)}')

        result = navigator.getResult()
        if result == TaskResult.SUCCEEDED:
            navigator.get_logger().info('Waypoint navigation succeeded')
        elif result == TaskResult.CANCELED:
            navigator.get_logger().warn('Waypoint navigation was canceled')
        elif result == TaskResult.FAILED:
            navigator.get_logger().error('Waypoint navigation failed')
        else:
            navigator.get_logger().warn(f'Waypoint navigation result: {result}')
    except ValueError as ex:
        navigator.get_logger().error(str(ex))
    finally:
        navigator.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
