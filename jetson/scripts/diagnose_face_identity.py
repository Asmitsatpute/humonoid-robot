import os
import sys
import json
import time
import sqlite3

import cv2
import numpy as np
from insightface.app import FaceAnalysis


PHOTO_DIR = "/home/vivek/simuone_ws/employee_photos"

DATABASES = [
    "/home/vivek/simuone_ws/database/guests.db",
    "/home/vivek/simuone_ws/database/guests_before_rebuild.db",
    "/home/vivek/simuone_ws/database/guests_backup.db",
]

CAMERA_INDEX = 0
CAPTURE_COUNT = 8


def normalize(embedding):
    embedding = np.asarray(embedding, dtype=np.float32).reshape(-1)
    norm = np.linalg.norm(embedding)

    if norm <= 0:
        raise ValueError("Zero-length embedding")

    return embedding / norm


def similarity(a, b):
    a = normalize(a)
    b = normalize(b)
    return float(np.dot(a, b))


def face_area(face):
    x1, y1, x2, y2 = face.bbox
    return max(0.0, x2 - x1) * max(0.0, y2 - y1)


def load_database(path):
    if not os.path.exists(path):
        return []

    connection = sqlite3.connect(path)
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT name, face_embedding FROM guests"
        )
        rows = cursor.fetchall()
    except sqlite3.Error as error:
        print(f"Database error in {path}: {error}")
        rows = []
    finally:
        connection.close()

    records = []

    for name, embedding_text in rows:
        try:
            embedding = normalize(
                json.loads(embedding_text)
            )

            if embedding.size == 512:
                records.append((name, embedding))
        except Exception as error:
            print(
                f"Invalid row in {os.path.basename(path)} "
                f"for {name}: {error}"
            )

    return records


def print_results(title, scores, expected_name):
    print()
    print("=" * 70)
    print(title)
    print("=" * 70)

    scores.sort(reverse=True, key=lambda item: item[0])

    for position, (score, name) in enumerate(scores[:10], start=1):
        marker = ""

        if name.casefold() == expected_name.casefold():
            marker = "  <--- EXPECTED"

        print(
            f"{position:2d}. {name:30s} "
            f"{score:.4f}{marker}"
        )

    expected_scores = [
        score
        for score, name in scores
        if name.casefold() == expected_name.casefold()
    ]

    if expected_scores:
        print(
            f"\nExpected identity best score: "
            f"{max(expected_scores):.4f}"
        )
    else:
        print(
            "\nExpected identity was not present "
            "in this source."
        )


def capture_live_embedding(app):
    camera = cv2.VideoCapture(
        CAMERA_INDEX,
        cv2.CAP_V4L2
    )

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    camera.set(cv2.CAP_PROP_FPS, 15)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not camera.isOpened():
        raise RuntimeError("Could not open camera")

    embeddings = []
    attempts = 0

    print()
    print("Look directly at the camera.")
    print("Keep only one person in the frame.")

    while (
        len(embeddings) < CAPTURE_COUNT
        and attempts < 50
    ):
        attempts += 1

        camera.grab()
        success, frame = camera.read()

        if not success or frame is None:
            continue

        faces = app.get(frame)

        if not faces:
            print(
                f"Attempt {attempts}: no face"
            )
            time.sleep(0.25)
            continue

        selected = max(faces, key=face_area)

        embedding = normalize(
            selected.embedding
        )

        embeddings.append(embedding)

        bbox = selected.bbox.astype(int).tolist()

        print(
            f"Capture {len(embeddings)}/{CAPTURE_COUNT} "
            f"| faces={len(faces)} "
            f"| bbox={bbox}"
        )

        time.sleep(0.35)

    camera.release()

    if len(embeddings) < 3:
        raise RuntimeError(
            f"Only {len(embeddings)} valid captures obtained"
        )

    live_average = normalize(
        np.mean(
            np.stack(embeddings),
            axis=0
        )
    )

    consistency_scores = [
        similarity(live_average, embedding)
        for embedding in embeddings
    ]

    print()
    print(
        "Live capture consistency: "
        f"min={min(consistency_scores):.4f}, "
        f"max={max(consistency_scores):.4f}, "
        f"average={np.mean(consistency_scores):.4f}"
    )

    return live_average


def compare_photos(app, live_embedding):
    scores = []

    supported = (
        ".jpg",
        ".jpeg",
        ".png"
    )

    for file_name in sorted(os.listdir(PHOTO_DIR)):
        if not file_name.lower().endswith(supported):
            continue

        path = os.path.join(
            PHOTO_DIR,
            file_name
        )

        image = cv2.imread(path)

        if image is None:
            print(f"Unreadable photo: {file_name}")
            continue

        faces = app.get(image)

        if not faces:
            print(f"No face in photo: {file_name}")
            continue

        selected = max(faces, key=face_area)

        photo_embedding = normalize(
            selected.embedding
        )

        name = os.path.splitext(file_name)[0]
        name = name.replace("_", " ").strip()

        score = similarity(
            live_embedding,
            photo_embedding
        )

        scores.append((score, name))

    return scores


def main():
    if len(sys.argv) < 2:
        print(
            'Usage: python3 diagnose_face_identity.py '
            '"Actual Employee Name"'
        )
        sys.exit(1)

    expected_name = sys.argv[1].strip()

    print("Loading InsightFace buffalo_l...")

    app = FaceAnalysis(name="buffalo_l")
    app.prepare(
        ctx_id=-1,
        det_size=(640, 640)
    )

    live_embedding = capture_live_embedding(app)

    for database_path in DATABASES:
        records = load_database(database_path)

        print()
        print(
            f"{os.path.basename(database_path)}: "
            f"{len(records)} records"
        )

        scores = [
            (
                similarity(live_embedding, embedding),
                name
            )
            for name, embedding in records
        ]

        print_results(
            f"DATABASE: {database_path}",
            scores,
            expected_name
        )

    photo_scores = compare_photos(
        app,
        live_embedding
    )

    print_results(
        "DIRECT COMPARISON WITH ORIGINAL PHOTOS",
        photo_scores,
        expected_name
    )


if __name__ == "__main__":
    main()
