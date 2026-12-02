"""
target.py - a deliberately small server, for load testing practice.

Run it:   python3 target.py
It listens on http://127.0.0.1:8000

Configurable via environment variables:
    WORKERS=5 WORK_SECONDS=0.05 python3 target.py
"""
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WORKERS = int(os.environ.get("WORKERS", "5"))                  # how many requests the server works on at once
WORK_SECONDS = float(os.environ.get("WORK_SECONDS", "0.05"))   # how long one request takes to process
SLOW_FACTOR = 4                                                # GET /slow takes SLOW_FACTOR x WORK_SECONDS

gate = threading.Semaphore(WORKERS)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        with gate:                      # only WORKERS get through here at a time (shared by /slow too)
            if self.path == "/slow":
                time.sleep(WORK_SECONDS * SLOW_FACTOR)
            else:
                time.sleep(WORK_SECONDS)
            body = json.dumps({"ok": True, "path": self.path}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *args):
        pass                            # quiet, so you can watch Locust instead


if __name__ == "__main__":
    print("listening on http://127.0.0.1:8000")
    print(f"capacity: {WORKERS} / {WORK_SECONDS} s = "
          f"{int(WORKERS / WORK_SECONDS)} requests per second")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
