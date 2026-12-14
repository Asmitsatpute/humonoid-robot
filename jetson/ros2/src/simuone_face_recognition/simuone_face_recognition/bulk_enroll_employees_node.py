import os
import json
import sqlite3

import cv2
import numpy as np
import rclpy

from rclpy.node import Node
from insightface.app import FaceAnalysis


DB_PATH = "/home/vivek/simuone_ws/database/guests.db"
PHOTO_DIR = "/home/vivek/simuone_ws/employee_photos"


def normalize_embedding(embedding):
    embedding = np.asarray(embedding, dtype=np.float32)

    norm = np.linalg.norm(embedding)

    if norm <= 0.0:
        raise ValueError("Embedding norm is zero")

    return embedding / norm


def face_area(face):
    x1, y1, x2, y2 = face.bbox

    width = max(0.0, float(x2 - x1))
    height = max(0.0, float(y2 - y1))

    return width * height


def create_variations(image):
    variations = [
        ("original", image),
        (
            "bright",
            cv2.convertScaleAbs(
                image,
                alpha=1.05,
                beta=18
            )
        ),
        (
            "dark",
            cv2.convertScaleAbs(
                image,
                alpha=0.92,
                beta=-10
            )
        ),
        (
            "contrast",
            cv2.convertScaleAbs(
                image,
                alpha=1.15,
                beta=0
            )
        ),
        (
            "flip",
            cv2.flip(image, 1)
        )
    ]

    return variations


class BulkEnrollEmployeesNode(Node):

    def __init__(self):
        super().__init__(
            "simuone_bulk_enroll_employees"
        )

        self.get_logger().info(
            "Loading InsightFace buffalo_l model..."
        )

        self.app = FaceAnalysis(
            name="buffalo_l"
        )

        self.app.prepare(
            ctx_id=-1,
            det_size=(640, 640)
        )

        self.bulk_enroll()

    def bulk_enroll(self):
        connection = sqlite3.connect(DB_PATH)
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS guests (
                name TEXT NOT NULL,
                face_embedding TEXT NOT NULL
            )
        """)

        # Remove all previous employee embeddings.
        cursor.execute("DELETE FROM guests")
        connection.commit()

        supported_extensions = (
            ".jpg",
            ".jpeg",
            ".png"
        )

        files = sorted(
            file_name
            for file_name in os.listdir(PHOTO_DIR)
            if file_name.lower().endswith(
                supported_extensions
            )
        )

        employees_enrolled = 0
        total_embeddings = 0
        failed_employees = []

        for file_name in files:
            image_path = os.path.join(
                PHOTO_DIR,
                file_name
            )

            employee_name = os.path.splitext(
                file_name
            )[0]

            employee_name = employee_name.replace(
                "_",
                " "
            ).strip()

            image = cv2.imread(image_path)

            if image is None:
                self.get_logger().error(
                    f"Could not read: {file_name}"
                )

                failed_employees.append(
                    employee_name
                )
                continue

            employee_embeddings = []

            for variation_name, variation in create_variations(image):
                try:
                    faces = self.app.get(variation)

                except Exception as error:
                    self.get_logger().warning(
                        f"{employee_name} "
                        f"{variation_name}: {error}"
                    )
                    continue

                if len(faces) == 0:
                    self.get_logger().warning(
                        f"No face detected for "
                        f"{employee_name} "
                        f"in {variation_name}"
                    )
                    continue

                # Never use faces[0]. Select the largest face.
                selected_face = max(
                    faces,
                    key=face_area
                )

                try:
                    embedding = normalize_embedding(
                        selected_face.embedding
                    )

                except ValueError as error:
                    self.get_logger().warning(
                        f"{employee_name}: {error}"
                    )
                    continue

                employee_embeddings.append(
                    embedding
                )

            if not employee_embeddings:
                self.get_logger().error(
                    f"Enrollment failed: {employee_name}"
                )

                failed_employees.append(
                    employee_name
                )
                continue

            # Save each valid variation separately.
            # Recognition will select the best matching one.
            for embedding in employee_embeddings:
                cursor.execute(
                    """
                    INSERT INTO guests (
                        name,
                        face_embedding
                    )
                    VALUES (?, ?)
                    """,
                    (
                        employee_name,
                        json.dumps(
                            embedding.tolist()
                        )
                    )
                )

                total_embeddings += 1

            employees_enrolled += 1

            self.get_logger().info(
                f"Enrolled {employee_name}: "
                f"{len(employee_embeddings)} embeddings"
            )

        connection.commit()
        connection.close()

        self.get_logger().info(
            "Bulk enrollment complete | "
            f"Employees={employees_enrolled} | "
            f"Embeddings={total_embeddings} | "
            f"Failed={len(failed_employees)}"
        )

        if failed_employees:
            self.get_logger().warning(
                "Failed employees: "
                + ", ".join(failed_employees)
            )


def main(args=None):
    rclpy.init(args=args)

    node = BulkEnrollEmployeesNode()

    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
