import cv2
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class PerceptionNode(Node):
    def __init__(self):
        super().__init__('simuone_perception')

        self.publisher = self.create_publisher(
            String,
            '/simuone/camera_status',
            10
        )

        self.cap = cv2.VideoCapture(0)

        self.timer = self.create_timer(
            2.0,
            self.camera_check
        )

        self.get_logger().info(
            'Simu-One Perception Node Started'
        )

    def camera_check(self):

        msg = String()

        if not self.cap.isOpened():
            msg.data = 'Camera Offline'

        else:
            ret, frame = self.cap.read()

            if ret:
                h, w, _ = frame.shape
                msg.data = f'Camera Active | {w}x{h}'
            else:
                msg.data = 'Camera Read Failed'

        self.publisher.publish(msg)

        self.get_logger().info(msg.data)


def main(args=None):
    rclpy.init(args=args)

    node = PerceptionNode()

    rclpy.spin(node)

    node.cap.release()

    node.destroy_node()

    rclpy.shutdown()


if __name__ == '__main__':
    main()
