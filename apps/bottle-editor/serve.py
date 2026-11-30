#!/usr/bin/env python3
"""Localhost-only static server for the standalone bottle editor.

Port 8090 is intentionally dedicated to this project. No other service on
this machine is started, restarted or rebound by this script.
"""

import http.server
import mimetypes
import os
import socketserver

ROOT = os.path.dirname(os.path.abspath(__file__))
HOST = "127.0.0.1"
PORT = 8090

mimetypes.add_type("application/octet-stream", ".hdr")
mimetypes.add_type("model/gltf+json", ".gltf")
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("font/woff2", ".woff2")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, fmt, *args):
        # Keep the terminal quiet; errors still surface in the browser console.
        pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    with Server((HOST, PORT), Handler) as httpd:
        print(f"Bottle editor ready: http://{HOST}:{PORT}/", flush=True)
        httpd.serve_forever()
