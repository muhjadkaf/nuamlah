"""/jastip — halaman publik program Jastip Namlah (menu **Toko ▸ Jastip**).

Menampilkan: alur cara kerja, fee & batas order (dari konfigurasi),
syarat & ketentuan, dan daftar toko eksternal + status izin.
Pesan hanya lewat aplikasi LokalMart (COD).
"""
import logging

from odoo import http
from odoo.http import request

_logger = logging.getLogger(__name__)


class NamlahJastipWeb(http.Controller):

    @http.route('/jastip', type='http', auth='public', website=True, sitemap=True)
    def jastip_page(self, koloni='', chain='', q='', **kwargs):
        env = request.env(user=2, su=True)
        cfg = env['x_namlah.jastip.config'].get_config()
        stores = env['x_namlah.jastip.config'].list_stores(
            koloni=(koloni or '').strip(),
            chain=(chain or '').strip().lower(),
            q=(q or '').strip(),
        )
        active_count = len([s for s in stores if s['active']])
        usable_count = len([s for s in stores if s['usable']])

        def rupiah(value):
            try:
                return 'Rp ' + format(int(float(value or 0)), ',d').replace(',', '.')
            except (TypeError, ValueError):
                return 'Rp 0'

        return request.render('namlah_jastip.jastip_page', {
            'page_name': 'jastip',
            'q': q or '',
            'chain': chain or '',
            'koloni': koloni or '',
            'cfg': cfg,
            'fee_jastip': rupiah(cfg.fee_jastip),
            'fee_antar': rupiah(cfg.fee_antar),
            'max_order': rupiah(cfg.max_order_total),
            'transaction_model': {'cod': 'COD — bayar ke kurir',
                                  'prepaid': 'Prepaid — QRIS/Xendit',
                                  'both': 'COD atau QRIS/Xendit — dipilih saat order'}.get(cfg.transaction_model, cfg.transaction_model or '-'),
            'stores': stores,
            'active_count': active_count,
            'usable_count': usable_count,
            'terms': cfg.terms_text or '',
        })
