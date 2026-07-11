#!/usr/bin/env python3

import math
from pathlib import Path
import time

from autopatrol_interfaces.srv import SpeachText
from cv_bridge import CvBridge
import cv2
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
import rclpy
from rclpy.duration import Duration
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from tf2_ros import Buffer, TransformException, TransformListener


class PatrolNode(BasicNavigator):
    def __init__(self):
        super().__init__(node_name='patrol_node')
        self.declare_parameter('frame_id', 'map')
        self.declare_parameter('robot_frame', 'base_footprint')
        self.declare_parameter('initial_point', '0.0,0.0,0.0')
        self.declare_parameter('image_topic', '/camera/depth/image_raw')
        self.declare_parameter('image_save_dir', '~/autopatrol_images')
        self.declare_parameter(
            'target_points',
            ['1.0,0.0,0.0', '1.0,1.0,1.57', '0.0,1.0,3.14'])

        self.frame_id = self.get_parameter(
            'frame_id').get_parameter_value().string_value
        self.robot_frame = self.get_parameter(
            'robot_frame').get_parameter_value().string_value
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.speaker_client = self.create_client(SpeachText, 'speaker')

        self.image_bridge = CvBridge()
        self.latest_image_message = None
        save_dir = self.get_parameter(
            'image_save_dir').get_parameter_value().string_value
        self.image_save_dir = Path(save_dir).expanduser()
        self.image_save_dir.mkdir(parents=True, exist_ok=True)
        image_topic = self.get_parameter(
            'image_topic').get_parameter_value().string_value
        self.image_subscription = self.create_subscription(
            Image,
            image_topic,
            self.image_callback,
            qos_profile_sensor_data,
        )
        self.get_logger().info(
            f'Camera images will be saved to {self.image_save_dir}')

    def image_callback(self, message):
        self.latest_image_message = message

    def save_camera_image(self, target_index):
        image_message = self.latest_image_message
        if image_message is None:
            self.get_logger().warning(
                'No camera image received; image was not saved')
            return False

        try:
            image = self.image_bridge.imgmsg_to_cv2(
                image_message, desired_encoding='bgr8')
        except Exception as error:
            self.get_logger().error(f'Failed to convert camera image: {error}')
            return False

        timestamp = time.strftime('%Y%m%d_%H%M%S')
        nanoseconds = time.time_ns() % 1_000_000_000
        filename = (
            f'target_{target_index}_{timestamp}_{nanoseconds:09d}.jpg')
        image_path = self.image_save_dir / filename
        if not cv2.imwrite(str(image_path), image):
            self.get_logger().error(f'Failed to save image: {image_path}')
            return False

        self.get_logger().info(f'Saved camera image: {image_path}')
        return True

    def speach_text(self, text):
        if not self.speaker_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().warning(
                'Speaker service is unavailable, skipping speech')
            return False

        request = SpeachText.Request()
        request.text = text
        future = self.speaker_client.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=5.0)

        if not future.done():
            self.get_logger().warning('Speaker service response timed out')
            return False

        try:
            response = future.result()
        except Exception as error:
            self.get_logger().error(
                f'Speaker service call failed: {error}')
            return False

        if response is None or not response.result:
            self.get_logger().warning('Speaker failed to play text')
            return False
        return True

    def get_pose_by_xyyaw(self, x, y, yaw):
        pose = PoseStamped()
        pose.header.frame_id = self.frame_id
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.pose.position.x = x
        pose.pose.position.y = y
        pose.pose.orientation.z = math.sin(yaw / 2.0)
        pose.pose.orientation.w = math.cos(yaw / 2.0)
        return pose

    def init_robot_pose(self):
        x, y, yaw = self._parse_point(
            self.get_parameter('initial_point').get_parameter_value().string_value)
        initial_pose = self.get_pose_by_xyyaw(x, y, yaw)
        self.setInitialPose(initial_pose)
        self.get_logger().info(
            f'Set initial pose: x={x:.3f}, y={y:.3f}, yaw={yaw:.3f}')
        return initial_pose

    def get_target_points(self):
        target_point_texts = self.get_parameter(
            'target_points').get_parameter_value().string_array_value
        return [
            self.get_pose_by_xyyaw(*self._parse_point(target_point_text))
            for target_point_text in target_point_texts
        ]

    def nav_to_pos(self, target_pose, target_index):
        index_pinyin = self._number_to_pinyin(target_index)
        self.speach_text(
            'xian4 zai4 jiang1 yao4 qian2 wang3 '
            f'mu4 biao1 dian3 {index_pinyin}')
        target_pose.header.stamp = self.get_clock().now().to_msg()
        self.goToPose(target_pose)

        while not self.isTaskComplete():
            feedback = self.getFeedback()
            if feedback:
                self.get_logger().info(
                    f'Distance remaining: {feedback.distance_remaining:.3f} m')

        result = self.getResult()
        if result == TaskResult.SUCCEEDED:
            self.get_logger().info('Navigation succeeded')
            self.save_camera_image(target_index)
            self.speach_text(
                f'yi3 dao4 da2 mu4 biao1 dian3 {index_pinyin}')
            return True
        if result == TaskResult.CANCELED:
            self.get_logger().warn('Navigation was canceled')
        elif result == TaskResult.FAILED:
            self.get_logger().error('Navigation failed')
        else:
            self.get_logger().warn(f'Navigation result: {result}')
        return False

    def get_current_pose(self):
        try:
            transform = self.tf_buffer.lookup_transform(
                self.frame_id,
                self.robot_frame,
                rclpy.time.Time(),
                timeout=Duration(seconds=1.0))
        except TransformException as ex:
            self.get_logger().warn(
                f'Could not get transform {self.frame_id} -> '
                f'{self.robot_frame}: {ex}')
            return None

        translation = transform.transform.translation
        rotation = transform.transform.rotation
        yaw = self._quaternion_to_yaw(
            rotation.x, rotation.y, rotation.z, rotation.w)
        return translation.x, translation.y, yaw

    @staticmethod
    def _number_to_pinyin(number):
        number_pinyin = {
            1: 'yi1',
            2: 'er4',
            3: 'san1',
            4: 'si4',
            5: 'wu3',
            6: 'liu4',
            7: 'qi1',
            8: 'ba1',
            9: 'jiu3',
            10: 'shi2',
        }
        return number_pinyin.get(number, str(number))

    @staticmethod
    def _parse_point(text):
        values = [value.strip() for value in text.split(',')]
        if len(values) != 3:
            raise ValueError(f'Point "{text}" must use format x,y,yaw')
        return float(values[0]), float(values[1]), float(values[2])

    @staticmethod
    def _quaternion_to_yaw(x, y, z, w):
        siny_cosp = 2.0 * (w * z + x * y)
        cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
        return math.atan2(siny_cosp, cosy_cosp)


def main():
    rclpy.init()
    node = PatrolNode()
    try:
        node.init_robot_pose()
        node.waitUntilNav2Active()

        target_points = node.get_target_points()
        if not target_points:
            raise ValueError('At least one target point is required')

        patrol_round = 1
        while rclpy.ok():
            node.get_logger().info(f'Starting patrol round {patrol_round}')
            for target_index, target_pose in enumerate(
                    target_points, start=1):
                if not node.nav_to_pos(target_pose, target_index):
                    node.get_logger().warning(
                        'Navigation failed; continuing to the next target')
                    continue
                node.get_logger().info('Waiting 3 seconds at target')
                time.sleep(3.0)
            patrol_round += 1
    except ValueError as ex:
        node.get_logger().error(str(ex))
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
