import json
import mimetypes
import os
import pathlib
import urllib.error
import urllib.parse
import urllib.request

from odoo import http
from odoo.http import request, Response

# Root build Flutter web (apps/namlah_app/build/namlah_web). Bisa di-override via env var.
ROOT = pathlib.Path(os.environ.get('NAMLAH_WEB_ROOT', r'C:\Users\semua\Desktop\Lokalmart\apps\namlah_app\build\namlah_web')).resolve()

# Hanya layani pada host ini — host lain mendapat 404.
ALLOWED_HOSTS = frozenset({'namlah.lokal.or.id'})

# Bus kontrol Alkaff berjalan di service alkaff-web (127.0.0.1:8088) memakai
# serve.py yang sama dengan theater. Rute `/alkaff/control` diteruskan apa adanya
# ke upstream agar konsol /app tetap same-origin.
ALKAFF_CONTROL_UPSTREAM = os.environ.get(
    'ALKAFF_CONTROL_UPSTREAM', 'http://127.0.0.1:8088'
).rstrip('/')

# Bus kontrol tema SCENT berjalan di service theater (127.0.0.1:8089).
SCENT_CONTROL_UPSTREAM = os.environ.get(
    'SCENT_CONTROL_UPSTREAM', 'http://127.0.0.1:8089'
).rstrip('/')

_HOP_HEADERS = {
    'connection', 'keep-alive', 'proxy-authenticate', 'proxy-authorization',
    'te', 'trailers', 'transfer-encoding', 'upgrade', 'content-length', 'host',
}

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


def _host_allowed():
    host = (request.httprequest.host or '').split(':', 1)[0].strip().lower()
    return host in ALLOWED_HOSTS


def _json_response(payload, status=200):
    body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    response = Response(body, status=status, content_type='application/json; charset=utf-8')
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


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

    @http.route(
        ['/alkaff/control', '/alkaff/control/',
         '/alkaff/control/state', '/alkaff/control/state/'],
        type='http', auth='public', methods=['GET', 'POST', 'OPTIONS'],
        csrf=False, sitemap=False,
    )
    def alkaff_control_proxy(self, **kwargs):
        """Jembatan console /app → bus kontrol alkaff-web (same-origin)."""
        if not _host_allowed():
            return request.not_found()
        path = request.httprequest.path
        query = request.httprequest.query_string
        target = ALKAFF_CONTROL_UPSTREAM + path
        if query:
            target += '?' + query.decode('latin-1')

        length = int(request.httprequest.headers.get('Content-Length', 0) or 0)
        body = request.httprequest.get_data(cache=False) if length else None
        headers = {}
        original_host = request.httprequest.headers.get('Host', '')
        for key, value in request.httprequest.headers.items():
            if key.lower() not in _HOP_HEADERS:
                headers[key] = value
        headers['Host'] = urllib.parse.urlsplit(ALKAFF_CONTROL_UPSTREAM).netloc
        headers['X-Forwarded-Proto'] = request.httprequest.headers.get(
            'X-Forwarded-Proto', 'https'
        )
        headers['X-Forwarded-Host'] = original_host

        req = urllib.request.Request(
            target, data=body, headers=headers, method=request.httprequest.method
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read()
                status = resp.status
                content_type = resp.headers.get(
                    'Content-Type', 'application/json; charset=utf-8'
                )
        except urllib.error.HTTPError as exc:
            data = exc.read()
            status = exc.code
            content_type = exc.headers.get(
                'Content-Type', 'application/json; charset=utf-8'
            )
        except Exception:
            return _json_response({'error': 'Control bus tidak tersedia'}, 502)

        response = Response(data, status=status, content_type=content_type)
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        return response

    @http.route(
        ['/scent/control', '/scent/control/',
         '/scent/control/state', '/scent/control/state/'],
        type='http', auth='public', methods=['GET', 'POST', 'OPTIONS'],
        csrf=False, sitemap=False,
    )
    def scent_control_proxy(self, **kwargs):
        """Jembatan console /app → bus kontrol theater SCENT (same-origin)."""
        if not _host_allowed():
            return request.not_found()
        path = request.httprequest.path.replace('/scent/control', '/control', 1)
        query = request.httprequest.query_string
        target = SCENT_CONTROL_UPSTREAM + path
        if query:
            target += '?' + query.decode('latin-1')

        length = int(request.httprequest.headers.get('Content-Length', 0) or 0)
        body = request.httprequest.get_data(cache=False) if length else None
        headers = {}
        original_host = request.httprequest.headers.get('Host', '')
        for key, value in request.httprequest.headers.items():
            if key.lower() not in _HOP_HEADERS:
                headers[key] = value
        headers['Host'] = urllib.parse.urlsplit(SCENT_CONTROL_UPSTREAM).netloc
        headers['X-Forwarded-Proto'] = request.httprequest.headers.get(
            'X-Forwarded-Proto', 'https'
        )
        headers['X-Forwarded-Host'] = original_host

        req = urllib.request.Request(
            target, data=body, headers=headers, method=request.httprequest.method
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read()
                status = resp.status
                content_type = resp.headers.get(
                    'Content-Type', 'application/json; charset=utf-8'
                )
        except urllib.error.HTTPError as exc:
            data = exc.read()
            status = exc.code
            content_type = exc.headers.get(
                'Content-Type', 'application/json; charset=utf-8'
            )
        except Exception:
            return _json_response({'error': 'Control bus tidak tersedia'}, 502)

        response = Response(data, status=status, content_type=content_type)
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        return response
