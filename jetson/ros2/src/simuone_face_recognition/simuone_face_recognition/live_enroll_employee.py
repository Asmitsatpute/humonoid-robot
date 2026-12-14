#!/usr/bin/env python3

import json
import sqlite3
import sys
import time

import cv2
import numpy as np
from insightface.app import FaceAnalysis


DB_PATH = "/home/vivek/simuone_ws/database/guests.db"
CAMERA_INDEX = 0

CAPTURE_COUNT = 12
MIN_VALID_CAPTURES = 8
CAPTURE_INTERVAL_SECONDS = 0.35


def normalize_embedding(embedding):
    embedding = np.asarray(embedding, dtype=np.float32)
    norm = np.linalg.norm(embedding)

    if norm == 0:
        raise ValueError("Embedding norm is zero")

    return embedding / norm


def ensure_database():
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS guests (
            name TEXT NOT NULL,
            face_embedding TEXT NOT NULL
        )
        """
    )

    connection.commit()
    connection.close()


def main():
    if len(sys.argv) < 2:
        print('Usage:')
        print('python3 live_enroll_employee.py "Employee Name"')
        sys.exit(1)

    employee_name = " ".join(sys.argv[1:]).strip()

    if not employee_name:
        print("Employee name cannot be empty.")
        sys.exit(1)

    ensure_database()

    print("Loading InsightFace buffalo_l model...")

    app = FaceAnalysis(
        name="buffalo_l",
        providers=["CPUExecutionProvider"],
    )

    app.prepare(
        ctx_id=-1,
        det_size=(640, 640),
    )

    camera = cv2.VideoCapture(
        CAMERA_INDEX,
        cv2.CAP_V4L2,
    )

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not camera.isOpened():
        print(f"Could not open camera index {CAMERA_INDEX}")
        sys.exit(1)

    print()
    print(f"Enrolling: {employee_name}")
    print("Look directly at the robot camera.")
    print("Keep only one face visible.")
    print("Slowly turn slightly left and right.")
    print()
    print("Starting in 3 seconds...")

    time.sleep(3)

    embeddings = []
    attempts = 0
    maximum_attempts = 60

    try:
        while (
            len(embeddings) < CAPTURE_COUNT
            and attempts < maximum_attempts
        ):
            attempts += 1

            success, frame = camera.read()

            if not success or frame is None:
                print("Camera frame failed.")
                time.sleep(0.2)
                continue

            faces = app.get(frame)

            if len(faces) == 0:
                print(
                    f"No face detected "
                    f"({len(embeddings)}/{CAPTURE_COUNT})"
                )
                time.sleep(0.2)
                continue

            if len(faces) > 1:
                print("Multiple faces detected. Keep only one person visible.")
                time.sleep(0.3)
                continue

            face = faces[0]

            bounding_box = face.bbox
            face_width = bounding_box[2] - bounding_box[0]
            face_height = bounding_box[3] - bounding_box[1]

            if face_width < 100 or face_height < 100:
                print("Move closer to the camera.")
                time.sleep(0.3)
                continue

            embedding = normalize_embedding(face.embedding)
            embeddings.append(embedding)

            print(
                f"Captured "
                f"{len(embeddings)}/{CAPTURE_COUNT}"
            )

            time.sleep(CAPTURE_INTERVAL_SECONDS)

    finally:
        camera.release()

    if len(embeddings) < MIN_VALID_CAPTURES:
        print()
        print(
            f"Enrollment failed. Only "
            f"{len(embeddings)} valid captures obtained."
        )
        sys.exit(1)

    average_embedding = np.mean(
        np.stack(embeddings),
        axis=0,
    )

    average_embedding = normalize_embedding(
        average_embedding
    )

    embedding_text = json.dumps(
        average_embedding.tolist()
    )

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM guests WHERE LOWER(name) = LOWER(?)",
        (employee_name,),
    )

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
            embedding_text,
        ),
    )

    connection.commit()
    connection.close()

    print()
    print(f"Successfully enrolled: {employee_name}")
    print(f"Valid captures used: {len(embeddings)}")


if __name__ == "__main__":
    main()
