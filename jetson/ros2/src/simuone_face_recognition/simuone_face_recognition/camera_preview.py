import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2


class CameraPreview:
    def __init__(self):
        self.jpeg = None
        self.lock = threading.Lock()
        preview = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path not in ("/", "/camera.mjpg"):
                    self.send_error(404)
                    return

                self.send_response(200)
                self.send_header(
                    "Content-Type",
                    "multipart/x-mixed-replace; boundary=frame"
                )
                self.send_header("Cache-Control", "no-store")
                self.end_headers()

                try:
                    while True:
                        with preview.lock:
                            jpeg = preview.jpeg

                        if jpeg:
                            self.wfile.write(
                                b"--frame\r\n"
                                b"Content-Type: image/jpeg\r\n"
                                + f"Content-Length: {len(jpeg)}\r\n\r\n".encode()
                                + jpeg + b"\r\n"
                            )
                            self.wfile.flush()

                        time.sleep(0.5)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass

            def log_message(self, *args):
                pass

        # Accessible only locally, or through an SSH tunnel.
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 8765), Handler
        )
        self.server.daemon_threads = True

        threading.Thread(
            target=self.server.serve_forever,
            daemon=True
        ).start()

    def update(self, frame):
        success, encoded = cv2.imencode(
            ".jpg", frame,
            [int(cv2.IMWRITE_JPEG_QUALITY), 70]
        )

        if success:
            with self.lock:
                self.jpeg = encoded.tobytes()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
