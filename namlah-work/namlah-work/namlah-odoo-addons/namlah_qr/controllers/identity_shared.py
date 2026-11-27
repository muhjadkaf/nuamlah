"""Aturan akses & data bersama untuk Kartu Identitas Semut.

Dipakai oleh landing `/q/<kode>` dan API `/api/identity/*` supaya satu aturan
 dipakai di dua tempat. Prinsipnya: URL statis boleh di-scan siapa pun, tetapi
 jumlah data yang dikembalikan ditentukan oleh sesi + koloni actor di backend.
"""
from odoo.addons.namlah_api.controllers.helpers import (
    get_actor,
    has_active_role,
    is_admin,
)

_VERIFIER_ROLES = ('kasir', 'agen', 'ratu', 'admin')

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


def _partner_phone(partner):
    """Telepon partner; `mobile` dibaca hanya bila field-nya memang ada (Odoo 20 tidak punya)."""
    mobile = partner.mobile if 'mobile' in partner._fields else ''
    return partner.phone or mobile or ''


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
    """Pastikan actor memiliki kartu identitas; return record (bisa kosong)."""
    if not actor:
        return env['x_namlah.qr'].sudo().browse()
    partner = env['res.partner'].sudo().browse(actor['partnerId']).exists()
    if not partner:
        return env['x_namlah.qr'].sudo().browse()
    return env['x_namlah.qr'].sudo()._ensure_identity_qr(partner)


def access_tier(actor, rec):
    """Tentukan tingkat keterbukaan data berdasarkan sesi + koloni.

    public       -> belum login
    other_colony -> login, tapi koloni berbeda
    same_colony  -> login, koloni sama (anggota biasa)
    ops          -> kasir/agen/ratu koloni pemilik kartu
    owner        -> pemilik kartu sendiri
    admin        -> Administrator Institute lintas koloni
    """
    if not actor:
        return 'public'
    if is_admin(actor):
        return 'admin'
    partner = rec.x_partner_id
    if partner and actor.get('partnerId') == partner.id:
        return 'owner'
    card_koloni = (partner.x_namlah_koloni_code or '').strip() if partner else ''
    actor_koloni = (actor.get('koloniCode') or '').strip()
    if card_koloni and actor_koloni and card_koloni == actor_koloni:
        if has_active_role(actor, _VERIFIER_ROLES):
            return 'ops'
        return 'same_colony'
    return 'other_colony'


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


def identity_payload(env, rec, tier):
    """Bangun payload sesuai tier. Tidak pernah mengirim data penuh ke tier rendah."""
    # Odoo 20: `sudo()` ada pada recordset, bukan Environment.
    env = env(su=True)
    partner = rec.x_partner_id.sudo() if rec.x_partner_id else rec.x_partner_id
    semut_id = (rec.x_semut_id or partner.x_namlah_semut_id or '').strip()
    role = (partner.x_namlah_role_code or 'member').strip().lower()
    active = rec.x_status == 'active' and bool(partner.active)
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
    return payload


def current_actor():
    return get_actor()
