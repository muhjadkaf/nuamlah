"""Aturan akses & data bersama untuk QR Namlah / Kartu Identitas Semut.

Dipakai oleh landing `/q/<kode>`, resolver `/api/qr/resolve`, API manajemen QR,
dan API identitas supaya **satu aturan tier** dipakai di semua tempat.

Prinsip:
- URL statis boleh di-scan siapa pun, tetapi jumlah data yang dikembalikan
  ditentukan oleh sesi + koloni actor di backend.
- Transaksi pemilik HANYA dikirim ke tier `ops|owner|admin`; helper
  `identity_payload()` default-nya `include_transactions=False` supaya tidak
  terjadi kebocoran karena pemanggil lupa menyebut izin.
- Setiap scan aplikasi dicatat di `x_namlah.qr.scan` (append-only), terpisah
  dari metrik publik `x_scan_count`.
"""
import hashlib
import json
import logging

from odoo import fields
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    has_active_role,
    is_admin,
    service_env,
)

from ..models.x_namlah_qr import (
    active_membership_for_partner,
    membership_role_access,
    role_payload,
)

_logger = logging.getLogger(__name__)

_VERIFIER_ROLES = ('kasir', 'agen', 'ratu', 'admin')
_TRANSACTION_TIERS = frozenset(('ops', 'owner', 'admin'))
_IDENTITY_TYPES = ('semut', 'product', 'serial', 'activity', 'custom', 'role')
# QR role tidak pernah mengirim field pribadi, berapapun tier pemindainya.
# Identitas lengkap tetap lewat /api/identity/card & /api/identity/scan/<code>.
_ROLE_PRIVATE_KEYS = frozenset((
    'semutId', 'ownerSemutId', 'partnerId', 'ownerPartnerId', 'nama',
    'namaSapaan', 'phone', 'email', 'address', 'avatar', 'subscription',
    'wallet', 'transactions',
))

_ROLE_LABELS = {
    'admin': 'Administrator',
    'ratu': 'Ratu Semut',
    'koperasi': 'Koperasi',
    'kasir': 'Kasir',
    'agen': 'Agen',
    'umkm': 'UMKM',
    'kurir': 'Kurir',
    'surveyor': 'Surveyor',
    'member': 'Semut Koloni',
    'ojek': 'Ojek',
    'becak': 'Becak',
    'taxi': 'Taxi',
    'angkot': 'Angkot',
    'buskota': 'Bus Kota',
    'kereta': 'Kereta',
    'shuttle': 'Shuttle',
    'antarkota': 'Bus Antar Kota',
}


# ------------------------------------------------------------------ helpers

def field(rec, name, default=None):
    """Baca field dengan aman bila model belum punya field tersebut."""
    if rec is None or name not in getattr(rec, '_fields', {}):
        return default
    return getattr(rec, name, default)


def is_role_qr(rec):
    """QR role = identityType `role` ATAU varian tampilan `identity_role`."""
    return (field(rec, 'x_identity_type', '') == 'role'
            or field(rec, 'x_kind', '') == 'identity_role')


def role_access(rec):
    """Gate akses role dari membership saat scan (allowed, reason)."""
    if not is_role_qr(rec):
        return True, 'active'
    return membership_role_access(field(rec, 'x_membership_id', False))


def is_semut_identity_qr(rec):
    """QR Semut-ID = identityType `semut` ATAU kind lama `identity`."""
    return (field(rec, 'x_identity_type', '') == 'semut'
            or field(rec, 'x_kind', '') == 'identity')


def semut_access(rec):
    """Gate Semut-ID saat scan: QR aktif saja tidak cukup (ADR-002 D3/§11.3)."""
    if not is_semut_identity_qr(rec):
        return True, 'active'
    membership = field(rec, 'x_membership_id', False)
    if not membership:
        env = getattr(rec, 'env', None) or service_env()
        partner = field(rec, 'x_partner_id', False) or field(rec, 'x_owner_partner_id', False)
        membership = active_membership_for_partner(
            env, partner, field(rec, 'x_semut_id', ''))
    return membership_role_access(membership)


def rupiah_text(value):
    try:
        number = int(round(float(value or 0)))
    except (TypeError, ValueError):
        number = 0
    sign = '-' if number < 0 else ''
    return f'{sign}Rp {abs(number):,}'.replace(',', '.')


def mask_semut(value):
    """SMT-BUDI-1234 -> SMT-BU••••1234 (tidak membocorkan identitas penuh)."""
    text = (value or '').strip()
    if len(text) <= 8:
        return text[:2] + ('•' * max(len(text) - 2, 0))
    return f'{text[:6]}{"•" * 4}{text[-4:]}'


