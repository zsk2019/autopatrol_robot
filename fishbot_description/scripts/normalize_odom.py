#!/usr/bin/env python3

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node


class NormalizeOdomNode(Node):
    def __init__(self):
        super().__init__('normalize_odom')
        self.declare_parameter('input_topic', '/odom_raw')
        self.declare_parameter('output_topic', '/odom')
        self.declare_parameter('odom_frame', 'odom')
        self.declare_parameter('base_frame', 'base_footprint')

        input_topic = self.get_parameter('input_topic').get_parameter_value().string_value
        output_topic = self.get_parameter('output_topic').get_parameter_value().string_value
        self.odom_frame = self.get_parameter('odom_frame').get_parameter_value().string_value
        self.base_frame = self.get_parameter('base_frame').get_parameter_value().string_value

        self.publisher = self.create_publisher(Odometry, output_topic, 10)
        self.create_subscription(Odometry, input_topic, self.odom_callback, 10)

    def odom_callback(self, msg: Odometry):
        normalized_msg = Odometry()
        normalized_msg.header = msg.header
        normalized_msg.header.frame_id = self.odom_frame
        normalized_msg.child_frame_id = self.base_frame
        normalized_msg.pose = msg.pose
        normalized_msg.twist = msg.twist
        self.publisher.publish(normalized_msg)


def main():
    rclpy.init()
    node = NormalizeOdomNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
