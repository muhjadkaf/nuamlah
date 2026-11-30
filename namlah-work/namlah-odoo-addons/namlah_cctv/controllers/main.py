import base64
import logging

from odoo import http
from odoo.http import request, Response
from odoo.tools import format_datetime

_logger = logging.getLogger(__name__)

# Halaman CCTV hanya hidup di subdomain ini — host lain mendapat 404.
ALLOWED_HOSTS = frozenset({'iot.lokal.or.id'})

_STATUS_LABEL = {'online': 'Online', 'offline': 'Offline', 'maintenance': 'Maintenance'}


def _host_ok():
    host = (request.httprequest.host or '').split(':', 1)[0].strip().lower()
    return host in ALLOWED_HOSTS


def _binary_bytes(value):
    """Binary field (attachment=True) di Odoo 20 → bytes. Kompatibel dengan
    nilai lama (str/bytes base64)."""
    if not value:
        return None
    content = getattr(value, 'content', None)
    if content is not None:
        return content
    try:
        return base64.b64decode(value)
    except Exception:
        return value


def _akses(user):
    """Return (is_internal, koloni_code) untuk user yang sedang login."""
    is_internal = user.has_group('base.group_user')
    koloni = (user.x_namlah_active_koloni_code or '').strip()
    if not koloni:
        membership = request.env['x_namlah.membership'].sudo().search(
            [('x_user_id', '=', user.id), ('x_status', '=', 'active')],
            limit=1, order='id desc',
        )
        if membership:
            koloni = (membership.x_koloni_code or '').strip()
    return is_internal, koloni


def _site_visible(site, is_internal, koloni):
    if is_internal:
        return True
    site_koloni = (site.x_koloni_code or '').strip()
    return not site_koloni or site_koloni == koloni


class NamlahIotCctv(http.Controller):

    # ------------------------------------------------------------------
    # Beranda IoT — daftar kios
    # ------------------------------------------------------------------
    @http.route(['/iot'], type='http', auth='public', website=True, sitemap=False, methods=['GET'])
    def iot_home(self, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        if user._is_public():
            return request.render('namlah_cctv.iot_need_login', {})

        is_internal, koloni = _akses(user)
        # sudo: otorisasi ditegakkan di controller (pola Namlah); portal difilter manual.
        sites = request.env['x_namlah.cctv.site'].sudo().search(
            [('active', '=', True)], order='sequence, name',
        )
        site_dicts = []
        for site in sites:
            if not _site_visible(site, is_internal, koloni):
                continue
            cams = site.camera_ids
            site_dicts.append({
                'id': site.id,
                'name': site.name,
                'koloni': site.x_koloni_code or '',
                'address': site.x_address or '',
                'camera_count': len(cams),
                'online_count': len(cams.filtered(lambda c: c.x_status == 'online')),
            })
        return request.render('namlah_cctv.iot_home', {
            'user_name': user.partner_id.name or user.login,
            'koloni_code': koloni,
            'is_internal': is_internal,
            'scope_label': 'mode internal — semua kios' if is_internal else (
                f'koloni {koloni}' if koloni else 'koloni belum diatur'
            ),
            'sites': site_dicts,
        })

    # ------------------------------------------------------------------
    # Detail kios — grid kamera
    # ------------------------------------------------------------------
    @http.route(['/iot/site/<int:site_id>'], type='http', auth='public', website=True, sitemap=False, methods=['GET'])
    def iot_site(self, site_id, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        if user._is_public():
            return request.render('namlah_cctv.iot_need_login', {})

        site = request.env['x_namlah.cctv.site'].sudo().browse(site_id)
        if not site.exists() or not site.active:
            return request.not_found()
        is_internal, koloni = _akses(user)
        if not _site_visible(site, is_internal, koloni):
            return request.render('namlah_cctv.iot_forbidden', {})

        tz = user.tz or 'Asia/Jakarta'
        cameras = []
        for cam in site.camera_ids.filtered('active'):
            cameras.append({
                'id': cam.id,
                'name': cam.name,
                'stream_type': cam.x_stream_type,
                'stream_url': cam.x_stream_url or '',
                'status': cam.x_status,
                'status_label': _STATUS_LABEL.get(cam.x_status, cam.x_status),
                'last_seen': format_datetime(request.env, cam.x_last_seen, tz=tz) if cam.x_last_seen else '',
                'has_snapshot': bool(cam.x_snapshot),
            })
        return request.render('namlah_cctv.iot_site', {
            'site': {
                'id': site.id,
                'name': site.name,
                'koloni': site.x_koloni_code or '',
                'address': site.x_address or '',
            },
            'cameras': cameras,
        })

    # ------------------------------------------------------------------
    # Snapshot kamera (JPEG) — untuk thumbnail & mode offline
    # ------------------------------------------------------------------
    @http.route(['/iot/snapshot/<int:camera_id>'], type='http', auth='public', website=True, sitemap=False, methods=['GET'])
    def iot_snapshot(self, camera_id, **kwargs):
        if not _host_ok():
            return request.not_found()
        user = request.env.user
        if user._is_public():
            return request.not_found()

        camera = request.env['x_namlah.cctv.camera'].sudo().browse(camera_id)
        if not camera.exists() or not camera.active:
            return request.not_found()
        is_internal, koloni = _akses(user)
        if not _site_visible(camera.site_id, is_internal, koloni):
            return request.not_found()
        if not camera.x_snapshot:
            return request.not_found()

        body = _binary_bytes(camera.x_snapshot)
        if body is None:
            return request.not_found()
        return Response(body, status=200, mimetype='image/jpeg', headers={
            'Cache-Control': 'no-store',
            'X-Content-Type-Options': 'nosniff',
        })
