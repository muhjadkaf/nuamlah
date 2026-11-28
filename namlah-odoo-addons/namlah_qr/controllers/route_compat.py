"""Kompatibilitas dekorator rute untuk modul `namlah_qr`.

Source tetap mendeklarasikan `peran=[...]` dan `scope=[...]` sesuai kontrak
deny-by-default. Instalasi lama `namlah_api` belum menerima argumen `scope`,
jadi dekorator dipanggil ulang tanpa argumen tersebut bila memang ditolak.
Semua handler tetap melakukan pemeriksaan peran/aksesnya sendiri, sehingga
jalur fallback tidak melemahkan otorisasi.
"""
from odoo.addons.namlah_api.controllers._decorators import (
    namlah_route as _upstream_namlah_route,
)


def namlah_route(rule, **kwargs):
    """Dekorasi rute API dengan dukungan `scope` pada dua generasi `namlah_api`."""
    try:
        return _upstream_namlah_route(rule, **kwargs)
    except TypeError as exc:
        message = str(exc)
        if 'scope' not in message:
            raise
        fallback = {key: value for key, value in kwargs.items() if key != 'scope'}
        return _upstream_namlah_route(rule, **fallback)
