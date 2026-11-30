"""Landing page publik untuk QR Namlah — `/q/<kode>`.

Siapa pun yang scan QR (mis. stiker di produk/aktivitas Namlah) mendarat di sini.
Tanpa login; konten diambil dari `x_namlah.qr` (dikelola Admin Institute di web app).
Setiap kunjungan menambah `x_scan_count` (metrik sederhana per QR).
"""
import base64
import html
import io
import logging
import re

from odoo import http
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import get_actor

from .identity_shared import (
    access_tier,
    can_view_transactions,
    ensure_identity,
    field,
    identity_payload,
    is_role_qr,
    landing_blocks,
    owner_transactions,
    role_label,
    rupiah_text,
)

try:
    import qrcode
except ImportError:  # QR gambar opsional — halaman tetap tampil tanpa QR bila pustaka absen.
    qrcode = None

_logger = logging.getLogger(__name__)

_CODE_RE = re.compile(r'^[a-z0-9]{6,32}$')

_CSS = """
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  min-height: 100vh; display: flex; align-items: center; justify-content: center;
  padding: 24px 16px;
  background: #0C2F21 radial-gradient(circle at 20% 15%, rgba(240,184,72,.14), transparent 45%),
              #0C2F21 radial-gradient(circle at 85% 85%, rgba(31,122,77,.35), transparent 50%),
              #0C2F21;
  background-color: #0C2F21;
  font-family: Georgia, 'Times New Roman', system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  color: #142018;
}
.card {
  width: 100%; max-width: 440px; background: #FFFDF7; border-radius: 28px;
  border: 3px solid #F0B848; box-shadow: 0 30px 80px rgba(0,0,0,.45);
  overflow: hidden; text-align: center;
}
.topbar { height: 10px; background: linear-gradient(90deg, #1F7A4D, #F0B848, #1F7A4D); }
.inner { padding: 26px 26px 22px; }
.wordmark { font-size: 15px; letter-spacing: .45em; text-indent: .45em; font-weight: 800; color: #1F7A4D; }
.wordmark b { color: #0C2F21; }
.tagline { font-size: 10px; color: #6B7A6D; letter-spacing: .08em; margin-top: 6px; text-transform: uppercase; }
.chip {
  display: inline-block; margin-top: 14px; padding: 4px 14px; border-radius: 999px;
  background: #EAF1EA; border: 1px solid #D5DDD2; color: #0C2F21;
  font-size: 10px; font-weight: 800; letter-spacing: .18em;
}
h1 { font-size: 26px; line-height: 1.25; color: #0C2F21; margin-top: 12px; }
.price { font-size: 21px; font-weight: 800; color: #1F7A4D; margin-top: 8px; }
.product-img { display: block; margin: 16px auto 0; width: 200px; height: 200px;
  object-fit: contain; border-radius: 18px; background: #fff; border: 1px solid #E4E8DE; }
.qr-img { display: block; margin: 16px auto 0; max-width: 100%; width: 200px; height: 200px;
  object-fit: cover; border-radius: 18px; border: 1px solid #E4E8DE; }
.body { margin-top: 14px; font-size: 14.5px; line-height: 1.6; color: #3C4A3F; white-space: normal; }
.cta {
  display: inline-block; margin-top: 18px; padding: 13px 26px; border-radius: 999px;
  background: #0C2F21; color: #FFFDF7 !important; text-decoration: none;
  font-size: 13px; font-weight: 800; letter-spacing: .04em; border: 2px solid #F0B848;
}
.footer { margin-top: 20px; padding-top: 14px; border-top: 1px dashed #E4E8DE;
  font-size: 10.5px; color: #6B7A6D; letter-spacing: .04em; }
.footer b { color: #1F7A4D; }
.code { margin-top: 6px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 10px; color: #9AA796; }
.error-card { text-align: center; }
.error-emoji { font-size: 46px; }
/* Kartu identitas — ID-1 (ISO/IEC 7810) 85,60 × 53,98 mm, rasio 1,586 */
.id-card { max-width: 760px; aspect-ratio: 85.6 / 53.98; border-radius: 18px; border-width: 2px; }
.id-card .topbar { height: 6px; }
.id-card .inner { height: 100%; padding: 10px 14px 8px; display: flex; flex-direction: column; }
.id-card .wordmark { font-size: 11px; letter-spacing: .3em; }
.id-card .tagline { display: none; }
.id-head { display: flex; align-items: center; gap: 12px; text-align: left; margin-top: 16px; }
.id-avatar-fallback { width: 62px; height: 62px; border-radius: 50%; display: flex;
  align-items: center; justify-content: center; font-size: 24px; font-weight: 800;
  color: #FFFDF7; background: #0C2F21; border: 2px solid #F0B848; flex: none; }
.id-name { font-size: 19px; font-weight: 800; color: #0C2F21; line-height: 1.2; }
.id-sub { font-size: 11px; color: #6B7A6D; margin-top: 3px; }
.id-code { margin-top: 14px; padding: 10px 12px; border-radius: 12px;
  background: #F4F7F1; border: 1px dashed #C9D6C6; font-family: ui-monospace, monospace;
  font-size: 14px; letter-spacing: .06em; color: #0C2F21; }
.id-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 12px; text-align: left; }
.id-kv { background: #FAFBF6; border: 1px solid #E4E8DE; border-radius: 10px; padding: 9px 10px; min-width: 0; }
.id-kv-label { font-size: 8.5px; letter-spacing: .14em; text-transform: uppercase; color: #6B7A6D; font-weight: 800; }
.id-kv-value { font-size: 12.5px; font-weight: 800; color: #0C2F21; margin-top: 3px; word-break: break-word; }
.id-note { margin-top: 12px; font-size: 10.5px; color: #6B7A6D; line-height: 1.5; }
.id-qr { display: block; width: 120px; height: 120px; object-fit: contain; background: #fff;
  border: 1px solid #E4E8DE; border-radius: 10px; padding: 5px; }
.id-layout { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(0, 1fr) auto;
  gap: 14px; margin-top: 6px; text-align: left; }
.id-main { display: flex; flex-direction: column; min-width: 0; min-height: 0; }
.id-side { display: flex; align-items: center; justify-content: center; }
.id-card .chip { margin-top: 0; font-size: 9px; padding: 3px 10px; }
.id-card .id-head { margin-top: 7px; gap: 9px; }
.id-card .id-avatar-fallback { width: 42px; height: 42px; font-size: 15px; }
.id-card .id-name { font-size: 16px; }
.id-card .id-sub { font-size: 9px; margin-top: 1px; }
.id-card .id-code { margin-top: 7px; padding: 5px 8px; font-size: 12px; }
.id-card .id-grid { gap: 5px; margin-top: 7px; }
.id-card .id-kv { padding: 5px 7px; }
.id-card .id-kv-label { font-size: 7.5px; }
.id-card .id-kv-value { font-size: 11px; margin-top: 1px; }
.id-card .id-note { margin-top: 6px; font-size: 9px; }
/* Kartu fisik: hijau tua + foil emas, motif guilloché */
.id-card {
  border-color: #F0B848; color: #FFFDF7;
  background:
    radial-gradient(circle at 84% 48%, rgba(240,184,72,.11) 0 1px, transparent 1px) 0 0 / 15px 15px,
    repeating-linear-gradient(135deg, rgba(255,255,255,.035) 0 1px, transparent 1px 16px),
    linear-gradient(135deg, #0A2B1D 0%, #0C2F21 48%, #155B3B 100%);
}
.id-card .topbar { background: linear-gradient(90deg, #F0B848, #FFF3CF, #F0B848); }
.id-card .wordmark { color: #F0B848; }
.id-card .wordmark b { color: #FFFDF7; }
.id-card .chip { background: rgba(240,184,72,.16); border-color: rgba(240,184,72,.55); color: #F0B848; }
.id-card .id-name { color: #FFFDF7; }
.id-card .id-sub { color: #BFE8C8; }
.id-card .id-code { background: rgba(255,255,255,.08); border: 1px solid rgba(240,184,72,.5); color: #F0B848; }
.id-card .id-kv { background: rgba(255,255,255,.07); border-color: rgba(240,184,72,.35); }
.id-card .id-kv-label { color: #F0B848; }
.id-card .id-kv-value { color: #FFFDF7; }
.id-card .id-note { color: #D8E5DB; }
.id-card .id-qr { border-color: #F0B848; }
.id-card .footer { border-top-color: rgba(240,184,72,.35); color: #D8E5DB; }
/* Kartu diri pen-scan di halaman QR produk/aktivitas */
.self-card-section { margin-top: 22px; padding-top: 18px; border-top: 1px dashed rgba(240,184,72,.45); text-align: center; }
.self-title { font-size: 15px; color: #FFFDF7; }
.self-note { margin-top: 4px; font-size: 10px; color: #D8E5DB; }
.self-card-section .id-card { width: 100%; max-width: 100%; margin: 14px auto 0; box-shadow: 0 12px 30px rgba(0,0,0,.25); }
.self-card-section .id-card .id-qr { width: 88px; height: 88px; }
.self-card-section .id-card .id-avatar-fallback { width: 32px; height: 32px; font-size: 12px; }
.self-card-section .id-card .id-name { font-size: 13px; }
.self-card-section .id-card .id-kv { padding: 4px 6px; }
.self-card-section .id-card .id-kv-value { font-size: 9.5px; }
/* Galeri, blok konten, info tertaut & transaksi pemilik */
.extra-sections { margin-top: 18px; text-align: left; }
.section-title { font-size: 12px; font-weight: 800; letter-spacing: .12em;
  text-transform: uppercase; color: #1F7A4D; margin: 14px 0 8px; }
.gallery { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.gallery figure { margin: 0; min-width: 0; }
.gallery img { display: block; width: 100%; aspect-ratio: 1 / 1; object-fit: cover;
  border-radius: 10px; border: 1px solid #E4E8DE; background: #fff; }
.gallery figcaption { margin-top: 3px; font-size: 9px; line-height: 1.3; color: #6B7A6D;
  word-break: break-word; }
.block-text { margin-top: 8px; font-size: 13px; line-height: 1.6; color: #3C4A3F; }
.block-image { display: block; max-width: 100%; margin: 10px auto; border-radius: 12px;
  border: 1px solid #E4E8DE; }
.spec-table { width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 12px; }
.spec-table th, .spec-table td { padding: 6px 8px; border-bottom: 1px solid #E4E8DE;
  text-align: left; vertical-align: top; word-break: break-word; }
.spec-table th { width: 38%; color: #6B7A6D; font-weight: 700; }
.linked-info { margin-top: 14px; padding: 10px 12px; border-radius: 12px;
  background: #F4F7F1; border: 1px solid #D5DDD2; font-size: 11px; color: #3C4A3F; }
.linked-info b { color: #0C2F21; }
.tx-section { margin-top: 18px; padding-top: 14px; border-top: 1px dashed #C9D6C6; }
.tx-row { display: flex; justify-content: space-between; gap: 10px; padding: 7px 0;
  border-bottom: 1px solid #E4E8DE; font-size: 11.5px; }
.tx-row:last-child { border-bottom: 0; }
.tx-name { font-weight: 700; color: #0C2F21; word-break: break-word; }
.tx-meta { font-size: 9.5px; color: #6B7A6D; margin-top: 2px; }
.tx-amount { white-space: nowrap; font-weight: 800; color: #1F7A4D; }
.tx-badge { display: inline-block; margin-left: 6px; padding: 1px 6px; border-radius: 999px;
  background: #EAF1EA; font-size: 8.5px; letter-spacing: .08em; color: #0C2F21; }
.id-card .extra-sections { margin-top: 8px; }
.id-card .section-title { color: #F0B848; font-size: 9px; margin: 7px 0 4px; }
.id-card .gallery, .id-card .spec-table, .id-card .tx-section { font-size: 10px; }
.id-card .linked-info { background: rgba(255,255,255,.08); border-color: rgba(240,184,72,.35);
  color: #FFFDF7; }
.id-card .linked-info b { color: #F0B848; }
.id-card .tx-name { color: #FFFDF7; }
.id-card .tx-amount { color: #F0B848; }
.id-card .tx-row { border-bottom-color: rgba(240,184,72,.25); }
"""

