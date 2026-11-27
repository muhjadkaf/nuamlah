"""Halaman verifikasi publik — `/trace/<serial>`.

Pembeli yang scan stiker serial produk Namlah mendarat di sini.
Menampilkan: autentik? produk, pabrik, tgl produksi/kadaluarsa — TANPA pemilik & riwayat.
"""
import html
import logging
import re

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)

_SERIAL_RE = re.compile(r'^[A-Za-z0-9\-]{6,40}$')

_CSS = """
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  min-height: 100vh; display: flex; align-items: center; justify-content: center;
  padding: 24px 16px;
  background-color: #0C2F21;
  background-image: radial-gradient(circle at 20% 15%, rgba(240,184,72,.16), transparent 45%),
                    radial-gradient(circle at 85% 85%, rgba(31,122,77,.38), transparent 50%);
  font-family: Georgia, 'Times New Roman', system-ui, sans-serif;
}
.card {
  width: 100%; max-width: 460px; background: #FFFDF7; border-radius: 28px;
  border: 3px solid #F0B848; box-shadow: 0 30px 80px rgba(0,0,0,.45);
  overflow: hidden; text-align: center;
}
.topbar { height: 10px; background: linear-gradient(90deg, #1F7A4D, #F0B848, #1F7A4D); }
.inner { padding: 26px 26px 22px; }
.wordmark { font-size: 15px; letter-spacing: .45em; text-indent: .45em; font-weight: 800; color: #1F7A4D; }
.wordmark b { color: #0C2F21; }
.tagline { font-size: 10px; color: #6B7A6D; letter-spacing: .08em; margin-top: 6px; text-transform: uppercase; }
.badge { display: inline-block; margin-top: 16px; padding: 6px 18px; border-radius: 999px;
  background: #0C2F21; color: #F0B848; font-size: 11px; font-weight: 800; letter-spacing: .2em; }
h1 { font-size: 22px; line-height: 1.3; color: #0C2F21; margin-top: 12px; }
.meta { margin-top: 14px; font-size: 13px; line-height: 1.9; color: #3C4A3F; }
.meta b { color: #0C2F21; }
.serial { margin-top: 10px; font-family: ui-monospace, Menlo, Consolas, monospace;
  font-size: 13px; letter-spacing: 2px; color: #0C2F21; background: #F4F1E8;
  border: 1px dashed #D5DDD2; border-radius: 10px; padding: 8px 12px; display: inline-block; }
.footer { margin-top: 18px; padding-top: 14px; border-top: 1px dashed #E4E8DE;
  font-size: 10.5px; color: #6B7A6D; }
.footer b { color: #1F7A4D; }
"""

_KIND_PAGE = "<main class=\"card\"><div class=\"topbar\"></div><div class=\"inner\"><div class=\"wordmark\">N A M <b>L A H</b></div><div class=\"tagline\">Produk lokal resmi PT Lokal Karya Bakti</div>{body}</div></main>"


def _page(title, body_html, status=200):
    doc = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · Namlah</title>
<meta property="og:title" content="{html.escape(title)} · Namlah">
<meta name="robots" content="noindex">
<style>{_CSS}</style>
</head>
<body>
{_KIND_PAGE.format(body=body_html)}
</body>
</html>"""
    return request.make_response(doc, headers=[
        ('Content-Type', 'text/html; charset=utf-8'),
        ('Cache-Control', 'no-store, max-age=0'),
        ('X-Content-Type-Options', 'nosniff'),
        ('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'"),
    ], status=status)


class NamlahTracePublic(http.Controller):

    @http.route('/trace/<string:serial>', type='http', auth='public', methods=['GET'], csrf=False)
    def verify(self, serial, **_):
        code = (serial or '').strip().upper()
        if not _SERIAL_RE.match(code):
            return _page('Kode tidak valid',
                         '<span class="badge">KODE TIDAK VALID</span><h1>Serial tidak dikenali</h1>'
                         '<p class="meta">Periksa kembali stiker pada produk Anda.</p>',
                         status=404)
        env = request.env(user=2, su=True)
        unit = env['x_namlah.qr.unit'].sudo().search([('x_serial', '=', code)], limit=1)
        if not unit:
            carton = env['x_namlah.qr.carton'].sudo().search([('x_code', '=', code)], limit=1)
            if carton:
                body = (
                    '<span class="badge">KARDUS NAMLAH ✓</span>'
                    f'<h1>Kardus {html.escape(carton.x_code)}</h1>'
                    '<div class="meta">'
                    f'<div>Produk: <b>{html.escape(carton.x_product_id.name if carton.x_product_id else "Produk Namlah")}</b></div>'
                    f'<div>Pabrik: <b>{html.escape(carton.x_factory_partner_id.name if carton.x_factory_partner_id else "Produsen Namlah")}</b></div>'
                    f'<div>Isi: <b>{int(carton.x_unit_count or 0)} serial</b></div>'
                    '</div>'
                    f'<div class="serial">{html.escape(carton.x_code)}</div>'
                    '<div class="footer"><b>Namlah</b> · Sarang Semut · <b>namlah.lokal.or.id</b></div>'
                )
                return _page('Kardus Namlah · ' + carton.x_code, body, status=200)
            return _page('Serial tidak ditemukan',
                         '<span class="badge">TIDAK TERDAFTAR</span><h1>Serial tidak ditemukan</h1>'
                         '<p class="meta">Produk ini mungkin palsu atau stikernya salah. '
                         'Laporkan ke Admin/Ratu koloni bila Anda ragu.</p>'
                         '<div class="serial">' + html.escape(code) + '</div>',
                         status=404)
        batch = unit.batch_id
        product = batch.x_product_id.name if batch and batch.x_product_id else 'Produk Namlah'
        factory = batch.x_factory_partner_id.name if batch and batch.x_factory_partner_id else 'Produsen Namlah'
        prod = batch.x_production_date.strftime('%d %b %Y') if batch and batch.x_production_date else '-'
        exp = batch.x_expiry_date.strftime('%d %b %Y') if batch and batch.x_expiry_date else '-'
        exp_line = f'<div>Kadaluarsa: <b>{html.escape(exp)}</b></div>' if batch and batch.x_expiry_date else ''
        body = (
            '<span class="badge">PRODUK ASLI ✓</span>'
            f'<h1>{html.escape(product)}</h1>'
            '<div class="meta">'
            f'<div>Pabrik/Pembuat: <b>{html.escape(factory)}</b></div>'
            f'<div>Produksi: <b>{html.escape(prod)}</b></div>'
            f'{exp_line}'
            '</div>'
            f'<div class="serial">{html.escape(code)}</div>'
            '<div class="footer"><b>Namlah</b> · Sarang Semut · <b>namlah.lokal.or.id</b></div>'
        )
        return _page('Produk ASLI · ' + product, body, status=200)
