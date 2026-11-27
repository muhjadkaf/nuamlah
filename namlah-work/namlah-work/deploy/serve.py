#!/usr/bin/env python3
"""Server statis Flutter web + proxy same-origin ke Odoo nml (127.0.0.1:8071).

- File yang ada di www/ disajikan langsung (asset Flutter, index.html, dll).
- Path Odoo (/api/, /discuss, /web/, /q/, /trace/, ...) diteruskan ke Odoo.
- Path aplikasi lainnya jatuh ke index.html (SPA fallback).
- Hanya mendengar di 127.0.0.1; akses publik lewat tunnel Cloudflare.
"""
import http.server
import mimetypes
import os
import socketserver
import sys
import urllib.error
import urllib.parse
import urllib.request

WWW = os.path.abspath(os.environ.get("NAMLAH_WEB_WWW", "/home/mintbag/namlah-web/www"))
UPSTREAM = os.environ.get("NAMLAH_WEB_UPSTREAM", "http://127.0.0.1:8071")
PORT = int(os.environ.get("NAMLAH_WEB_PORT", "8085"))

PROXY_PREFIXES = (
    "/api/", "/api", "/discuss", "/web/", "/website/", "/mail/",
    "/webdav/", "/q/", "/trace/", "/calendar/", "/odoo/", "/robots.txt",
)
HOP_HEADERS = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "te", "trailers", "transfer-encoding", "upgrade", "content-length",
    "host",
}
CACHE_CONTROL = {
    ".js": "public, max-age=3600",
    ".mjs": "public, max-age=3600",
    ".css": "public, max-age=3600",
    ".wasm": "public, max-age=3600",
    ".json": "public, max-age=3600",
    ".png": "public, max-age=86400",
    ".jpg": "public, max-age=86400",
    ".jpeg": "public, max-age=86400",
    ".webp": "public, max-age=86400",
    ".svg": "public, max-age=86400",
    ".ico": "public, max-age=86400",
    ".woff": "public, max-age=31536000, immutable",
    ".woff2": "public, max-age=31536000, immutable",
    ".ttf": "public, max-age=31536000, immutable",
}


def safe_path(raw_path):
    decoded = urllib.parse.unquote(raw_path)
    normalized = os.path.normpath(decoded).lstrip("/")
    if normalized.startswith("..") or os.path.isabs(normalized):
        return None
    return os.path.join(WWW, normalized)


def is_proxy_path(path):
    return any(path == p.rstrip("/") or path.startswith(p) for p in PROXY_PREFIXES)


class Handler(http.server.SimpleHTTPRequestHandler):
    server_version = "NamlahWeb/1.0"
    protocol_version = "HTTP/1.1"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WWW, **kwargs)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send_bytes(self, data, status=200, content_type="application/octet-stream", extra=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _serve_file(self, filepath):
        ext = os.path.splitext(filepath)[1].lower()
        ctype = mimetypes.guess_type(filepath)[0] or "application/octet-stream"
        if ext in (".html", ".js", ".mjs", ".css", ".json"):
            ctype = ctype + "; charset=utf-8" if "charset" not in ctype else ctype
        try:
            with open(filepath, "rb") as fh:
                data = fh.read()
        except OSError:
            self._send_bytes(b"Not found", status=404)
            return
        headers = {}
        if CACHE_CONTROL.get(ext):
            headers["Cache-Control"] = CACHE_CONTROL[ext]
        if ext == ".html":
            headers["Cache-Control"] = "no-cache"
        self._send_bytes(data, content_type=ctype, extra=headers)

    def _proxy(self, path):
        length = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(length) if length else None
        query = self.path.split("?", 1)[1] if "?" in self.path else ""
        target = UPSTREAM + path + (("?" + query) if query else "")
        headers = {}
        for key, value in self.headers.items():
            if key.lower() not in HOP_HEADERS:
                headers[key] = value
        headers["Host"] = self.headers.get("Host", "app.lokal.or.id")
        headers["X-Forwarded-Proto"] = self.headers.get("X-Forwarded-Proto", "https")
        headers["X-Forwarded-Host"] = headers["Host"]
        req = urllib.request.Request(target, data=body, headers=headers, method=self.command)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
                status = resp.status
                response_headers = dict(resp.headers.items())
        except urllib.error.HTTPError as exc:
            data = exc.read()
            status = exc.code
            response_headers = dict(exc.headers.items())
        except Exception as exc:  # pragma: no cover - jaringan lokal
            self._send_bytes(("Upstream error: %s" % exc).encode(), status=502)
            return
        sent = {}
        for key, value in response_headers.items():
            low = key.lower()
            if low in HOP_HEADERS or low in ("content-encoding", "content-length"):
                continue
            if low == "location" and value.startswith(UPSTREAM):
                value = value.replace(UPSTREAM, "", 1)
            sent[key] = value
        self._send_bytes(data, status=status,
                         content_type=response_headers.get("Content-Type", "application/octet-stream"),
                         extra=sent)

    def _handle(self):
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path
        filepath = safe_path(path)
        if filepath and os.path.isfile(filepath):
            self._serve_file(filepath)
            return
        if is_proxy_path(path):
            self._proxy(path)
            return
        if filepath and os.path.isdir(filepath):
            index = os.path.join(filepath, "index.html")
            if os.path.isfile(index):
                self._serve_file(index)
                return
        self._serve_file(os.path.join(WWW, "index.html"))

    do_GET = _handle
    do_HEAD = _handle
    do_POST = _handle
    do_PUT = _handle
    do_PATCH = _handle
    do_DELETE = _handle
    do_OPTIONS = _handle


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    if not os.path.isfile(os.path.join(WWW, "index.html")):
        raise SystemExit("index.html belum ada di %s" % WWW)
    with Server(("127.0.0.1", PORT), Handler) as httpd:
        sys.stderr.write("Namlah web listening on 127.0.0.1:%d (www=%s, upstream=%s)\n"
                         % (PORT, WWW, UPSTREAM))
        httpd.serve_forever()
