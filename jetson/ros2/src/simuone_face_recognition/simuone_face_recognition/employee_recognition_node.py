import cv2
import json
import sqlite3
import numpy as np
import rclpy

from rclpy.node import Node
from std_msgs.msg import String
from insightface.app import FaceAnalysis
from simuone_face_recognition.camera_preview import CameraPreview


DB_PATH = "/home/vivek/simuone_ws/database/guests.db"

CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 15

RECOGNITION_INTERVAL = 2.0
RECOGNITION_THRESHOLD = 0.55


class EmployeeRecognitionNode(Node):

    def __init__(self):
        super().__init__("simuone_employee_recognition")

        self.publisher = self.create_publisher(
            String,
            "/simuone/guest_identity",
            10
        )

        self.get_logger().info(
            "Loading InsightFace buffalo_l model..."
        )

        self.app = FaceAnalysis(name="buffalo_l")

        self.app.prepare(
            ctx_id=-1,
            det_size=(640, 640)
        )

        self.cap = cv2.VideoCapture(
            CAMERA_INDEX,
            cv2.CAP_V4L2
        )

        self.cap.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            CAMERA_WIDTH
        )

        self.cap.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            CAMERA_HEIGHT
        )

        self.cap.set(
            cv2.CAP_PROP_FPS,
            CAMERA_FPS
        )

        self.cap.set(
            cv2.CAP_PROP_BUFFERSIZE,
            1
        )

        if not self.cap.isOpened():
            self.get_logger().error(
                f"Could not open camera index {CAMERA_INDEX}"
            )
        else:
            self.get_logger().info(
                f"Camera {CAMERA_INDEX} opened successfully"
            )

        self.database = self.load_database()

        try:
            self.preview = CameraPreview()
        except OSError as error:
            self.preview = None
            self.get_logger().warning(f'Preview unavailable: {error}')

        self.timer = self.create_timer(
            RECOGNITION_INTERVAL,
            self.recognize_face
        )

        self.get_logger().info(
            "Employee Recognition Node Started"
        )

    def load_database(self):
        database = []

        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()

            cursor.execute(
                "SELECT name, face_embedding FROM guests"
            )

            rows = cursor.fetchall()
            conn.close()

        except sqlite3.Error as error:
            self.get_logger().error(
                f"Database error: {error}"
            )
            return database

        for name, embedding_text in rows:
            try:
                embedding = np.array(
                    json.loads(embedding_text),
                    dtype=np.float32
                )

                if embedding.size != 512:
                    self.get_logger().warning(
                        f"Skipping {name}: "
                        f"invalid embedding size {embedding.size}"
                    )
                    continue

                if not np.all(np.isfinite(embedding)):
                    self.get_logger().warning(
                        f"Skipping {name}: "
                        "embedding contains invalid values"
                    )
                    continue

                database.append(
                    (name, embedding)
                )

            except (
                json.JSONDecodeError,
                TypeError,
                ValueError
            ) as error:
                self.get_logger().warning(
                    f"Skipping {name}: "
                    f"invalid embedding: {error}"
                )

        self.get_logger().info(
            f"Loaded {len(database)} employees"
        )

        return database

    @staticmethod
    def cosine_similarity(a, b):
        a = np.asarray(a, dtype=np.float32)
        b = np.asarray(b, dtype=np.float32)

        a_norm = np.linalg.norm(a)
        b_norm = np.linalg.norm(b)

        if a_norm == 0.0 or b_norm == 0.0:
            return -1.0

        return float(
            np.dot(a, b) /
            (a_norm * b_norm)
        )

    @staticmethod
    def face_area(face):
        x1, y1, x2, y2 = face.bbox

        width = max(0.0, float(x2 - x1))
        height = max(0.0, float(y2 - y1))

        return width * height

    def publish_identity(self, identity):
        msg = String()
        msg.data = identity

        self.publisher.publish(msg)

    def recognize_face(self):
        if not self.cap.isOpened():
            self.publish_identity(
                "Camera Offline"
            )

            self.get_logger().error(
                "Camera is not open"
            )
            return

        # Clear old buffered frames.
        self.cap.grab()
        self.cap.grab()

        ret, frame = self.cap.read()

        if not ret or frame is None:
            self.publish_identity(
                "Camera Read Failed"
            )

            self.get_logger().error(
                "Failed to read camera frame"
            )
            return

        if self.preview is not None:
            self.preview.update(frame)

        try:
            faces = self.app.get(frame)

        except Exception as error:
            self.publish_identity(
                "Recognition Error"
            )

            self.get_logger().error(
                f"InsightFace error: {error}"
            )
            return

        if len(faces) == 0:
            self.publish_identity(
                "No Face"
            )

            self.get_logger().info(
                "No Face"
            )
            return

        if len(self.database) == 0:
            self.publish_identity(
                "Database Empty"
            )

            self.get_logger().error(
                "No employee embeddings loaded"
            )
            return

        # Keep only faces inside the central detection zone.
        frame_height, frame_width = frame.shape[:2]

        zone_left = int(frame_width * 0.05)
        zone_right = int(frame_width * 0.95)

        faces_in_zone = []

        for face in faces:
            face_x1 = int(face.bbox[0])
            face_x2 = int(face.bbox[2])
            face_center_x = (face_x1 + face_x2) // 2

            if zone_left <= face_center_x <= zone_right:
                faces_in_zone.append(face)

        if len(faces_in_zone) == 0:
            self.publish_identity("No Face")

            self.get_logger().info(
                "Faces detected, but none inside detection zone | "
                f"zone={zone_left}-{zone_right}"
            )
            return

        # Select the largest face inside the detection zone.
        selected_face = max(
            faces_in_zone,
            key=self.face_area
        )

        bbox = selected_face.bbox.astype(
            int
        ).tolist()

        x1, y1, x2, y2 = bbox

        face_width = x2 - x1
        face_height = y2 - y1

        MIN_FACE_WIDTH = 100
        MIN_FACE_HEIGHT = 100

        if (
            face_width < MIN_FACE_WIDTH
            or face_height < MIN_FACE_HEIGHT
        ):
            self.publish_identity("No Face")

            self.get_logger().info(
                f"Face too small: "
                f"{face_width}x{face_height}"
            )
            return

        current_embedding = np.asarray(
            selected_face.embedding,
            dtype=np.float32
        )

        if current_embedding.size != 512:
            self.publish_identity(
                "Recognition Error"
            )

            self.get_logger().error(
                "Live face embedding has invalid size: "
                f"{current_embedding.size}"
            )
            return

        self.get_logger().info(
            f"Detected faces: {len(faces)} | "
            f"Selected bbox: {bbox} | "
            f"Embedding norm: "
            f"{np.linalg.norm(current_embedding):.3f}"
        )

        scores = []

        for name, db_embedding in self.database:
            score = self.cosine_similarity(
                current_embedding,
                db_embedding
            )

            scores.append(
                (score, name)
            )

        scores.sort(
            key=lambda item: item[0],
            reverse=True
        )

        best_score, best_name = scores[0]

        top_matches = scores[:5]

        top_matches_text = ", ".join(
            f"{name}={score:.3f}"
            for score, name in top_matches
        )

        self.get_logger().info(
            f"Top matches: {top_matches_text}"
        )

        if best_score >= RECOGNITION_THRESHOLD:
            identity = (
                f"Welcome {best_name}"
            )
        else:
            identity = "Unknown Guest"

        self.publish_identity(identity)

        self.get_logger().info(
            f"{identity} | "
            f"Best match={best_name} | "
            f"Score={best_score:.3f} | "
            f"Threshold={RECOGNITION_THRESHOLD:.3f}"
        )

    def destroy_node(self):
        if self.preview is not None:
            self.preview.close()

        if (
            hasattr(self, "cap") and
            self.cap is not None and
            self.cap.isOpened()
        ):
            self.cap.release()

        self.get_logger().info(
            "Camera released"
        )

        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)

    node = EmployeeRecognitionNode()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        node.get_logger().info(
            "Employee Recognition Node stopped"
        )

    finally:
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