def role_label(code, fallback='Semut Koloni'):
    return _ROLE_LABELS.get((code or '').strip().lower(), fallback)


def can_view_transactions(tier):
    """Satu sumber aturan: tier yang boleh melihat transaksi pemilik."""
    return tier in _TRANSACTION_TIERS


def _partner_phone(partner):
    """Telepon partner; `mobile` dibaca hanya bila field-nya memang ada (Odoo 20 tidak punya)."""
    mobile = partner.mobile if 'mobile' in partner._fields else ''
    return partner.phone or mobile or ''


# ------------------------------------------------------------------ lookup

def find_identity(env, code):
    """Cari QR identitas aktif berdasarkan kode URL."""
    clean = (code or '').strip().lower()
    if not clean:
        return env['x_namlah.qr'].sudo().browse()
    return env['x_namlah.qr'].sudo().search([
        ('x_kind', '=', 'identity'),
        ('x_code', '=', clean),
    ], limit=1)


def ensure_identity(env, actor):
    """Pastikan actor memiliki kartu identitas; return record (bisa kosong).

    ADR-002 D3: actor tanpa membership aktif tidak boleh mendapatkan QR
    Semut-ID aktif, walaupun field Semut-ID sudah terisi di partner.
    """
    empty = env['x_namlah.qr'].sudo().browse()
    if not actor:
        return empty
    partner = env['res.partner'].sudo().browse(actor['partnerId']).exists()
    if not partner:
        return empty
    membership = active_membership_for_partner(
        env, partner, field(partner, 'x_namlah_semut_id', ''))
    allowed, _reason = membership_role_access(membership)
    if not allowed:
        return empty
    return env['x_namlah.qr'].sudo()._ensure_identity_qr(partner)


def access_tier(actor, rec):
    """Tentukan tingkat keterbukaan data berdasarkan sesi + koloni.

    public       -> belum login
    other_colony -> login, tapi koloni berbeda
    same_colony  -> login, koloni sama (anggota biasa)
    ops          -> kasir/agen/ratu koloni pemilik kartu
    owner        -> pemilik kartu sendiri
    admin        -> Administrator Institute lintas koloni

    Scan HANYA menurunkan tier: bila membership Semut-ID tidak aktif lagi,
    tier diturunkan ke `public` (bukan menaikkan akses walau actor admin).
    """
    if is_semut_identity_qr(rec):
        allowed, _reason = semut_access(rec)
        if not allowed:
            return 'public'
    if not actor:
        return 'public'
    if is_admin(actor):
        return 'admin'
    # QR non-identitas memakai owner; kartu identitas memakai x_partner_id.
    # QR role sengaja TIDAK menyimpan partner/Semut-ID: pemilik dibaca dari
    # membership (tanpa pernah dikirim dalam payload peran).
    membership = field(rec, 'x_membership_id', False)
    if is_role_qr(rec):
        partner = field(membership, 'x_partner_id', False)
    else:
        partner = field(rec, 'x_partner_id', False) or field(rec, 'x_owner_partner_id', False)
    if partner and actor.get('partnerId') == partner.id:
        return 'owner'
    card_koloni = (partner.x_namlah_koloni_code or '').strip() if partner else ''
    if not card_koloni and membership:
        card_koloni = str(field(membership, 'x_koloni_code', '') or '').strip()
    actor_koloni = (actor.get('koloniCode') or '').strip()
    if card_koloni and actor_koloni and card_koloni == actor_koloni:
        if has_active_role(actor, _VERIFIER_ROLES):
            return 'ops'
        return 'same_colony'
    return 'other_colony'


def normalize_identity_key(env, value, identity_type=None):
    """Normalkan kunci entitas lewat method model; fallback aman saat deploy bertahap."""
    text = str(value or '').strip()
    if not text:
        return ''
    model = env['x_namlah.qr'].sudo()
    fn = getattr(model, 'normalize_identity_key', None)
    if callable(fn):
        try:
            return str(fn(text, identity_type) or '').strip()
        except Exception:
            _logger.warning('normalize_identity_key gagal untuk %s', identity_type, exc_info=True)
    # Implementasi model juga tersedia sebagai helper modul (lihat
    # models/x_namlah_qr.py). Pakai itu bila method model belum diekspos.
    try:
        from odoo.addons.namlah_qr.models.x_namlah_qr import normalize_identity_key as model_normalize
        return str(model_normalize(text, identity_type) or '').strip()
    except Exception:
        _logger.warning('normalize_identity_key (modul) gagal untuk %s', identity_type, exc_info=True)
    if identity_type == 'custom':
        return text
    return text.upper()


