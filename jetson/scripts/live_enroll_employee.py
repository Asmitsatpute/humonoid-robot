import sys
import time
import json
import sqlite3

import cv2
import numpy as np
from insightface.app import FaceAnalysis


DB_PATH = "/home/vivek/simuone_ws/database/guests.db"
CAMERA_INDEX = 0

SAMPLE_COUNT = 15
MIN_FACE_WIDTH = 140
MIN_FACE_HEIGHT = 140
CAPTURE_INTERVAL = 0.5
MAX_WAIT_SECONDS = 120


def normalize_embedding(embedding):
    embedding = np.asarray(
        embedding,
        dtype=np.float32
    ).flatten()

    norm = np.linalg.norm(embedding)

    if norm == 0:
        raise ValueError("Embedding norm is zero")

    return embedding / norm


def face_area(face):
    x1, y1, x2, y2 = face.bbox

    width = max(0.0, float(x2 - x1))
    height = max(0.0, float(y2 - y1))

    return width * height


def close_resources(cap, connection):
    if cap is not None and cap.isOpened():
        cap.release()

    if connection is not None:
        connection.close()


if len(sys.argv) < 2:
    print(
        'Usage: python3 live_enroll_employee.py '
        '"Employee Name"'
    )
    sys.exit(1)


employee_name = " ".join(sys.argv[1:]).strip()

print(f"Live enrollment for: {employee_name}")
print("Loading InsightFace...")

app = FaceAnalysis(
    name="buffalo_l",
    providers=["CPUExecutionProvider"]
)

app.prepare(
    ctx_id=-1,
    det_size=(640, 640)
)

cap = cv2.VideoCapture(
    CAMERA_INDEX,
    cv2.CAP_V4L2
)

cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_FPS, 15)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

if not cap.isOpened():
    print("ERROR: Could not open camera")
    sys.exit(1)


connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

cursor.execute(
    "SELECT COUNT(*) FROM guests WHERE name = ?",
    (employee_name,)
)

record_count = cursor.fetchone()[0]

if record_count == 0:
    print(
        f'ERROR: Employee "{employee_name}" '
        "was not found in the database."
    )

    close_resources(cap, connection)
    sys.exit(1)


print()
print("Stand directly in front of the camera.")
print("Keep your face well lit.")
print("Remain about 50-80 cm from the camera.")
print("Slowly move your head slightly left and right.")
print("Press Ctrl+C to cancel.")
print()

embeddings = []
last_capture_time = 0.0
start_time = time.time()
last_status_time = 0.0

try:
    while len(embeddings) < SAMPLE_COUNT:
        if time.time() - start_time > MAX_WAIT_SECONDS:
            print(
                "\nERROR: Enrollment timed out before "
                "enough samples were captured."
            )

            close_resources(cap, connection)
            sys.exit(1)

        # Flush stale frames.
        cap.grab()
        cap.grab()

        success, frame = cap.read()

        if not success or frame is None:
            print("Camera frame read failed")
            time.sleep(0.2)
            continue

        faces = app.get(frame)

        now = time.time()

        if not faces:
            if now - last_status_time >= 2.0:
                print("No face detected. Look toward the camera.")
                last_status_time = now

            continue

        selected_face = max(
            faces,
            key=face_area
        )

        x1, y1, x2, y2 = selected_face.bbox.astype(int)

        width = x2 - x1
        height = y2 - y1

        if width < MIN_FACE_WIDTH or height < MIN_FACE_HEIGHT:
            if now - last_status_time >= 2.0:
                print(
                    f"Face too small: {width}x{height}. "
                    "Move closer."
                )
                last_status_time = now

            continue

        if now - last_capture_time < CAPTURE_INTERVAL:
            continue

        embedding = normalize_embedding(
            selected_face.embedding
        )

        embeddings.append(embedding)
        last_capture_time = now

        print(
            f"Captured sample "
            f"{len(embeddings)}/{SAMPLE_COUNT} "
            f"| faces={len(faces)} "
            f"| bbox={width}x{height} "
            f"| norm={np.linalg.norm(selected_face.embedding):.3f}"
        )

except KeyboardInterrupt:
    print("\nEnrollment cancelled.")

    close_resources(cap, connection)
    sys.exit(0)


cap.release()

average_embedding = np.mean(
    np.stack(embeddings),
    axis=0
)

average_embedding = normalize_embedding(
    average_embedding
)

embedding_text = json.dumps(
    average_embedding.tolist()
)

cursor.execute(
    """
    UPDATE guests
    SET face_embedding = ?
    WHERE name = ?
    """,
    (
        embedding_text,
        employee_name
    )
)

connection.commit()
connection.close()

print()
print(
    f"Live enrollment completed for "
    f"{employee_name}."
)
print(
    f"Saved averaged embedding from "
    f"{len(embeddings)} samples."
)
