import mimetypes
import os
import pathlib

from odoo import http
from odoo.http import request, Response

# Root dasar build Flutter web — dua varian (light: mart.lokal.or.id, dark: mart2.lokal.or.id).
_ROOT_LIGHT = pathlib.Path(os.environ.get('LOKALMART_WEB_ROOT', r'C:\Users\semua\Desktop\Lokalmart\apps\namlah_app\build\lokalmart_web')).resolve()
# Sejak 22 Nov 2026 dark = replika penuh Namlah Customer APK dari apps/namlah_customer.
# Path ini terpisah dari build light agar tidak bisa tertimpa. Perlu restart Odoo agar
# default baru dipakai proses berjalan; env LOKALMART_DARK_WEB_ROOT tetap bisa override.
_ROOT_DARK = pathlib.Path(os.environ.get('LOKALMART_DARK_WEB_ROOT', r'C:\Users\semua\Desktop\Lokalmart\apps\namlah_customer\build\web')).resolve()
ROOTS = {
    'mart.lokal.or.id': _ROOT_LIGHT,
    'mart2.lokal.or.id': _ROOT_DARK,
}

# Hanya layani pada host ini — host lain (mis. namlah.lokal.or.id) mendapat 404,
# website Namlah tidak terpengaruh sama sekali.
ALLOWED_HOSTS = frozenset(ROOTS.keys())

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

# File yang TIDAK boleh di-cache lama: shell aplikasi & manifest — harus selalu segar
# agar setelah `flutter build web` pengguna langsung memakai versi terbaru.
_NO_STORE = {'index.html', 'manifest.json', 'flutter_bootstrap.js', 'flutter.js'}


class LokalMartWebController(http.Controller):

    @http.route(['/lokalmart', '/lokalmart/', '/lokalmart/<path:path>'], type='http', auth='public', methods=['GET'], sitemap=False)
    def lokalmart_static(self, path=None, **kwargs):
        host = (request.httprequest.host or '').split(':', 1)[0].strip().lower()
        root = ROOTS.get(host)
        if root is None:
            return request.not_found()

        rel = (path or 'index.html').lstrip('/')
        try:
            target = (root / rel).resolve()
        except (OSError, ValueError):
            return request.not_found()
        if target != root and root not in target.parents:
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
