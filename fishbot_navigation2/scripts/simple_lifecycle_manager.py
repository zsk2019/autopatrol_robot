#!/usr/bin/env python3

import sys
import time

import rclpy
from lifecycle_msgs.msg import Transition
from lifecycle_msgs.srv import ChangeState, GetState
from rclpy.node import Node


class SimpleLifecycleManager(Node):
    def __init__(self, managed_nodes):
        super().__init__('simple_lifecycle_manager')
        self.managed_nodes = managed_nodes

    def get_state(self, node_name):
        client = self.create_client(GetState, f'/{node_name}/get_state')
        if not client.wait_for_service(timeout_sec=30.0):
            self.get_logger().error(f'{node_name}: get_state service is not available')
            return None

        future = client.call_async(GetState.Request())
        rclpy.spin_until_future_complete(self, future, timeout_sec=10.0)
        if future.result() is None:
            self.get_logger().error(f'{node_name}: failed to get lifecycle state')
            return None

        return future.result().current_state

    def change_state(self, node_name, transition_id, transition_label):
        client = self.create_client(ChangeState, f'/{node_name}/change_state')
        if not client.wait_for_service(timeout_sec=30.0):
            self.get_logger().error(f'{node_name}: change_state service is not available')
            return False

        request = ChangeState.Request()
        request.transition.id = transition_id
        future = client.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=30.0)

        result = future.result()
        if result is None or not result.success:
            self.get_logger().error(f'{node_name}: failed to {transition_label}')
            return False

        self.get_logger().info(f'{node_name}: {transition_label} ok')
        return True

    def bringup_node(self, node_name):
        state = self.get_state(node_name)
        if state is None:
            return False

        self.get_logger().info(f'{node_name}: current state is {state.label}')
        if state.label == 'active':
            return True

        if state.label == 'unconfigured':
            if not self.change_state(
                node_name,
                Transition.TRANSITION_CONFIGURE,
                'configure',
            ):
                return False
            state = self.get_state(node_name)
            if state is None:
                return False

        if state.label == 'inactive':
            return self.change_state(
                node_name,
                Transition.TRANSITION_ACTIVATE,
                'activate',
            )

        self.get_logger().error(f'{node_name}: unexpected lifecycle state {state.label}')
        return False

    def bringup(self):
        time.sleep(2.0)
        failed_nodes = []
        for node_name in self.managed_nodes:
            if not self.bringup_node(node_name):
                failed_nodes.append(node_name)

        if failed_nodes:
            self.get_logger().error('Failed to activate: ' + ', '.join(failed_nodes))
            return 1

        self.get_logger().info('All Nav2 lifecycle nodes are active')
        return 0


def main():
    rclpy.init()
    managed_nodes = sys.argv[1:]
    if not managed_nodes:
        managed_nodes = [
            'map_server',
            'amcl',
            'controller_server',
            'smoother_server',
            'planner_server',
            'behavior_server',
            'bt_navigator',
            'waypoint_follower',
            'velocity_smoother',
            'collision_monitor',
        ]

    node = SimpleLifecycleManager(managed_nodes)
    try:
        while rclpy.ok():
            exit_code = node.bringup()
            if exit_code == 0:
                rclpy.spin(node)
                break
            node.get_logger().warn('Retrying Nav2 lifecycle bringup in 5 seconds')
            time.sleep(5.0)
    finally:
        node.destroy_node()
        rclpy.shutdown()

    sys.exit(exit_code)


if __name__ == '__main__':
    main()
