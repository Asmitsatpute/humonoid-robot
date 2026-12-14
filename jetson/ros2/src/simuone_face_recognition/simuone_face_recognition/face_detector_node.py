import cv2
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class FaceDetectorNode(Node):
    def __init__(self):
        super().__init__('simuone_face_detector')

        self.publisher = self.create_publisher(
            String,
            '/simuone/face_detected',
            10
        )

        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )

        self.cap = cv2.VideoCapture(0)

        self.timer = self.create_timer(1.0, self.detect_face)

        self.get_logger().info('Simu-One Face Detector Node Started')

    def detect_face(self):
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

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(60, 60)
        )

        if len(faces) > 0:
            msg.data = f'Face Detected | count: {len(faces)}'
        else:
            msg.data = 'No Face'

        self.publisher.publish(msg)
        self.get_logger().info(msg.data)

    def destroy_node(self):
        if self.cap.isOpened():
            self.cap.release()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = FaceDetectorNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