def qr_snapshot(rec):
    """Payload registry kanonik dari `x_namlah.qr.qr_snapshot()`.

    Fallback minimal hanya dipakai bila method model belum tersedia saat
    update bertahap; Controller tidak boleh menduplikasi logika snapshot.
    """
    fn = getattr(rec, 'qr_snapshot', None)
    if callable(fn):
        try:
            return dict(fn() or {})
        except Exception:
            _logger.warning('qr_snapshot gagal untuk QR %s', rec.id, exc_info=True)
    return _minimal_snapshot(rec)


def _minimal_snapshot(rec):
    code = field(rec, 'x_code', '') or ''
    try:
        host = request.httprequest.host_url.rstrip('/')
    except Exception:
        host = ''
    url = f'{host}/q/{code}' if host else f'/q/{code}'
    images = []
    for img in (field(rec, 'x_image_ids', False) or []):
        images.append({
            'id': img.id,
            'caption': field(img, 'x_caption', '') or '',
            'sequence': int(field(img, 'x_sequence', 0) or 0),
            'isCover': bool(field(img, 'x_is_cover', False)),
        })
    return {
        'id': rec.id,
        'code': code,
        'url': url,
        'name': field(rec, 'x_name', '') or '',
        'kind': field(rec, 'x_kind', 'custom') or 'custom',
        'identityType': field(rec, 'x_identity_type', '') or '',
        'identityKey': field(rec, 'x_identity_key', '') or '',
        'status': field(rec, 'x_status', 'draft') or 'draft',
        'title': field(rec, 'x_title', '') or '',
        'body': field(rec, 'x_body', '') or '',
        'ctaLabel': field(rec, 'x_cta_label', '') or '',
        'ctaUrl': field(rec, 'x_cta_url', '') or '',
        'hasImage': bool(field(rec, 'x_image', False)),
        'productId': (field(rec, 'x_product_id', False) or False).id if field(rec, 'x_product_id', False) else 0,
        'productName': (field(rec, 'x_product_id', False).name if field(rec, 'x_product_id', False) else ''),
        'taskId': (field(rec, 'x_task_id', False) or False).id if field(rec, 'x_task_id', False) else 0,
        'partnerId': (field(rec, 'x_partner_id', False) or False).id if field(rec, 'x_partner_id', False) else 0,
        'semutId': field(rec, 'x_semut_id', '') or '',
        'ownerPartnerId': (field(rec, 'x_owner_partner_id', False) or False).id if field(rec, 'x_owner_partner_id', False) else 0,
        'ownerSemutId': field(rec, 'x_owner_semut_id', '') or '',
        'scanCount': int(field(rec, 'x_scan_count', 0) or 0),
        'lastScan': field(rec, 'x_last_scan', False).strftime('%Y-%m-%d %H:%M:%S') if field(rec, 'x_last_scan', False) else '',
        'showTransactions': bool(field(rec, 'x_show_transactions', False)),
        'transactionLimit': int(field(rec, 'x_transaction_limit', 5) or 5),
        'categoryId': (field(rec, 'x_category_id', False) or False).id if field(rec, 'x_category_id', False) else 0,
        'images': images,
        'landingBlocks': field(rec, 'x_landing_blocks', '') or '',
    }
    if is_role_qr(rec):
        minimal.update({
            'kind': 'identity_role',
            'semutId': '',
            'ownerSemutId': '',
            'partnerId': 0,
            'ownerPartnerId': 0,
        })
    return minimal


def landing_blocks(value):
    """Terima list/dict/string JSON dan kembalikan maksimal 20 blok."""
    if not value:
        return []
    data = value
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except (TypeError, ValueError):
            return []
    if isinstance(data, dict):
        data = data.get('blocks') or [data]
    if not isinstance(data, list):
        return []
    return [block for block in data if isinstance(block, dict)][:20]


# --------------------------------------------------------------- transaksi

def _coerce_partner(env, partner):
    if not partner:
        return False
    if not hasattr(partner, '_fields'):
        try:
            return env['res.partner'].sudo().browse(int(partner)).exists()
        except (TypeError, ValueError):
            return False
    return partner.sudo() if hasattr(partner, 'sudo') else partner


def _owner_order_domain(env, partner, semut_id):
    Sale = env['sale.order'].sudo()
    clauses = []
    clean_semut = (semut_id or '').strip()
    if clean_semut and 'x_namlah_semut_id' in Sale._fields:
        clauses.append(('x_namlah_semut_id', '=', clean_semut))
    if partner and 'partner_id' in Sale._fields:
        clauses.append(('partner_id', '=', partner.id))
    if not clauses:
        return [('id', '=', 0)]
    return ['|'] * (len(clauses) - 1) + clauses


