from . import forum_helpers
from . import helpers
from . import recovery
from . import authenticator
from . import auth
from . import auth2
from . import admin
from . import beranda_notifications
from . import cashier
from . import customer
from . import catalog
from . import checkout
from . import colonies
from . import activity_templates
from . import activity_access
from . import dashboard
from . import driver
from . import health
from . import inbound_email
from . import koloni
from . import jastip
from . import kpi
from . import livekit
from . import kurasi
from . import messages
from . import misc
from . import order
from . import partner
from . import phototasks
from . import products
from . import roles
from . import semut
from . import snapshot
from . import social
from . import store
from . import task
from . import umkm
from . import transport_app
from . import transport_share
from . import task_map
from . import task_map_shared
from . import wallet


# ---------------------------------------------------------------------------
# Kontrak inventory saat runtime (opsional, fail-closed saat dinyalakan).
#
# Guard AST di CI sudah memeriksa sumber. Pemeriksaan ini menangkap situasi
# di mana addon dipasang dari source yang berbeda dengan baseline yang
# di-commit. Default NONAKTIF agar instalasi yang hanya menyalin folder addon
# (tanpa direktori `scripts/`) tetap dapat dimuat. Aktifkan via variabel
# `NAMLAH_API_INVENTORY_ENFORCE=1` atau opsi Odoo
# `--namlah_api_inventory_enforce` pada lingkungan test/produksi.
def _check_api_inventory_contract():
    import json
    import os
    from pathlib import Path

    from odoo.tools import config

    flag = os.environ.get('NAMLAH_API_INVENTORY_ENFORCE', '').strip().lower()
    enabled = flag in ('1', 'true', 'yes') or bool(config.get('namlah_api_inventory_enforce'))
    if not enabled:
        return

    from ._decorators import registered_api_routes

    inventory = Path(__file__).resolve().parents[3] / 'scripts' / 'api_route_inventory.json'
    if not inventory.is_file():
        raise RuntimeError(
            f'NAMLAH_API_INVENTORY_ENFORCE aktif tetapi baseline tidak ditemukan: {inventory}')
    baseline = json.loads(inventory.read_text(encoding='utf-8'))
    # Saat `namlah_api` di-import, controller addon lain belum tentu dimuat.
    # Kontrak runtime dibatasi pada route milik modul ini; addon lain diverifikasi
    # oleh guard AST/CI terhadap baseline yang sama.
    expected = {
        (item['path'], tuple(item.get('method') or ['GET']))
        for item in baseline['routes']
        if '/namlah_api/controllers/' in item.get('file', '')
    }
    actual = {
        (rule, tuple(methods) or ('GET',))
        for rule, methods, _roles, _scopes in registered_api_routes()
    }
    if actual != expected:
        missing = sorted(expected - actual)
        unexpected = sorted(actual - expected)
        raise RuntimeError(
            'Registry route /api/ tidak cocok dengan inventory: '
            f'hilang={missing[:5]} tambahan={unexpected[:5]} '
            f'(total {len(actual)} vs {len(expected)})')


_check_api_inventory_contract()
