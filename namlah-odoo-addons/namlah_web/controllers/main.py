import mimetypes
import os
import pathlib

from odoo import http
from odoo.http import request, Response

# Root build Flutter web (apps/namlah_app/build/namlah_web). Bisa di-override via env var.
# Default dihitung dari lokasi modul agar tidak bergantung pada path mesin tertentu.
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
ROOT = pathlib.Path(
    os.environ.get('NAMLAH_WEB_ROOT')
    or _REPO_ROOT / 'apps' / 'namlah_app' / 'build' / 'namlah_web'
).resolve()

# Hanya layani pada host ini — host lain mendapat 404.
ALLOWED_HOSTS = frozenset({'namlah.lokal.or.id'})

_MIME = {
    '.html': 'text/html; charset=utf-8',
    '.js': 'application/javascript; charset=utf-8',
    '.mjs': 'application/javascript; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.map': 'application/json; charset=utf-8',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.gif': 'image/gif',
    '.svg': 'image/svg+xml',
    '.ico': 'image/x-icon',
    '.webp': 'image/webp',
    '.woff': 'font/woff',
    '.woff2': 'font/woff2',
    '.ttf': 'font/ttf',
    '.otf': 'font/otf',
    '.wasm': 'application/wasm',
    '.bin': 'application/octet-stream',
    '.txt': 'text/plain; charset=utf-8',
}

# File yang TIDAK boleh di-cache lama: shell aplikasi, entry JS & manifest.
# `flutter build web` menghasilkan main.dart.js dengan konten baru tapi nama sama,
# jadi harus no-store agar pengguna langsung memakai versi terbaru (bukan cache edge/browser).
_NO_STORE = {'index.html', 'manifest.json', 'flutter_bootstrap.js', 'flutter.js', 'main.dart.js', 'version.json'}


class NamlahWebController(http.Controller):

    @http.route(['/app', '/app/', '/app/<path:path>'], type='http', auth='public', methods=['GET'], sitemap=False)
    def namlah_static(self, path=None, **kwargs):
        host = (request.httprequest.host or '').split(':', 1)[0].strip().lower()
        if host not in ALLOWED_HOSTS:
            return request.not_found()

        rel = (path or 'index.html').lstrip('/')
        try:
            target = (ROOT / rel).resolve()
        except (OSError, ValueError):
            return request.not_found()
        if target != ROOT and ROOT not in target.parents:
            return request.not_found()
        if not target.is_file():
            return request.not_found()

        ext = target.suffix.lower()
        content_type = _MIME.get(ext) or mimetypes.guess_type(str(target))[0] or 'application/octet-stream'
        cache = 'no-store' if target.name in _NO_STORE else 'public, max-age=3600'
        try:
            body = target.read_bytes()
        except OSError:
            return request.not_found()

        response = Response(body, status=200, content_type=content_type)
        response.headers['Cache-Control'] = cache
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        return response