def owner_transaction_count(partner, semut_id, env=None):
    """Jumlah SELURUH sale.order pemilik (sebelum dibatasi limit)."""
    env = env or service_env()
    try:
        Sale = env['sale.order'].sudo()
        return int(Sale.search_count(_owner_order_domain(env, _coerce_partner(env, partner), semut_id)))
    except Exception:
        _logger.warning('Gagal menghitung transaksi pemilik', exc_info=True)
        return 0


def owner_transactions(partner, semut_id, limit=5, env=None):
    """Ringkasan semua transaksi pemilik QR, terbaru dulu.

    Sumber: `sale.order` dengan `x_namlah_semut_id = Semut-ID pemilik`,
    fallback `partner_id`. Nominal `amount_total` dikirim penuh (keputusan
    owner 28 Nov 2026). Field yang tidak ada di instalasi dilewati.
    """
    env = env or service_env()
    try:
        limit = min(max(int(limit or 5), 1), 20)
    except (TypeError, ValueError):
        limit = 5
    try:
        Sale = env['sale.order'].sudo()
        domain = _owner_order_domain(env, _coerce_partner(env, partner), semut_id)
        order = 'date_order desc, id desc' if 'date_order' in Sale._fields else 'id desc'
        rows = Sale.search(domain, order=order, limit=limit)
    except Exception:
        _logger.warning('Gagal membaca transaksi pemilik', exc_info=True)
        return []

    def when(value):
        return value.strftime('%Y-%m-%d %H:%M:%S') if hasattr(value, 'strftime') else str(value or '')

    items = []
    for order in rows:
        lines = []
        for line in (order.order_line if 'order_line' in order._fields else []):
            product_name = ''
            if 'product_id' in line._fields and line.product_id:
                product_name = line.product_id.display_name or line.product_id.name or ''
            lines.append({
                'name': (line.name or product_name or '').strip(),
                'qty': float(line.product_uom_qty or 0) if 'product_uom_qty' in line._fields else 0.0,
                'price': float(line.price_unit or 0) if 'price_unit' in line._fields else 0.0,
            })
        items.append({
            'name': order.name or '',
            'date': when(field(order, 'date_order', False)),
            'amountTotal': float(field(order, 'amount_total', 0) or 0),
            'state': order.state or '',
            'lines': lines,
        })
    return items


# ------------------------------------------------------------------ audit

def _client_ip():
    try:
        http_request = request.httprequest
        headers = getattr(http_request, 'headers', {}) or {}
        forwarded = headers.get('X-Forwarded-For') or headers.get('x-forwarded-for') or ''
        return forwarded.split(',')[0].strip() or (getattr(http_request, 'remote_addr', '') or '')
    except Exception:
        return ''


def _ip_hash(env):
    ip = _client_ip()
    if not ip:
        return ''
    try:
        secret = env['ir.config_parameter'].sudo().get_str('database.secret', '') or ''
    except Exception:
        secret = ''
    return hashlib.sha256(f'{secret}|{ip}'.encode('utf-8')).hexdigest()[:32]


def log_scan(env, rec, actor, tier, source):
    """Audit scan append-only. Gagal menulis tidak boleh menggagalkan response."""
    if not rec:
        return None
    try:
        Model = env['x_namlah.qr.scan'].sudo()
    except KeyError:
        return None
    try:
        known = Model._fields
        vals = {}

        def put(name, value):
            if name in known:
                vals[name] = value

        put('x_qr_id', rec.id)
        put('x_at', fields.Datetime.now())
        put('x_actor_partner_id', (actor or {}).get('partnerId') or False)
        put('x_actor_semut_id', (actor or {}).get('semutId') or '')
        put('x_scanner_role', (actor or {}).get('roleCode') or '')
        put('x_tier', tier or '')
        put('x_source', source or '')
        put('x_ip_hash', _ip_hash(env))
        return Model.create(vals) if vals else None
    except Exception:
        _logger.warning('Gagal menulis log scan QR %s', rec.id, exc_info=True)
        return None


# ------------------------------------------------------------ payload kartu

def _wallet_payload(env, partner):
    empty = {'balance': 0.0, 'balanceDisplay': rupiah_text(0), 'cardCode': ''}
    program = env.ref('namlah_wallet.ewallet_program', raise_if_not_found=False)
    if not program:
        return empty
    card = env['loyalty.card'].sudo().search([
        ('program_id', '=', program.id),
        ('partner_id', '=', partner.id),
    ], limit=1)
    if not card:
        return empty
    return {
        'balance': card.points,
        'balanceDisplay': rupiah_text(card.points),
        'cardCode': card.code or '',
    }


