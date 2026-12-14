import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class PersonDetectorNode(Node):
    def __init__(self):
        super().__init__('simuone_person_detector')

        self.publisher = self.create_publisher(
            String,
            '/simuone/person_detected',
            10
        )

        self.timer = self.create_timer(2.0, self.publish_detection)
        self.counter = 0

        self.get_logger().info('Simu-One Person Detector Node Started')

    def publish_detection(self):
        self.counter += 1

        msg = String()

        if self.counter % 2 == 0:
            msg.data = 'Person Detected'
        else:
            msg.data = 'No Person'

        self.publisher.publish(msg)
        self.get_logger().info(msg.data)


def main(args=None):
    rclpy.init(args=args)
    node = PersonDetectorNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
