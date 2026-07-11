#!/usr/bin/env python3

import math

import rclpy
from rclpy.duration import Duration
from rclpy.node import Node
from tf2_ros import Buffer, TransformException, TransformListener


class GetRobotPoseNode(Node):
    def __init__(self):
        super().__init__('get_robot_pose')
        self.declare_parameter('map_frame', 'map')
        self.declare_parameter('robot_frame', 'base_footprint')
        self.declare_parameter('timer_period', 1.0)

        self.map_frame = self.get_parameter(
            'map_frame').get_parameter_value().string_value
        self.robot_frame = self.get_parameter(
            'robot_frame').get_parameter_value().string_value
        timer_period = self.get_parameter(
            'timer_period').get_parameter_value().double_value

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.timer = self.create_timer(timer_period, self.get_robot_pose)

    def get_robot_pose(self):
        try:
            transform = self.tf_buffer.lookup_transform(
                self.map_frame,
                self.robot_frame,
                rclpy.time.Time(),
                timeout=Duration(seconds=1.0))
        except TransformException as ex:
            self.get_logger().warn(
                f'Could not get transform {self.map_frame} -> '
                f'{self.robot_frame}: {ex}')
            return

        translation = transform.transform.translation
        rotation = transform.transform.rotation
        yaw = self.quaternion_to_yaw(
            rotation.x, rotation.y, rotation.z, rotation.w)

        self.get_logger().info(
            f'Robot pose in {self.map_frame}: '
            f'x={translation.x:.3f}, y={translation.y:.3f}, '
            f'yaw={yaw:.3f}')

    @staticmethod
    def quaternion_to_yaw(x, y, z, w):
        siny_cosp = 2.0 * (w * z + x * y)
        cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
        return math.atan2(siny_cosp, cosy_cosp)


def main():
    rclpy.init()
    node = GetRobotPoseNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