_KIND_LABEL = {
    'product': 'PRODUK NAMLAH',
    'activity': 'AKTIVITAS NAMLAH',
    'custom': 'NAMLAH',
    'identity': 'KARTU ANGGOTA NAMLAH',
    'identity_role': 'ROLE ID NAMLAH',
}


def _page(title, body_html, status=200, description='', card_class='card'):
    doc = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · Namlah</title>
<meta name="robots" content="noindex, nofollow, noarchive, nosnippet">
<style>{_CSS}</style>
</head>
<body>
<main class="{card_class}">
<div class="topbar"></div>
<div class="inner">
<div class="wordmark">N A M <b>L A H</b></div>
<div class="tagline">Produk lokal resmi PT Lokal Karya Bakti</div>
{body_html}
</div>
</main>
</body>
</html>"""
    return request.make_response(doc, headers=[
        ('Content-Type', 'text/html; charset=utf-8'),
        ('Cache-Control', 'private, no-store, max-age=0, must-revalidate'),
        ('Vary', 'Cookie'),
        ('X-Robots-Tag', 'noindex, nofollow, noarchive, nosnippet'),
        ('Referrer-Policy', 'no-referrer'),
        ('X-Content-Type-Options', 'nosniff'),
        ('Content-Security-Policy', "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'"),
    ], status=status)


def _format_rupiah(amount):
    try:
        value = int(round(float(amount or 0)))
    except (TypeError, ValueError):
        return ''
    return 'Rp ' + format(value, ',').replace(',', '.')


def _find_qr(code):
    env = request.env(user=2, su=True)
    return env['x_namlah.qr'].sudo().search([('x_code', '=', code)], limit=1)


def _owner_of(rec):
    """Pemilik QR = sumber transaksi (bukan pemindai)."""
    partner = field(rec, 'x_owner_partner_id', False) or field(rec, 'x_partner_id', False)
    semut_id = (field(rec, 'x_owner_semut_id', '') or field(rec, 'x_semut_id', '') or '').strip()
    if not semut_id and partner:
        semut_id = (field(partner, 'x_namlah_semut_id', '') or '').strip()
    return partner, semut_id


def _tx_limit(rec):
    try:
        return min(max(int(field(rec, 'x_transaction_limit', 5) or 5), 1), 20)
    except (TypeError, ValueError):
        return 5


def _render_gallery(rec):
    rows = list(field(rec, 'x_image_ids', False) or [])
    if not rows:
        return ''
    rows.sort(key=lambda img: int(field(img, 'x_sequence', 0) or 0))
    figures = []
    for img in rows[:8]:
        caption = (field(img, 'x_caption', '') or '').strip()
        cover = ' ★' if field(img, 'x_is_cover', False) else ''
        src = f'/q/{html.escape(rec.x_code)}/image?imageId={img.id}'
        figures.append(
            '<figure><a href="' + src + '" target="_blank" rel="noopener noreferrer">'
            f'<img src="{src}" alt="{html.escape((caption or "Foto QR") + cover, quote=True)}">'
            '</a>'
            + (f'<figcaption>{html.escape(caption + cover)}</figcaption>' if caption or cover else '')
            + '</figure>')
    return ('<section class="extra-sections"><div class="section-title">Galeri</div>'
            '<div class="gallery">' + ''.join(figures) + '</div></section>')


def _render_blocks(rec, tier):
    blocks = landing_blocks(field(rec, 'x_landing_blocks', False))
    parts = []
    for block in blocks:
        btype = (block.get('type') or '').strip().lower()
        if btype == 'text':
            title = (block.get('title') or '').strip()
            text = (block.get('text') or '').strip()
            if title:
                parts.append(f'<div class="section-title">{html.escape(title)}</div>')
            if text:
                parts.append(f'<p class="block-text">{nl2br(html.escape(text))}</p>')
        elif btype == 'image':
            caption = (block.get('caption') or '').strip()
            image_id = block.get('imageId')
            url = (block.get('url') or '').strip()
            src = ''
            if str(image_id or '').isdigit() and int(image_id):
                src = f'/q/{html.escape(rec.x_code)}/image?imageId={int(image_id)}'
            elif url.startswith('http://') or url.startswith('https://'):
                src = url
            if src:
                parts.append(
                    f'<img class="block-image" src="{html.escape(src, quote=True)}" '
                    f'alt="{html.escape(caption or "Foto", quote=True)}">')
                if caption:
                    parts.append(f'<div class="tx-meta">{html.escape(caption)}</div>')
        elif btype == 'spec':
            rows = block.get('items') or []
            if isinstance(rows, dict):
                rows = [{'name': key, 'value': val} for key, val in rows.items()]
            if not isinstance(rows, list) or not rows:
                continue
            cells = []
            for row in rows[:20]:
                if not isinstance(row, dict):
                    continue
                name = (row.get('name') or '').strip()
                value = (row.get('value') or '').strip()
                if name or value:
                    cells.append('<tr><th>' + html.escape(name or '—') + '</th><td>'
                                 + html.escape(value or '—') + '</td></tr>')
            if cells:
                title = (block.get('title') or '').strip()
                if title:
                    parts.append(f'<div class="section-title">{html.escape(title)}</div>')
                parts.append('<table class="spec-table">' + ''.join(cells) + '</table>')
        elif btype == 'transaction':
            # Dirender sekali oleh `_extra_sections` (butuh x_show_transactions
            # DAN tier berhak). Tier rendah tidak menerima field ini sama sekali.
            continue
    if not parts:
        return ''
    return '<section class="extra-sections">' + ''.join(parts) + '</section>'


def _render_linked(rec):
    product = field(rec, 'x_product_id', False)
    task = field(rec, 'x_task_id', False)
    identity_type = field(rec, 'x_identity_type', '') or ''
    identity_key = (field(rec, 'x_identity_key', '') or '').strip()
    rows = []
    if product:
        rows.append(('Produk', product.name or ''))
        barcode = (field(product, 'default_code', '') or field(product, 'barcode', '') or '').strip()
        if barcode:
            rows.append(('Kode produk', barcode))
    if identity_type == 'serial' and identity_key:
        rows.append(('Serial', identity_key))
    if task:
        rows.append(('Aktivitas', task.name or ''))
    if not rows:
        return ''
    body = ''.join(
        f'<div>{html.escape(label)}: <b>{html.escape(str(value))}</b></div>'
        for label, value in rows if value)
    return ('<section class="linked-info"><div class="section-title">Informasi Tertaut</div>'
            + body + '</section>')


def _transactions_html(rec, tier):
    # QR role tidak pernah menampilkan transaksi pribadi (ADR-002 D7).
    if is_role_qr(rec) or not can_view_transactions(tier):
        return ''
    partner, semut_id = _owner_of(rec)
    items = owner_transactions(partner, semut_id, _tx_limit(rec))
    parts = ['<section class="tx-section"><div class="section-title">Transaksi Terakhir</div>'
             f'<div class="tx-badge">{html.escape(tier.upper())}</div>']
    if not items:
        parts.append('<p class="block-text">Belum ada transaksi untuk pemilik QR ini.</p>')
    for order in items:
        lines = order.get('lines') or []
        preview = ', '.join(
            f"{line['name']} × {line['qty']:g}" for line in lines[:2] if line.get('name'))
        meta = ' · '.join(filter(None, [order.get('date') or '', preview]))
        parts.append(
            '<div class="tx-row"><div><div class="tx-name">'
            + html.escape(order.get('name') or '—') + '</div>'
            + (f'<div class="tx-meta">{html.escape(meta)}</div>' if meta else '')
            + '</div><div class="tx-amount">' + html.escape(rupiah_text(order.get('amountTotal')))
            + '</div></div>')
    parts.append('</section>')
    return ''.join(parts)


def _extra_sections(rec, tier):
    sections = [_render_gallery(rec), _render_linked(rec), _render_blocks(rec, tier)]
    if (not is_role_qr(rec) and field(rec, 'x_show_transactions', False)
            and can_view_transactions(tier)):
        sections.append(_transactions_html(rec, tier))
    return ''.join(part for part in sections if part)


class NamlahQrLanding(http.Controller):

    @http.route('/q/<string:code>', type='http', auth='public', methods=['GET'], csrf=False)
    def landing(self, code, **_):
        safe_code = (code or '').strip().lower()
        if not _CODE_RE.match(safe_code):
            return _page('QR tidak valid',
                         '<div class="error-card"><div class="error-emoji">🐜</div>'
                         '<h1>QR tidak valid</h1>'
                         '<p class="body">Kode pada tautan ini tidak dikenali. Periksa kembali stiker QR-nya.</p>'
                         '</div>', status=404)
        rec = _find_qr(safe_code)
        if rec and field(rec, 'x_status', '') == 'revoked':
            # Revoke permanen: semua jenis QR, bukan hanya kartu identitas.
            return _page('QR dicabut',
                         '<div class="error-card"><div class="error-emoji">🐜</div>'
                         '<h1>QR dicabut</h1>'
                         '<p class="body">QR ini sudah dicabut permanen dan tidak berlaku lagi. '
                         'Hubungi Admin Namlah untuk informasi lebih lanjut.</p>'
                         '</div>', status=410)
        if rec and rec.x_status == 'active':
            # Catat scan (metrik sederhana); gagal menulis tidak boleh menggagalkan halaman.
            try:
                rec.sudo().write({
                    'x_scan_count': (rec.x_scan_count or 0) + 1,
                    'x_last_scan': fields_now(),
                })
            except Exception:
                _logger.warning('Gagal mencatat scan QR %s', safe_code, exc_info=True)
            if is_role_qr(rec):
                return self._render_role(rec)
            if rec.x_kind == 'identity':
                return self._render_identity(rec)
            return self._render_active(rec)
        if rec:
            return _page('QR belum aktif',
                         '<div class="error-card"><div class="error-emoji">🐜</div>'
                         '<h1>QR belum aktif</h1>'
                         '<p class="body">QR ini masih <b>draft</b>. Admin Namlah akan mengaktifkannya setelah data lengkap.</p>'
                         '</div>', status=410)
        return _page('QR tidak ditemukan',
                     '<div class="error-card"><div class="error-emoji">🐜</div>'
                     '<h1>QR tidak ditemukan</h1>'
                     '<p class="body">QR ini tidak terdaftar (mungkin sudah dihapus). '
                     'Hubungi Admin Namlah bila Anda merasa ini kekeliruan.</p>'
                     '</div>', status=404)

    def _identity_parts(self, rec, tier, compact=False):
        """Bagian dalam kartu identitas — landing kartu & kartu diri pen-scan.

        Layout ID-1 landscape: data identitas di kiri, QR di kanan. `compact`
        dipakai kartu diri di halaman produk yang lebarnya lebih sempit: hanya
        field inti (sesuai kartu di menu Akun).
        """
        data = identity_payload(request.env, rec, tier)

        tier_label = {
            'public': 'MODE TAMU',
            'other_colony': 'KOLONI LAIN',
            'same_colony': 'SEMUT KOLONI SAMA',
            'ops': 'VERIFIKASI OPERASIONAL',
            'owner': 'KARTU SAYA',
            'admin': 'ADMIN INSTITUTE',
        }.get(tier, 'NAMLAH')
        status_text = 'ANGGOTA AKTIF' if data['memberActive'] else 'STATUS TIDAK AKTIF'
        display_name = (data.get('namaSapaan') or '').strip() or 'Kartu Anggota Namlah'
        initials = ''.join(p[0] for p in display_name.split()[:2] if p).upper() or 'SM'
        shown_id = data['semutIdMasked'] if tier in ('public', 'other_colony') else data['semutId']

        def kv(label, value):
            return (f'<div class="id-kv"><div class="id-kv-label">{html.escape(label)}</div>'
                    f'<div class="id-kv-value">{html.escape(str(value or "—"))}</div></div>')

        main = [
            f'<span class="chip">{html.escape(tier_label)}</span>',
            '<div class="id-head">'
            f'<div class="id-avatar-fallback">{html.escape(initials)}</div>'
            '<div>'
            f'<div class="id-name">{html.escape(display_name)}</div>'
            f'<div class="id-sub">{html.escape(status_text)}</div>'
            '</div></div>',
            f'<div class="id-code">{html.escape(shown_id)}</div>',
        ]
        if tier in ('public', 'other_colony'):
            main.append('<div class="id-grid">'
                        + kv('Peran', data['roleLabel'])
                        + kv('Status anggota', status_text)
                        + '</div>')
            main.append(
                '<p class="id-note">Data dibatasi untuk tamu / koloni lain. '
                'Masuk dengan akun Namlah untuk melihat identitas lengkap sesuai hak akses.</p>')
        else:
            rows = [
                kv('Peran', data['roleLabel']),
                kv('Koloni', data.get('koloniCode') or '—'),
            ]
            subscription = data.get('subscription') or {}
            if subscription:
                rows.append(kv('Langganan', subscription.get('label') or '—'))
            if tier in ('owner', 'ops', 'admin'):
                wallet = data.get('wallet') or {}
                rows.append(kv('Saldo e-Wallet', wallet.get('balanceDisplay') or 'Rp 0'))
                if not compact:
                    rows.append(kv('WhatsApp', data.get('phone') or '—'))
                    rows.append(kv('Email', data.get('email') or '—'))
                    rows.append(kv('Alamat', data.get('address') or '—'))
            main.append('<div class="id-grid">' + ''.join(rows) + '</div>')
        side = ''
        if rec.x_code and qrcode is not None:
            side = (
                '<div class="id-side">'
                f'<img class="id-qr" src="/q/{html.escape(rec.x_code)}/image" '
                f'alt="QR kartu {html.escape(shown_id)}">'
                '</div>'
            )
        return ['<div class="id-layout"><div class="id-main">'
                + '\n'.join(main) + '</div>' + side + '</div>'], data

    def _render_role(self, rec):
        """Landing QR role (ADR-002 D7): hanya role, koloni, status & berlaku.

        Membership tidak aktif tetap merender halaman dengan pemberitahuan,
        namun tier dan data tidak pernah dinaikkan. Tidak ada Semut-ID,
        nama, kontak, saldo, atau transaksi di sini.
        """
        actor = get_actor()
        tier = access_tier(actor, rec)
        data = identity_payload(request.env, rec, tier)
        granted = bool(data.get('accessActive'))
        role_name = (data.get('roleCode') or 'ROLE').upper()
        role_text = role_label(data.get('roleCode'), role_name.title())
        koloni = (data.get('koloniCode') or '—').upper()
        status_text = 'AKSES AKTIF' if granted else 'AKSES TIDAK AKTIF'
        tier_label = ('ROLE ID · ' + tier.upper()) if granted else 'ROLE ID · TIDAK AKTIF'
        identity_key = data.get('identityKey') or ''

        def kv(label, value):
            return (f'<div class="id-kv"><div class="id-kv-label">{html.escape(label)}</div>'
                    f'<div class="id-kv-value">{html.escape(str(value or "—"))}</div></div>')

        initials = ''.join(part[0] for part in role_name.split('_')[:2] if part) or 'R'
        main = [
            f'<span class="chip">{html.escape(tier_label)}</span>',
            '<div class="id-head">'
            f'<div class="id-avatar-fallback">{html.escape(initials)}</div>'
            '<div>'
            f'<div class="id-name">{html.escape(role_text)}</div>'
            f'<div class="id-sub">{html.escape(status_text)}</div>'
            '</div></div>',
            f'<div class="id-code">{html.escape(identity_key)}</div>',
            '<div class="id-grid">'
            + kv('Role', role_text)
            + kv('Koloni', koloni)
            + kv('Status keanggotaan', data.get('membershipStatus') or '—')
            + kv('Berlaku s.d.', data.get('validUntil') or '—')
            + '</div>',
        ]
        if granted:
            if data.get('detailAccess'):
                main.append('<p class="id-note">Detail akses hanya untuk pemilik, '
                            'Ratu/admin koloni yang sama, dan Admin Institute.</p>')
        else:
            main.append('<p class="id-note">'
                        + html.escape(data.get('accessMessage') or 'Akses role tidak aktif.')
                        + ' Hubungi Ratu/admin koloni atau Admin Namlah untuk memperbarui keanggotaan.</p>')
        side = ''
        if rec.x_code and qrcode is not None:
            side = (
                '<div class="id-side">'
                f'<img class="id-qr" src="/q/{html.escape(rec.x_code)}/image" '
                f'alt="QR role {html.escape(role_name)}">'
                '</div>'
            )
        parts = ['<div class="id-layout"><div class="id-main">'
                 + '\n'.join(main) + '</div>' + side + '</div>']
        return _page('Role ID Namlah', '\n'.join(parts), status=200,
                     card_class='card id-card')

    def _render_identity(self, rec):
        actor = get_actor()
        tier = access_tier(actor, rec)
        parts, _data = self._identity_parts(rec, tier)
        extra = _extra_sections(rec, tier)
        if extra:
            parts.append(extra)
        return _page('Kartu Anggota Namlah', '\n'.join(parts), status=200,
                     card_class='card id-card')

    def _self_card_html(self):
        """Kartu penuh milik pen-scan — hanya untuk sesi Namlah yang sudah punya Semut-ID."""
        actor = get_actor()
        if not actor:
            return ''
        rec = ensure_identity(request.env, actor)
        if not rec or rec.x_status != 'active':
            return ''
        parts, _data = self._identity_parts(rec, 'owner', compact=True)
        return (
            '<section class="self-card-section">'
            '<h2 class="self-title">Kartu anggota Anda</h2>'
            '<p class="self-note">Ditampilkan karena Anda masuk dengan akun Namlah.</p>'
            '<div class="card id-card"><div class="topbar"></div><div class="inner">'
            + '\n'.join(parts) +
            '</div></div></section>'
        )

    def _render_active(self, rec):
        actor = get_actor()
        tier = access_tier(actor, rec)
        product = rec.x_product_id
        task = rec.x_task_id
        title = (rec.x_title or '').strip() or (product.name if product else '') or (task.name if task else '') or rec.x_name
        description = (rec.x_body or '').strip()
        if not description and product:
            description = _strip_html(product.description_sale or '').strip()
        kind_label = _KIND_LABEL.get(rec.x_kind, 'NAMLAH')

        parts = [f'<span class="chip">{html.escape(kind_label)}</span>',
                 f'<h1>{html.escape(title)}</h1>']

        if product and float(product.list_price or 0) > 0:
            parts.append(f'<div class="price">{html.escape(_format_rupiah(product.list_price))}</div>')

        if rec.x_image or (product and product.image_1920) or field(rec, 'x_image_ids', False):
            parts.append(f'<img class="qr-img" src="/q/{html.escape(rec.x_code)}/image" alt="{html.escape(title)}">')

        if description:
            parts.append(f'<p class="body">{nl2br(html.escape(description))}</p>')

        cta_label = (rec.x_cta_label or '').strip()
        cta_url = (rec.x_cta_url or '').strip()
        if cta_label and (cta_url.startswith('http://') or cta_url.startswith('https://')):
            parts.append(f'<a class="cta" href="{html.escape(cta_url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(cta_label)}</a>')

        extra = _extra_sections(rec, tier)
        if extra:
            parts.append(extra)

        parts.append(
            '<div class="footer"><b>Namlah</b> · Sarang Semut · <b>namlah.lokal.or.id</b>'
            f'<div class="code">{html.escape(rec.x_code)}</div></div>'
        )
        body_html = '\n'.join(parts) + '\n' + self._self_card_html()
        return _page(title, body_html, status=200, description=description)

    @http.route('/q/<string:code>/image', type='http', auth='public', methods=['GET'], csrf=False)
    def landing_image(self, code, **_):
        safe_code = (code or '').strip().lower()
        if not _CODE_RE.match(safe_code):
            return request.make_response(b'', status=404)
        rec = _find_qr(safe_code)
        if not rec or field(rec, 'x_status', '') != 'active':
            return request.make_response(b'', status=404)
        payload = rec.x_image
        raw_image_id = request.params.get('imageId') or request.params.get('image_id')
        if raw_image_id:
            # Galeri: imageId harus milik QR ini, kalau tidak → 404.
            try:
                image_id = int(raw_image_id)
            except (TypeError, ValueError):
                return request.make_response(b'', status=404)
            try:
                image = request.env['x_namlah.qr.image'].sudo().search([
                    ('id', '=', image_id),
                    ('x_qr_id', '=', rec.id),
                ], limit=1)
            except KeyError:
                image = False
            if not image or not field(image, 'x_image', False):
                return request.make_response(b'', status=404)
            payload = image.x_image
        if not payload and rec.x_product_id and rec.x_product_id.image_1920:
            payload = rec.x_product_id.image_1920
        if not payload and (rec.x_kind == 'identity' or is_role_qr(rec)) and qrcode is not None:
            # Kartu identitas/role tidak punya x_image — hasilkan dari URL kanonik.
            try:
                url = request.httprequest.host_url.rstrip('/') + f'/q/{rec.x_code}'
                buffer = io.BytesIO()
                qrcode.make(url).save(buffer, format='PNG')
                payload = base64.b64encode(buffer.getvalue())
            except Exception:
                _logger.warning('Gagal membuat QR identitas %s', rec.x_code, exc_info=True)
        if not payload:
            return request.make_response(b'', status=404)
        try:
            data = base64.b64decode(payload)
        except Exception:
            return request.make_response(b'', status=404)
        cache = ('no-store' if rec.x_kind == 'identity' or is_role_qr(rec)
                 else 'public, max-age=86400')
        return request.make_response(data, headers=[
            ('Content-Type', 'image/png' if data[:8].startswith(b'\x89PNG') else 'image/jpeg'),
            ('Cache-Control', cache),
        ])


def fields_now():
    from odoo import fields
    return fields.Datetime.now()


def nl2br(escaped_text):
    return escaped_text.replace('\n', '<br>\n')


def _strip_html(raw):
    text = re.sub(r'<\s*br\s*/?\s*>', '\n', raw or '')
    text = re.sub(r'</\s*p\s*>', '\n', text)
    text = re.sub(r'<[^>]+>', '', text)
    return html.unescape(text)
