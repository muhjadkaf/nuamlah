"""Status toko / jam buka-tutup Namlah (Odoo-only).

Endpoint publik read-only: dipakai app (namlah-customer) untuk memutuskan
mode offline UI -- TIDAK menolak transaksi. Pesanan yang masuk saat toko
tutup tetap diterima dan diantrekan di perangkat pembeli, lalu dikirim saat
toko buka / HP online. Penegakan keras tetap di sisi Ratu Pusat lewat
perubahan mode (always_closed) + kebijakan operasional.

Effective status (koloni > global company):
  mode koloni != 'auto'  -> mode koloni dipakai
  mode koloni == 'auto'  -> mode global bila global != 'auto', selain itu 'auto'
  mode 'maintenance'     -> tutup hanya di dalam jendela [start, end), selebihnya auto
  mode 'always_open'     -> selalu buka
  mode 'always_closed'   -> selalu tutup
  mode 'auto'            -> buka bila jam sekarang di dalam [open, close)
                            (open > close = lewat tengah malam, mis. 22 -> 6)
"""
import logging
from datetime import datetime, timedelta

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import json_ok

_logger = logging.getLogger(__name__)

GMT_JAKARTA_OFFSET_HOURS = 7  # WIB


def _effective(koloni, company):
    mode, note = 'auto', ''
    if koloni and (koloni.x_namlah_store_mode or 'auto') != 'auto':
        mode = koloni.x_namlah_store_mode
        note = koloni.x_namlah_store_note or ''
    elif (company.x_namlah_gl_store_mode or 'auto') != 'auto':
        mode = company.x_namlah_gl_store_mode
        note = company.x_namlah_gl_store_note or ''
    else:
        note = (koloni.x_namlah_store_note if koloni else False) or company.x_namlah_gl_store_note or ''

    # Sentinel: 0.0/0.0 pada koloni = belum di-set (kolom Float menyimpan 0,
    # bukan NULL) → pakai jam global. 0 untuk salah satu saja = valid (mis. buka tengah malam).
    koloni_unset = koloni and (koloni.x_namlah_open_hour or 0.0) == 0.0 and (koloni.x_namlah_close_hour or 0.0) == 0.0
    if koloni and not koloni_unset:
        open_hour = koloni.x_namlah_open_hour
        close_hour = koloni.x_namlah_close_hour
    else:
        open_hour = company.x_namlah_gl_open_hour if company.x_namlah_gl_open_hour is not False else 6.0
        close_hour = company.x_namlah_gl_close_hour if company.x_namlah_gl_close_hour is not False else 22.0

    maint_start = (koloni.x_namlah_maintenance_start if koloni else False) or company.x_namlah_gl_maintenance_start
    maint_end = (koloni.x_namlah_maintenance_end if koloni else False) or company.x_namlah_gl_maintenance_end

    return mode, open_hour, close_hour, maint_start, maint_end, note


def _in_window(now, start, end):
    if not start or not end:
        return False
    return start <= now < end


def _schedule_open(hour_float, open_hour, close_hour):
    if open_hour == close_hour:
        return True  # 24 jam
    if open_hour < close_hour:
        return open_hour <= hour_float < close_hour
    # lewat tengah malam (mis. 22:00 -> 06:00)
    return hour_float >= open_hour or hour_float < close_hour


class NamlahStoreStatus(http.Controller):

    @namlah_route('/api/store/status', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def store_status(self, koloni=None, **kwargs):
        env = request.env(user=2, su=True)
        company = env.company
        kol = None
        if koloni:
            kol = env['res.partner'].search([
                ('x_namlah_koloni_code', '=', koloni.strip()),
                ('x_namlah_is_koloni', '=', True),
            ], limit=1)

        now_utc = datetime.utcnow()  # Datetime Odoo = UTC naive
        now = now_utc + timedelta(hours=GMT_JAKARTA_OFFSET_HOURS)
        mode, open_hour, close_hour, maint_start, maint_end, note = _effective(kol, company)

        is_open, reason = True, 'Di jam buka'
        if mode == 'always_open':
            is_open, reason = True, 'Toko selalu buka (dipaksa pusat)'
        elif mode == 'always_closed':
            is_open, reason = False, note or 'Toko sedang tutup (tutup paksa oleh pusat)'
        elif mode == 'maintenance':
            if _in_window(now_utc, maint_start, maint_end):
                is_open, reason = False, note or 'Toko dalam maintenance terjadwal'
            else:
                is_open, reason = _schedule_open(now.hour + now.minute / 60.0, open_hour, close_hour), 'Jadwal jam buka'
                if not is_open:
                    reason = 'Di luar jam buka'
        else:
            is_open = _schedule_open(now.hour + now.minute / 60.0, open_hour, close_hour)
            reason = 'Di jam buka' if is_open else 'Di luar jam buka'

        return json_ok({
            'koloni': kol.x_namlah_koloni_code if kol else (koloni or ''),
            'koloniFound': bool(kol),
            'mode': mode,
            'isOpen': is_open,
            'reason': reason,
            'note': note or '',
            'openHour': open_hour,
            'closeHour': close_hour,
            'maintenanceStart': str(maint_start) if maint_start else None,
            'maintenanceEnd': str(maint_end) if maint_end else None,
            'serverTime': now.replace(microsecond=0).isoformat() + '+07:00',
        })
