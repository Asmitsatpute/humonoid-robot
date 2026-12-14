#!/usr/bin/env python3

import json
import sqlite3
import subprocess
import sys

DB_PATH = "/home/vivek/simuone_ws/database/guests.db"
ENROLL_SCRIPT = "/home/vivek/simuone_ws/live_enroll_employee.py"

if len(sys.argv) < 2:
    print('Usage: python3 add_employee.py "Employee Name"')
    raise SystemExit(1)

name = " ".join(sys.argv[1:]).strip()

if not name:
    raise SystemExit("Employee name cannot be empty")

placeholder = json.dumps([0.0] * 512)

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

existing = cursor.execute(
    "SELECT COUNT(*) FROM guests WHERE name = ?",
    (name,)
).fetchone()[0]

if existing == 0:
    cursor.execute(
        "INSERT INTO guests(name, face_embedding) VALUES (?, ?)",
        (name, placeholder)
    )
    connection.commit()
    print(f'Created employee record: "{name}"')
else:
    print(f'Employee already exists: "{name}"')

connection.close()

result = subprocess.run(
    ["python3", ENROLL_SCRIPT, name],
    check=False
)

if result.returncode != 0:
    print()
    print("Enrollment failed. Removing the placeholder record.")

    connection = sqlite3.connect(DB_PATH)
    connection.execute(
        """
        DELETE FROM guests
        WHERE name = ?
        AND face_embedding = ?
        """,
        (name, placeholder)
    )
    connection.commit()
    connection.close()

    raise SystemExit(result.returncode)

print()
print(f'Enrollment completed for: "{name}"')
