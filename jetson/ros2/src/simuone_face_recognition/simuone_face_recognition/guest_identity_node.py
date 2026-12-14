import cv2
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from insightface.app import FaceAnalysis


class GuestIdentityNode(Node):
    def __init__(self):
        super().__init__('simuone_guest_identity')

        self.publisher = self.create_publisher(
            String,
            '/simuone/guest_identity',
            10
        )

        self.app = FaceAnalysis(name='buffalo_l')
        self.app.prepare(ctx_id=-1, det_size=(640, 640))

        self.cap = cv2.VideoCapture(0)

        self.timer = self.create_timer(2.0, self.identify_guest)

        self.get_logger().info('Simu-One Guest Identity Node Started')

    def identify_guest(self):
        msg = String()

        if not self.cap.isOpened():
            msg.data = 'Camera Offline'
            self.publisher.publish(msg)
            self.get_logger().info(msg.data)
            return

        ret, frame = self.cap.read()

        if not ret:
            msg.data = 'Camera Read Failed'
            self.publisher.publish(msg)
            self.get_logger().info(msg.data)
            return

        faces = self.app.get(frame)

        if len(faces) == 0:
            msg.data = 'No Guest'
        else:
            msg.data = f'Unknown Guest | Face Count: {len(faces)}'

        self.publisher.publish(msg)
        self.get_logger().info(msg.data)

    def destroy_node(self):
        if self.cap.isOpened():
            self.cap.release()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = GuestIdentityNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
