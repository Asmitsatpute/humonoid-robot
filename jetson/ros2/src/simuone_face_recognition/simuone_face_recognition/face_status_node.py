import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class FaceStatusNode(Node):
    def __init__(self):
        super().__init__('simuone_face_status')

        self.publisher = self.create_publisher(
            String,
            '/simuone/face_status',
            10
        )

        self.timer = self.create_timer(2.0, self.publish_status)
        self.get_logger().info('Simu-One Face Recognition Node Started')

    def publish_status(self):
        msg = String()
        msg.data = 'Face Recognition System Ready'
        self.publisher.publish(msg)
        self.get_logger().info(msg.data)


def main(args=None):
    rclpy.init(args=args)
    node = FaceStatusNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

