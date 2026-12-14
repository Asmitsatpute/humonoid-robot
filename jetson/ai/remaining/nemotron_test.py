#!/usr/bin/env python3

import os
import sys
import json
import urllib.request
import urllib.error

API_KEY = os.environ.get("NVIDIA_API_KEY")

if not API_KEY:
    sys.exit("ERROR: NVIDIA_API_KEY is not configured.")

MODEL = "nvidia/nemotron-3-ultra-550b-a55b"

question = " ".join(sys.argv[1:]).strip()

if not question:
    question = "Hello Simu One, introduce yourself."

payload = {
    "model": MODEL,
    "messages": [
        {
            "role": "system",
            "content": (
                "You are Simu One, a friendly humanoid "
                "receptionist robot developed at Simusoft Technologies. "
                "You have a camera, speaker, and servo-controlled hands. "
                "Answer naturally in 1 or 2 short sentences. "
                "Do not claim to perform actions you have not performed."
            )
        },
        {
            "role": "user",
            "content": question
        }
    ],
    "temperature": 1.0,
    "top_p": 0.95,
    "max_tokens": 256,
    "stream": False,
    "chat_template_kwargs": {
        "enable_thinking": False
    }
}

request = urllib.request.Request(
    "https://integrate.api.nvidia.com/v1/chat/completions",
    data=json.dumps(payload).encode("utf-8"),
    headers={
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    },
    method="POST"
)

print("Connecting to NVIDIA Nemotron 3 Ultra...")

try:
    with urllib.request.urlopen(
        request,
        timeout=120
    ) as response:
        result = json.load(response)

    answer = result["choices"][0]["message"]["content"]

    print("\n========== SIMU ONE AI ==========")
    print(answer or "No text response returned.")
    print("=================================")

except urllib.error.HTTPError as error:
    print("NVIDIA API HTTP error:", error.code)
    print(
        error.read().decode(
            "utf-8",
            errors="replace"
        )[:500]
    )

except Exception as error:
    print("Nemotron request failed:", error)