def _subscription_payload(env, partner):
    """Status langganan dari addon Community `namlah_subscription`.

    Aman bila addon belum dipasang: kartu tetap tampil dengan label fallback.
    """
    try:
        model = env['x_namlah.subscription']
    except KeyError:
        return {
            'active': False, 'status': 'none',
            'label': 'Belum ada paket langganan',
        }
    row = model.sudo().current_for_partner(partner.id)
    if not row:
        # Tampilkan paket terakhir bila ada (expired/cancelled) agar konteks jelas.
        row = model.sudo().search([('x_partner_id', '=', partner.id)], limit=1)
    if not row:
        return {
            'active': False, 'status': 'none',
            'label': 'Tidak ada langganan aktif',
        }
    status = row.x_status or 'none'
    label = row.x_plan_name or 'Langganan Namlah'
    suffix = {
        'trial': ' (trial)',
        'past_due': ' (tunggakan)',
        'expired': ' (kedaluwarsa)',
        'cancelled': ' (dibatalkan)',
    }.get(status, '')
    return {
        'active': status in ('active', 'trial'),
        'status': status,
        'label': label + suffix,
        'planCode': row.x_plan_code or '',
        'endDate': row.x_end_date.isoformat() if row.x_end_date else '',
    }


def identity_payload(env, rec, tier, include_transactions=False, transaction_limit=5):
    """Bangun payload sesuai tier. Tidak pernah mengirim data penuh ke tier rendah.

    `transactions` hanya ditambahkan bila pemanggil **dan** tier mengizinkan.
    Default `include_transactions=False` mencegah kebocoran karena pemanggil
    lupa meminta izin secara eksplisit.
    """
    # QR role (ADR-002 D7): payload publik hanya role/koloni/status.
    # Tidak pernah memuat Semut-ID maupun data pribadi, berapapun tiernya.
    if is_role_qr(rec):
        payload = role_payload(rec, field(rec, 'x_membership_id', False), tier=tier)
        for private_key in _ROLE_PRIVATE_KEYS:
            payload.pop(private_key, None)
        return payload

    # Odoo 20: `sudo()` ada pada recordset, bukan Environment.
    env = env(su=True)
    partner = rec.x_partner_id.sudo() if rec.x_partner_id else rec.x_partner_id
    semut_id = (rec.x_semut_id or (partner.x_namlah_semut_id if partner else '') or '').strip()
    role = (partner.x_namlah_role_code or 'member').strip().lower() if partner else 'member'
    active = (rec.x_status == 'active' and bool(partner and partner.active)
              and semut_access(rec)[0])
    payload = {
        'kind': 'identity',
        'code': rec.x_code or '',
        'url': f'/q/{rec.x_code}',
        'status': rec.x_status,
        'tier': tier,
        # Semut-ID penuh HANYA untuk tier yang boleh melihat biodata.
        # Tamu / koloni lain tidak boleh menerimanya lewat API sekalipun.
        'semutId': semut_id if tier in ('same_colony', 'ops', 'owner', 'admin') else '',
        'semutIdMasked': mask_semut(semut_id),
        'roleCode': role,
        'roleLabel': role_label(role),
        'memberActive': active,
    }
    if not partner or tier in ('public', 'other_colony'):
        return payload

    payload.update({
        'nama': partner.name or '',
        'namaSapaan': partner.x_namlah_nama_sapaan or partner.name or '',
        'koloniCode': (partner.x_namlah_koloni_code or '').strip(),
        'avatar': bool(partner.image_1920),
    })
    if tier == 'same_colony':
        payload['subscription'] = _subscription_payload(env, partner)
        return payload

    # owner / ops / admin — data operasional lengkap.
    payload.update({
        'phone': _partner_phone(partner),
        'email': partner.email or '',
        'address': ' '.join(filter(None, [
            partner.street, partner.street2, partner.city, partner.zip or '',
        ])).strip(),
        'subscription': _subscription_payload(env, partner),
        'wallet': _wallet_payload(env, partner),
    })
    if include_transactions and can_view_transactions(tier):
        owner_partner = field(rec, 'x_owner_partner_id', False) or partner
        owner_semut = field(rec, 'x_owner_semut_id', '') or semut_id
        payload['transactions'] = owner_transactions(
            owner_partner, owner_semut, transaction_limit, env=env)
    return payload


def current_actor():
    return get_actor()
