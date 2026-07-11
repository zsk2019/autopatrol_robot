#!/usr/bin/env python3

import rclpy
from autopatrol_interfaces.srv import SpeachText
from espeakng import ESpeakNG
from rclpy.node import Node


class Speaker(Node):
    def __init__(self):
        super().__init__('speaker')

        self.declare_parameter('voice', 'cmn-latn-pinyin')
        self.declare_parameter('speed', 130)
        self.declare_parameter('pitch', 45)

        self.speaker = ESpeakNG()
        self.speaker.voice = self.get_parameter(
            'voice').get_parameter_value().string_value
        self.speaker.speed = self.get_parameter(
            'speed').get_parameter_value().integer_value
        self.speaker.pitch = self.get_parameter(
            'pitch').get_parameter_value().integer_value

        self.service = self.create_service(
            SpeachText, 'speaker', self.speak_text_callback)
        self.get_logger().info('Speaker service is ready')

    def speak_text_callback(self, request, response):
        text = request.text.strip()
        if not text:
            self.get_logger().warning('Received empty speech text')
            response.result = False
            return response

        try:
            self.speaker.say(text)
            self.get_logger().info(f'Speaking: {text}')
            response.result = True
        except Exception as error:
            self.get_logger().error(f'Failed to speak: {error}')
            response.result = False

        return response


def main(args=None):
    rclpy.init(args=args)
    node = Speaker()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
