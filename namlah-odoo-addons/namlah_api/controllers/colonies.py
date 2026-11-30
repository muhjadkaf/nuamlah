"""/api/colonies* + /api/koloni/* — koloni list, join, jejaring, kurasi Mega."""
import logging
import re
import secrets
from datetime import datetime, timezone
from uuid import uuid4

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import (
    TEMPLATE_SEMUT, decide_membership, ensure_external_id,
    ensure_namlah_employee, get_actor, is_admin, is_ratu_or_admin, json_error,
    json_ok, koloni_or_admin, promote_user_to_role, read_json_body,
    request_membership, service_env,
)

_logger = logging.getLogger(__name__)

_PSEUDO_KOLONI_CODES = {'koloni_mitramart'}
_CITY_KOLONI_PREFIX = 'koloni_kota_'
MEGA_CODE = 'mega_lokalkaryabakti'
_JOIN_TEMPLATE = 'koloni-join-request'

# Role yang boleh diberikan saat mengundang / mengubah role anggota koloni.
_INVITE_ROLES = {
    'member', 'surveyor', 'driver', 'kurir', 'kasir', 'umkm', 'koperasi',
    'admin', 'ratu', 'ojek', 'becak', 'taxi', 'angkot', 'buskota', 'kereta',
    'shuttle', 'antarkota', 'agen',
}
# Admin berdiri di atas Ratu (lihat namlah_security/groups.xml): hanya Admin
# yang boleh menetapkan/mengubah role Ratu atau Admin tanpa persetujuan Ratu.
_PRIVILEGED_ROLES = {'ratu', 'admin'}
_PRIVILEGED_GROUP_XML = {
    'ratu': 'namlah_security.group_namlah_ratu',
    'admin': 'namlah_security.group_namlah_admin',
}
_EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def _role_group(env, role_code):
    xml = _PRIVILEGED_GROUP_XML.get(role_code)
    return env.ref(xml, raise_if_not_found=False) if xml else None


def _invite_scope_error(actor, koloni_code, role_code):
    """Admin lintas-koloni & override; Ratu hanya koloninya, role di bawahnya.

    Mengembalikan ``(status, pesan)`` atau ``None`` — sengaja bukan Response agar
    bisa diuji dari Odoo shell lewat scripts/qa/koloni_invite_check.py.
    """
    if not koloni_code:
        return 400, 'koloniCode wajib diisi.'
    if not is_ratu_or_admin(actor):
        return 403, 'Hanya Ratu / Admin yang boleh mengelola anggota koloni.'
    if not is_admin(actor):
        if (actor.get('koloniCode') or '').strip() != koloni_code:
            return 403, 'Ratu hanya bisa mengelola koloninya sendiri.'
        if role_code in _PRIVILEGED_ROLES:
            return 403, 'Hanya Admin yang bisa menetapkan role Ratu / Admin tanpa izin Ratu.'
    return None


def _unique_invite_semut_id(env, role_code):
    prefix = {'ratu': 'SMT-RATU', 'admin': 'SMT-ADM'}.get(role_code, 'SMT-INV')
    for _ in range(20):
        candidate = f'{prefix}-{secrets.randbelow(9000) + 1000}'
        if not env['res.partner'].search_count([('x_namlah_semut_id', '=', candidate)]):
            return candidate
    return f'{prefix}-{secrets.token_hex(4).upper()}'


def _promote_user_to_internal(env, user, role_code, membership=None):
    """Delegasi ke gate grup role ADR-002 D3 (hanya setelah membership aktif)."""
    return promote_user_to_role(env, user, role_code, membership=membership)


def _make_internal_user(env, name, email, partner_id, koloni_code, role_code):
    """Buat user internal. Role/group Namlah menyusul setelah membership aktif.

    ``role_code`` tetap diterima untuk kompatibilitas signature, tetapi sengaja
    diabaikan: sebelum keputusan membership, user hanya boleh memegang
    ``base.group_user`` (ADR-002 D3).
    """
    groups = []
    internal = env.ref('base.group_user', raise_if_not_found=False)
    if internal:
        groups.append(internal.id)
    if not groups:
        raise ValueError('Grup internal Namlah tidak ditemukan di database.')
    return env['res.users'].with_context(
        no_reset_password=True,
        mail_create_nosubscribe=True,
        tracking_disable=True,
    ).sudo().create({
        'name': name or email,
        'login': email,
        'partner_id': partner_id,
        'active': True,
        # Password acak: activation link dikirim lewat template undangan Namlah.
        'password': secrets.token_urlsafe(24),
        'group_ids': [(6, 0, list(dict.fromkeys(groups)))],
        'x_namlah_active_koloni_code': koloni_code,
    })


_ROLE_TEMPLATE_CODE = {
    'kasir': 'MIS-KASIR-ID-01',
    'agen': 'MIS-AGEN-ID-01',
}


def _apply_colony_role(env, partner, koloni, koloni_code, role_code):
    """Aktifkan role via membership gate ADR-002 D3/D5 (bukan write langsung)."""
    user = partner.user_ids.sudo()[:1] or None
    if role_code == 'ratu':
        # Satu koloni = satu Ratu. Admin boleh mengganti Ratu tanpa izin Ratu.
        previous = env['x_namlah.membership'].search([
            ('x_koloni_partner_id', '=', koloni.id),
            ('x_role_code', '=', 'ratu'),
            ('x_status', 'in', ['active', 'pending']),
            ('x_partner_id', '!=', partner.id),
        ])
        for old in previous:
            block = getattr(old, 'action_block', None)
            if block:
                block(note='Ratu digantikan oleh admin')
            else:
                # DB lama tanpa aksi block tetap lewat decision gate, bukan
                # menulis x_status langsung (ADR-002 D3).
                decide_membership(
                    env, old, False, note='Ratu digantikan oleh admin')
            old_partner = old.x_partner_id
            if not old_partner:
                continue
            if old_partner.x_namlah_role_code == 'ratu':
                old_partner.sudo().write({'x_namlah_role_code': 'member'})
            _promote_user_to_internal(env, old_partner.user_ids.sudo()[:1] or None, 'member')

    vals = {
        'x_partner_id': partner.id,
        'x_user_id': user.id if user else False,
        'x_koloni_partner_id': koloni.id if koloni else False,
        'x_semut_id': partner.x_namlah_semut_id or False,
        'x_koloni_code': koloni_code,
        'x_role_code': role_code,
        'x_template_id': _ROLE_TEMPLATE_CODE.get(role_code, TEMPLATE_SEMUT),
        'x_approval_mode': 'admin' if role_code in _PRIVILEGED_ROLES else 'ratu_or_admin',
    }
    membership = env['x_namlah.membership'].sudo().search([
        ('x_partner_id', '=', partner.id),
        ('x_koloni_partner_id', '=', koloni.id),
    ], limit=1, order='id desc')
    if membership:
        membership.sudo().write({'x_role_code': role_code})
    else:
        membership = request_membership(env, vals)
    # D2/D3: employee dibuat lebih awal dengan mirror 'member'. Role yang
    # diminta hanya tersimpan di `membership.x_role_code` sampai keputusan.
    employee = ensure_namlah_employee(
        env, partner, vals['x_semut_id'], koloni_code,
        role_code='member', membership_id=False)
    decide_membership(env, membership, True, note='Role diberikan via /api/koloni')
    if not (getattr(membership, 'x_status', False) == 'active'
            and getattr(membership, 'x_active', True) is not False):
        return membership
    # Blok promosi: hanya setelah status aktif, tulis ulang employee/partner
    # dan berikan grup role kepada user.
    employee = ensure_namlah_employee(
        env, partner, vals['x_semut_id'], koloni_code,
        role_code=role_code, membership_id=membership.id)

    kind = role_code if role_code in ('ratu', 'admin', 'umkm', 'koperasi', 'surveyor', 'driver') else 'member'
    partner.sudo().write({
        'x_namlah_role_code': role_code,
        'x_namlah_koloni_code': koloni_code,
        'x_namlah_partner_kind': kind,
    })
    if employee:
        employee.write({'x_namlah_role_code': role_code})
    if user:
        _promote_user_to_internal(env, user, role_code, membership=membership)
        user.sudo().write({'x_namlah_active_koloni_code': koloni_code})
    return membership


class MembershipActionError(Exception):
    """Kesalahan validasi aksi keanggotaan (status HTTP + pesan pengguna)."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def _audit_membership(env, actor, koloni_code, event_type, payload,
                      template_code=None, task=None):
    """Tulis jejak perubahan keanggotaan ke `x_namlah.event` (append-only).

    Event memakai `x_asal='template:<kode>'` bila perubahan berasal dari
    tombol template di Aktivitas/Misi, sehingga alur penambahan, perubahan,
    dan pengurangan data bisa dipantau dari satu tempat.
    """
    key = uuid4().hex
    try:
        company = task.company_id if task and task.company_id else env.company
        return env['x_namlah.event'].sudo().create({
            'x_event_id': f'mbm_{key}',
            'x_type': event_type,
            'x_asal': f'template:{template_code}' if template_code else 'koloni',
            'x_aktor': (actor or {}).get('semutId') or f'uid={(actor or {}).get("partnerId", "-")}',
            'x_koloni': koloni_code or '',
            'x_kunci_idempoten': f'membership.{key}',
            'x_payload': payload,
            'company_id': company.id,
            'x_task_id': task.id if task else False,
        })
    except Exception:
        _logger.exception('Gagal menulis audit keanggotaan %s', event_type)
        return None


def _block_colony_role(env, partner, koloni, koloni_code, role_code):
    """Putuskan hak akses peran ID tanpa menghapus data keanggotaan."""
    membership = env['x_namlah.membership'].sudo().search([
        ('x_partner_id', '=', partner.id),
        ('x_koloni_partner_id', '=', koloni.id),
        ('x_role_code', '=', role_code),
    ], limit=1, order='id desc')
    if not membership:
        membership = env['x_namlah.membership'].sudo().search([
            ('x_partner_id', '=', partner.id),
            ('x_koloni_partner_id', '=', koloni.id),
        ], limit=1, order='id desc')
    if membership:
        # ADR-002 D3: pencabutan role adalah keputusan membership. Aksi model
        # wajib dipakai; bila tidak tersedia, biarkan status apa adanya.
        block = getattr(membership, 'action_block', None)
        if block:
            block(note='Role dicabut via /api/koloni')
        else:
            _logger.warning(
                'ADR-002 D3: action_block tidak tersedia; role tidak dicabut')
    if partner.x_namlah_role_code == role_code:
        partner.sudo().write({'x_namlah_role_code': 'member'})
    user = partner.user_ids.sudo()[:1] or None
    if user:
        _promote_user_to_internal(env, user, 'member')
    return membership


def _resolve_koloni(env, koloni_code):
    return env['res.partner'].search([
        ('x_namlah_is_koloni', '=', True),
        ('x_namlah_koloni_code', '=', koloni_code),
    ], limit=1)


def invite_member(env, actor, body, template_code=None, task=None):
    """Undang anggota baru. Dipakai endpoint koloni MAUPUN tombol template."""
    koloni_code = str(body.get('koloniCode') or '').strip()
    email = str(body.get('email') or '').strip().lower()
    name = str(body.get('name') or '').strip()
    role_code = str(body.get('roleCode') or 'member').strip().lower()
    if not _EMAIL_RE.match(email):
        raise MembershipActionError(400, 'Alamat email tidak valid.')
    if role_code not in _INVITE_ROLES:
        raise MembershipActionError(400, 'roleCode tidak valid.')
    scope_error = _invite_scope_error(actor, koloni_code, role_code)
    if scope_error:
        raise MembershipActionError(*scope_error)

    koloni = _resolve_koloni(env, koloni_code)
    if not koloni:
        raise MembershipActionError(404, 'Koloni tidak ditemukan.')

    existing_user = env['res.users'].sudo().search([('login', '=ilike', email)], limit=1)
    partner = existing_user.partner_id if existing_user else None
    if partner is None or not partner.exists():
        partner = env['res.partner'].sudo().search([
            ('email', '=ilike', email), ('x_namlah_is_koloni', '=', False),
        ], limit=1)
    if partner and partner.x_namlah_is_koloni:
        raise MembershipActionError(400, 'Email ini terdaftar sebagai partner koloni.')

    if partner:
        duplicate = env['x_namlah.membership'].sudo().search([
            ('x_partner_id', '=', partner.id),
            ('x_koloni_partner_id', '=', koloni.id),
            ('x_status', '=', 'active'),
        ], limit=1)
        if duplicate:
            raise MembershipActionError(400, 'Email ini sudah menjadi anggota aktif koloni ini.')
        update_vals = {'email': email, 'active': True}
        if not partner.x_namlah_semut_id:
            update_vals['x_namlah_semut_id'] = _unique_invite_semut_id(env, role_code)
        partner.sudo().write(update_vals)
    else:
        semut_id = _unique_invite_semut_id(env, role_code)
        partner = env['res.partner'].sudo().create({
            'name': name or email.split('@')[0],
            'email': email,
            'ref': semut_id,
            'customer_rank': 1,
            'x_namlah_semut_id': semut_id,
            # ADR-002 D3: role diminta belum aktif sebelum keputusan membership.
            'x_namlah_role_code': 'member',
            'x_namlah_koloni_code': koloni_code,
            'x_namlah_partner_kind': 'member',
            'x_namlah_is_koloni': False,
        })
        ensure_external_id(
            'namlah_invite', f'partner_{semut_id}'.lower(), 'res.partner', partner.id,
        )

    user = partner.user_ids.sudo()[:1] or None
    created_user = False
    if not user:
        try:
            user = _make_internal_user(env, name or partner.name, email, partner.id, koloni_code, 'member')
            created_user = True
            key = re.sub(r'[^a-z0-9]+', '_', f'{partner.x_namlah_semut_id or email}'.lower()).strip('_')
            ensure_external_id('namlah_invite', f'user_{key}', 'res.users', user.id)
        except Exception:
            _logger.exception('Gagal membuat internal user untuk undangan koloni %s', koloni_code)
            raise MembershipActionError(500, 'Gagal membuat user internal. Hubungi administrator.')

    membership = _apply_colony_role(env, partner, koloni, koloni_code, role_code)

    email_sent = False
    email_error = None
    template = env.ref('namlah_api.mail_template_koloni_invite', raise_if_not_found=False)
    if not template:
        email_error = 'Template undangan belum terpasang.'
    else:
        try:
            template.send_mail(user.id, force_send=True, raise_exception=True)
            email_sent = True
        except Exception as err:
            email_error = 'Email undangan gagal dikirim. Periksa konfigurasi SMTP.'
            _logger.warning('Undangan koloni %s gagal dikirim ke user %s: %s', koloni_code, user.id, err)

    _audit_membership(env, actor, koloni_code, 'membership.invited', {
        'email': email,
        'name': name or partner.name,
        'semutId': partner.x_namlah_semut_id or '',
        'partnerId': partner.id,
        'membershipId': membership.id,
        'roleCode': role_code,
        'createdUser': created_user,
    }, template_code=template_code, task=task)

    return {
        'ok': True,
        'member': _member_payload(partner, _effective_role(membership, role_code)),
        'semutId': partner.x_namlah_semut_id or '',
        'userId': user.id,
        'membershipId': membership.id,
        'createdUser': created_user,
        'emailSent': email_sent,
        'emailError': email_error,
        'override': is_admin(actor),
    }


def set_member_role(env, actor, member_ref, body, template_code=None, task=None,
                    member_ref_is_partner=False):
    """Beri atau blokir peran ID. Dipakai endpoint koloni MAUPUN tombol template."""
    koloni_code = str(body.get('koloniCode') or '').strip()
    role_code = str(body.get('roleCode') or '').strip().lower()
    mode = str(body.get('mode') or body.get('action') or 'grant').strip().lower()
    revoke = mode in ('revoke', 'block', 'revoke_role')
    if role_code not in _INVITE_ROLES:
        raise MembershipActionError(400, 'roleCode tidak valid.')

    # UI template mengirim partnerId dari dropdown; endpoint lama mengirim
    # membershipId. Keduanya harus dibedakan agar tidak tertukar.
    membership = env['x_namlah.membership']
    if not member_ref_is_partner:
        membership = env['x_namlah.membership'].sudo().browse(member_ref).exists()
    partner = None
    previous_role = ''
    if membership.exists() and not member_ref_is_partner:
        partner = membership.x_partner_id
        previous_role = membership.x_role_code or ''
        member_koloni = (membership.x_koloni_code or '').strip()
        if membership.x_koloni_partner_id:
            member_koloni = (
                membership.x_koloni_partner_id.x_namlah_koloni_code or ''
            ).strip() or member_koloni
        if koloni_code and member_koloni and koloni_code != member_koloni:
            raise MembershipActionError(400, 'koloniCode tidak cocok dengan membership ini.')
        koloni_code = koloni_code or member_koloni
    else:
        partner = env['res.partner'].sudo().browse(member_ref).exists()

    scope_error = _invite_scope_error(actor, koloni_code, role_code)
    if scope_error:
        raise MembershipActionError(*scope_error)

    koloni = _resolve_koloni(env, koloni_code)
    if not koloni:
        raise MembershipActionError(404, 'Koloni tidak ditemukan.')
    if not partner or partner.x_namlah_is_koloni:
        raise MembershipActionError(404, 'Anggota tidak ditemukan.')

    if membership:
        if (
            membership.x_partner_id != partner
            or membership.x_status != 'active'
            or not membership.x_active
        ):
            raise MembershipActionError(400, 'Anggota ini tidak aktif di koloni tersebut.')
    else:
        membership = env['x_namlah.membership'].sudo().search([
            ('x_partner_id', '=', partner.id),
            ('x_koloni_partner_id', '=', koloni.id),
            ('x_status', '=', 'active'),
        ], limit=1)
        if not membership:
            raise MembershipActionError(400, 'Anggota ini tidak aktif di koloni tersebut.')
        previous_role = membership.x_role_code or ''

    if not is_admin(actor) and (
        role_code in _PRIVILEGED_ROLES or previous_role in _PRIVILEGED_ROLES
    ):
        raise MembershipActionError(
            403, 'Hanya Admin yang bisa mengubah role Ratu / Admin tanpa izin Ratu.'
        )

    if revoke:
        membership = _block_colony_role(env, partner, koloni, koloni_code, role_code)
        effective_role = 'member'
        event_type = 'membership.role_revoked'
    else:
        if not partner.x_namlah_semut_id:
            partner.sudo().write({'x_namlah_semut_id': _unique_invite_semut_id(env, role_code)})
        membership = _apply_colony_role(env, partner, koloni, koloni_code, role_code)
        effective_role = _effective_role(membership, role_code)
        event_type = 'membership.role_granted'

    _audit_membership(env, actor, koloni_code, event_type, {
        'mode': 'revoke' if revoke else 'grant',
        'semutId': partner.x_namlah_semut_id or '',
        'partnerId': partner.id,
        'membershipId': membership.id if membership else None,
        'targetRoleCode': role_code,
        'previousRoleCode': previous_role,
        'effectiveRoleCode': effective_role,
        'reason': str(body.get('reason') or '').strip(),
    }, template_code=template_code, task=task)

    return {
        'ok': True,
        'member': _member_payload(partner, effective_role),
        'membershipId': membership.id if membership else member_ref,
        'role': effective_role,
        'override': is_admin(actor),
        'mode': 'revoke' if revoke else 'grant',
    }


def _effective_role(membership, role_code):
    """Role yang benar-benar berlaku: hanya bila membership aktif."""
    if (getattr(membership, 'x_status', False) == 'active'
            and getattr(membership, 'x_active', True) is not False):
        return role_code
    return 'pending'


def _member_payload(partner, role_code):
    return {
        'partnerId': partner.id,
        'name': partner.name or '',
        'semutId': partner.x_namlah_semut_id or '',
        'email': partner.email or '',
        'role': role_code,
        'kind': partner.x_namlah_partner_kind or '',
        'active': bool(partner.active),
    }


def _kind_counts(partners, role_by_partner=None):
    """Kind berasal dari partner_kind / membership aktif, bukan mirror role."""
    counts = {}
    for p in partners:
        kind = (p.x_namlah_partner_kind
                or (role_by_partner or {}).get(p.id)
                or 'unknown')
        counts[kind] = counts.get(kind, 0) + 1
    return counts


def _join_task_row(task):
    return {
        'id': task.id,
        'name': task.name or '',
        'x_namlah_semut_id': task.x_namlah_semut_id or '',
        'x_namlah_koloni_code': task.x_namlah_koloni_code or '',
        'x_namlah_proof_status': task.x_namlah_proof_status or '',
        'create_date': task.create_date.strftime('%Y-%m-%d %H:%M:%S') if task.create_date else '',
    }


def _target_project_and_first_stage(koloni_code):
    env = service_env()
    project = env['project.project'].search([('x_namlah_koloni_code', '=', koloni_code)], limit=1, order='id asc')
    if not project:
        return None, None
    stage = env['project.task.type'].search([('project_ids', 'in', [project.id])], limit=1, order='sequence asc')
    return project, stage


def _last_stage(project_id):
    env = service_env()
    return env['project.task.type'].search([('project_ids', 'in', [project_id])], limit=1, order='sequence desc')


def _dm_target(from_partner, from_semut, koloni_code, body):
    env = service_env()
    koloni = env['res.partner'].search([('x_namlah_is_koloni', '=', True), ('x_namlah_koloni_code', '=', koloni_code)], limit=1)
    if not koloni:
        return
    memberships = env['x_namlah.membership'].search([
        ('x_koloni_partner_id', '=', koloni.id),
        ('x_status', '=', 'active'),
        ('x_role_code', 'in', ['ratu', 'admin']),
    ], limit=10)
    for membership in memberships:
        partner = membership.x_partner_id
        if partner and partner.id != from_partner:
            try:
                env['x_namlah.chat.message'].create({
                    'x_from_partner_id': from_partner,
                    'x_to_partner_id': partner.id,
                    'x_from_semut_id': from_semut,
                    'x_to_semut_id': partner.x_namlah_semut_id or False,
                    'x_body': (body or '')[:900],
                    'x_koloni_code': koloni_code,
                })
            except Exception:
                _logger.warning('DM pengajuan koloni gagal terkirim (non-fatal)', exc_info=True)
            return


def _apply_join(partner_id, koloni_code, approved, role_code='member'):
    """ADR-002 D3: keputusan join lewat membership gate, bukan status write.

    Permintaan yang belum ada dibuat ``pending`` lebih dulu. Employee kanonik
    tetap disiapkan, tetapi role/group hanya diakui setelah ``decide_membership``
    mengaktifkan membership (fee/course/approval sesuai template).
    """
    if not partner_id:
        return None
    env = service_env()
    partner = env['res.partner'].browse(partner_id).exists()
    if not partner:
        return None
    koloni = _resolve_koloni(env, koloni_code)
    Membership = env['x_namlah.membership']
    domain = [('x_partner_id', '=', partner.id), ('x_role_code', '=', role_code)]
    membership = Membership.sudo().search(
        domain + ([('x_koloni_partner_id', '=', koloni.id)] if koloni else []),
        limit=1, order='id desc')
    if not membership:
        # Anggota pindah koloni: pakai membership Semut yang sudah ada bila ada.
        membership = Membership.sudo().search(domain, limit=1, order='id desc')
    user = partner.user_ids.sudo()[:1] or None
    vals = {
        'x_partner_id': partner.id,
        'x_user_id': user.id if user else False,
        'x_koloni_partner_id': koloni.id if koloni else False,
        'x_semut_id': partner.x_namlah_semut_id or False,
        'x_koloni_code': koloni_code,
        'x_role_code': role_code,
        'x_template_id': TEMPLATE_SEMUT,
    }
    note = f'Keputusan pengajuan bergabung koloni {koloni_code} via /api/colonies'
    if not membership:
        # request_membership selalu menghasilkan pending; keputusan menyusul.
        membership = request_membership(env, vals)
    # Employee kanonik dibuat lebih awal dengan mirror 'member', tapi belum
    # memegang membership aktif atau role/group sebelum keputusan disetujui.
    employee = ensure_namlah_employee(
        env, partner, vals['x_semut_id'], koloni_code,
        role_code='member', membership_id=False)
    if membership:
        try:
            decide_membership(env, membership, approved, note=note)
        except Exception:
            _logger.warning('decide_membership tidak tersedia; pakai aksi model', exc_info=True)
        wanted = ('active',) if approved else ('rejected', 'blocked')
        if getattr(membership, 'x_status', False) not in wanted:
            # Fallback HANYA bila helper di atas gagal/absen: tetap lewat aksi
            # model, tidak pernah menulis x_status langsung.
            action = getattr(
                membership, 'action_approve' if approved else 'action_reject', None)
            if action:
                try:
                    action(note=note)
                except Exception:
                    _logger.warning('Fallback aksi model join gagal', exc_info=True)
    active = getattr(membership, 'x_status', False) == 'active'
    if approved and active:
        # Mirror ke partner/user hanya setelah membership aktif.
        if employee:
            ensure_namlah_employee(
                env, partner, vals['x_semut_id'], koloni_code,
                role_code=role_code, membership_id=membership.id)
        try:
            partner.sudo().write({'x_namlah_koloni_code': koloni_code})
        except Exception:
            pass
        if user:
            try:
                user.sudo().write({'x_namlah_active_koloni_code': koloni_code})
            except Exception:
                pass
    return membership


def _partner_link(env, row):
    koloni = row['x_from_koloni_code'] if isinstance(row.get('x_from_koloni_code'), str) else row.get('x_from_koloni_code') or ''
    return {
        'id': row['id'],
        'fromCode': str(row.get('x_from_koloni_code') or ''),
        'toCode': str(row.get('x_to_koloni_code') or ''),
        'message': str(row.get('x_message') or ''),
        'status': str(row.get('x_status') or 'proposed'),
        'fromPartnerName': _relation_name(row.get('x_from_koloni_partner_id')),
        'toPartnerName': _relation_name(row.get('x_to_koloni_partner_id')),
        'rejectionReason': str(row.get('x_rejection_reason') or ''),
        'createdAt': (row.get('create_date').strftime('%Y-%m-%d %H:%M:%S') if isinstance(row.get('create_date'), datetime) else str(row.get('create_date') or '')),
    }


def _relation_name(value):
    if isinstance(value, (list, tuple)) and len(value) > 1:
        return value[1] or ''
    return str(value or '') if value else ''


def _relation_id(value):
    if isinstance(value, (list, tuple)) and len(value) >= 1:
        try:
            return int(value[0])
        except (TypeError, ValueError):
            return None
    if isinstance(value, int):
        return value
    return None


def _links_raw(env, koloni_code):
    if not koloni_code:
        # admin/super account tanpa koloni: tampilkan SEMUA link aliansi
        outgoing = env['x_namlah.koloni.link'].search([], limit=200, order='id desc')
        return outgoing
    outgoing = env['x_namlah.koloni.link'].search([('x_from_koloni_code', '=', koloni_code)], limit=50, order='id desc')
    incoming = env['x_namlah.koloni.link'].search([('x_to_koloni_code', '=', koloni_code)], limit=50, order='id desc')
    by_id = {}
    for row in list(outgoing) + list(incoming):
        by_id[row.id] = row
    return list(by_id.values())


def _list_links(actor):
    env = service_env()
    rows = _links_raw(env, actor['koloniCode'])
    out = []
    for row in rows:
        direction = 'outgoing' if row.x_from_koloni_code == actor['koloniCode'] else ('incoming' if row.x_to_koloni_code == actor['koloniCode'] else 'network')
        out.append({
            'id': row.id,
            'fromCode': row.x_from_koloni_code or '',
            'toCode': row.x_to_koloni_code or '',
            'message': row.x_message or '',
            'status': row.x_status or 'proposed',
            'fromPartnerName': row.x_from_koloni_partner_id.name if row.x_from_koloni_partner_id else '',
            'toPartnerName': row.x_to_koloni_partner_id.name if row.x_to_koloni_partner_id else '',
            'rejectionReason': row.x_rejection_reason or '',
            'createdAt': row.create_date.strftime('%Y-%m-%d %H:%M:%S') if row.create_date else '',
            'direction': direction,
        })
    out.sort(key=lambda x: str(x['createdAt'] or ''), reverse=True)
    return out


class NamlahColonies(http.Controller):
    # -------------------------------------------- dropdown options (manage)
    @namlah_route('/api/koloni/members/options', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def koloni_member_options(self, koloniCode=None, q=None):
        """Anggota koloni untuk dropdown (Ratu/admin)."""
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu / admin yang boleh melihat anggota koloni.')
        koloni = str(koloniCode or request.httprequest.args.get('koloniCode') or '').strip().lower()
        search = str(q or request.httprequest.args.get('q') or '').strip()
        if not is_admin(actor):
            own = (actor.get('koloniCode') or '').strip()
            if koloni and koloni != own:
                return json_error(403, 'Ratu hanya bisa melihat anggota koloninya sendiri.')
            koloni = own

        env = service_env()
        domain = [('x_namlah_is_koloni', '=', False)]
        if koloni:
            domain.append(('x_namlah_koloni_code', '=', koloni))
        else:
            domain += [
                ('x_namlah_koloni_code', '!=', False),
                ('x_namlah_koloni_code', '!=', ''),
            ]
        if search:
            domain += ['|', '|',
                ('name', 'ilike', search),
                ('x_namlah_semut_id', 'ilike', search),
                ('phone', 'ilike', search),
            ]
        partners = env['res.partner'].search(domain, limit=100, order='name asc')
        role_by_partner = {}
        if partners:
            memberships = env['x_namlah.membership'].search([
                ('x_partner_id', 'in', partners.ids),
                ('x_status', '=', 'active'),
                ('x_active', '=', True),
            ])
            for row in memberships:
                if row.x_partner_id:
                    role_by_partner.setdefault(row.x_partner_id.id, row.x_role_code or '')

        items = []
        for partner in partners:
            items.append({
                'partnerId': partner.id,
                'name': partner.name or '',
                'semutId': partner.x_namlah_semut_id or '',
                'phone': partner.phone or '',
                'role': role_by_partner.get(partner.id, ''),
                'koloniCode': partner.x_namlah_koloni_code or '',
            })
        return json_ok({'options': items, 'total': len(items)})

    @namlah_route('/api/koloni/roles', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def koloni_roles(self):
        """Role yang tersedia untuk dropdown manage anggota (Ratu/admin)."""
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu / admin yang boleh melihat daftar role.')
        labels = {
            'member': 'Anggota', 'surveyor': 'Surveyor', 'driver': 'Driver',
            'kurir': 'Kurir', 'kasir': 'Kasir', 'umkm': 'UMKM',
            'koperasi': 'Koperasi', 'ratu': 'Ratu', 'admin': 'Admin',
            'ojek': 'Ojek', 'becak': 'Becak', 'taxi': 'Taxi',
            'angkot': 'Angkot', 'buskota': 'Buskota', 'kereta': 'Kereta',
            'shuttle': 'Shuttle', 'antarkota': 'Antarkota',
        }
        roles = [{
            'code': code,
            'label': labels.get(code, code.replace('_', ' ').title()),
            'privileged': code in _PRIVILEGED_ROLES,
        } for code in sorted(_INVITE_ROLES)]
        return json_ok({'roles': roles, 'canOverride': is_admin(actor)})

    # -------------------------------------------- detail (members list)
    @namlah_route('/api/koloni/members', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def koloni_members(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu / admin yang boleh melihat anggota koloni.')
        koloni = (request.httprequest.args.get('koloni') or '').strip()
        admin_all = not koloni and is_admin(actor)
        if not koloni and not admin_all:
            return json_error(400, 'koloni wajib diisi.')
        env = service_env()
        if admin_all:
            # Admin sistem tanpa koloni aktif: tampilkan anggota lintas koloni.
            cp = None
            partners = env['res.partner'].search([
                ('x_namlah_is_koloni', '=', False),
                ('x_namlah_koloni_code', '!=', False),
                ('x_namlah_koloni_code', '!=', ''),
            ], limit=500, order='x_namlah_partner_kind asc, name asc')
        else:
            cp = env['res.partner'].search([('x_namlah_is_koloni', '=', True), ('x_namlah_koloni_code', '=', koloni)], limit=1)
            if not cp:
                return json_error(404, 'Koloni tidak ditemukan.')
            partners = env['res.partner'].search([('x_namlah_koloni_code', '=', koloni)], limit=500, order='x_namlah_partner_kind asc, name asc')
        # ADR-002 D3: role tampilan HANYA dari membership aktif. Partner tanpa
        # membership aktif tidak termasuk daftar anggota (tidak ada role untuk
        # ditampilkan dan tidak ada ID keanggotaan yang bisa dikelola).
        memberships = env['x_namlah.membership'].search([
            ('x_partner_id', 'in', partners.ids),
            ('x_status', '=', 'active'),
            ('x_active', '=', True),
        ])
        role_by_partner = {}
        semut_by_partner = {}
        membership_by_partner = {}
        for m in memberships:
            pid = m.x_partner_id.id if m.x_partner_id else 0
            if not pid:
                continue
            role_by_partner.setdefault(pid, (m.x_role_code or '').strip().lower())
            semut_by_partner.setdefault(pid, m.x_semut_id or '')
            membership_by_partner.setdefault(pid, m.id)

        if cp:
            partners = partners.filtered(lambda p: p.id != cp.id)
        partners = partners.filtered(lambda p: p.id in membership_by_partner)
        items = []
        for p in partners:
            role = role_by_partner.get(p.id, '')
            kind = p.x_namlah_partner_kind or role or ''
            items.append({
                'partnerId': p.id,
                'membershipId': membership_by_partner.get(p.id, 0),
                'name': p.name or '',
                'semutId': semut_by_partner.get(p.id) or p.x_namlah_semut_id or '',
                'phone': p.phone or '',
                'kind': kind,
                'role': role,
                'latitude': p.x_namlah_latitude or None,
                'longitude': p.x_namlah_longitude or None,
                'active': bool(p.active),
            })
        ratu_id = next((pid for pid, code in role_by_partner.items() if code == 'ratu'), None)
        ratu = next((p for p in partners if p.id == ratu_id), None)
        return json_ok({
            'koloni': {
                'id': cp.id if cp else 0,
                'name': (cp.name or '') if cp else 'Semua Koloni',
                'koloniCode': koloni,
                'semutId': (cp.x_namlah_semut_id or '') if cp else '',
                'phone': (cp.phone or '') if cp else '',
            },
            'ratu': {'name': (ratu.name if ratu else ''), 'semutId': (ratu.x_namlah_semut_id if ratu else '')},
            'members': items,
            'total': len(items),
            'byKind': _kind_counts(partners, role_by_partner),
            'canManageRoles': True,
            # Admin = otoritas tertinggi: undang & set role Ratu/Admin langsung.
            'canOverride': is_admin(actor),
            'privilegedRoles': sorted(_PRIVILEGED_ROLES),
        })

    # -------------------------------------------- invite (internal user + email)
    @namlah_route('/api/koloni/invite-member', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def koloni_invite_member(self):
        """Undang seseorang via email → internal user Odoo + anggota koloni.

        roleCode Ratu/Admin hanya bisa ditetapkan oleh Admin (override langsung,
        tanpa task approval Ratu). Ratu hanya bisa memberi role di bawahnya.
        """
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        body = read_json_body()
        koloni_code = str(body.get('koloniCode') or '').strip()
        email = str(body.get('email') or '').strip().lower()
        name = str(body.get('name') or '').strip()
        role_code = str(body.get('roleCode') or 'member').strip().lower()

        if not _EMAIL_RE.match(email):
            return json_error(400, 'Alamat email tidak valid.')
        if role_code not in _INVITE_ROLES:
            return json_error(400, 'roleCode tidak valid.')
        scope_error = _invite_scope_error(actor, koloni_code, role_code)
        if scope_error:
            return json_error(*scope_error)

        env = service_env()
        koloni = env['res.partner'].search([
            ('x_namlah_is_koloni', '=', True),
            ('x_namlah_koloni_code', '=', koloni_code),
        ], limit=1)
        if not koloni:
            return json_error(404, 'Koloni tidak ditemukan.')

        existing_user = env['res.users'].sudo().search([('login', '=ilike', email)], limit=1)
        partner = None
        if existing_user:
            partner = existing_user.partner_id
        if partner is None or not partner.exists():
            partner = env['res.partner'].sudo().search([
                ('email', '=ilike', email), ('x_namlah_is_koloni', '=', False),
            ], limit=1)
        if partner and partner.x_namlah_is_koloni:
            return json_error(400, 'Email ini terdaftar sebagai partner koloni.')

        if partner:
            duplicate = env['x_namlah.membership'].sudo().search([
                ('x_partner_id', '=', partner.id),
                ('x_koloni_partner_id', '=', koloni.id),
                ('x_status', '=', 'active'),
            ], limit=1)
            if duplicate:
                return json_error(400, 'Email ini sudah menjadi anggota aktif koloni ini.')
            update_vals = {'email': email, 'active': True}
            if not partner.x_namlah_semut_id:
                update_vals['x_namlah_semut_id'] = _unique_invite_semut_id(env, role_code)
            partner.sudo().write(update_vals)
        else:
            semut_id = _unique_invite_semut_id(env, role_code)
            partner = env['res.partner'].sudo().create({
                'name': name or email.split('@')[0],
                'email': email,
                'ref': semut_id,
                'customer_rank': 1,
                'x_namlah_semut_id': semut_id,
                # ADR-002 D3: role diminta belum aktif sebelum keputusan membership.
                'x_namlah_role_code': 'member',
                'x_namlah_koloni_code': koloni_code,
                'x_namlah_partner_kind': 'member',
                'x_namlah_is_koloni': False,
            })
            ensure_external_id(
                'namlah_invite', f'partner_{semut_id}'.lower(), 'res.partner', partner.id,
            )

        user = partner.user_ids.sudo()[:1] or None
        created_user = False
        if not user:
            try:
                user = _make_internal_user(env, name or partner.name, email, partner.id, koloni_code, 'member')
                created_user = True
                key = re.sub(r'[^a-z0-9]+', '_', f'{partner.x_namlah_semut_id or email}'.lower()).strip('_')
                ensure_external_id('namlah_invite', f'user_{key}', 'res.users', user.id)
            except Exception:
                _logger.exception('Gagal membuat internal user untuk undangan koloni %s', koloni_code)
                return json_error(500, 'Gagal membuat user internal. Hubungi administrator.')

        membership = _apply_colony_role(env, partner, koloni, koloni_code, role_code)

        email_sent = False
        email_error = None
        template = env.ref('namlah_api.mail_template_koloni_invite', raise_if_not_found=False)
        if not template:
            email_error = 'Template undangan belum terpasang.'
        else:
            try:
                template.send_mail(user.id, force_send=True, raise_exception=True)
                email_sent = True
            except Exception as err:
                email_error = 'Email undangan gagal dikirim. Periksa konfigurasi SMTP.'
                _logger.warning('Undangan koloni %s gagal dikirim ke user %s: %s', koloni_code, user.id, err)

        return json_ok({
            'ok': True,
            'member': _member_payload(partner, _effective_role(membership, role_code)),
            'semutId': partner.x_namlah_semut_id or '',
            'userId': user.id,
            'membershipId': membership.id,
            'createdUser': created_user,
            'emailSent': email_sent,
            'emailError': email_error,
            'override': is_admin(actor),
        })

    # -------------------------------------------- set role langsung (Admin/Ratu)
    @namlah_route('/api/koloni/members/<int:member_ref>/role', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def koloni_member_set_role(self, member_ref):
        """Ubah role anggota secara langsung — tanpa antrean approval Ratu.

        `memberRef` adalah `membershipId` (dipakai web app). Untuk klien lama,
        angka yang tidak cocok dengan membership dibaca sebagai `partnerId`.
        Admin boleh mengubah role apa pun (termasuk Ratu/Admin) di koloni mana pun.
        Ratu hanya boleh mengubah role non-privileges di koloninya sendiri.
        """
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        body = read_json_body()
        koloni_code = str(body.get('koloniCode') or '').strip()
        role_code = str(body.get('roleCode') or '').strip().lower()
        if role_code not in _INVITE_ROLES:
            return json_error(400, 'roleCode tidak valid.')

        env = service_env()
        # UI mengirim membershipId; fallback partnerId untuk klien lama.
        membership = env['x_namlah.membership'].sudo().browse(member_ref).exists()
        partner = None
        if membership:
            partner = membership.x_partner_id
            member_koloni = (membership.x_koloni_code or '').strip()
            if membership.x_koloni_partner_id:
                member_koloni = (
                    membership.x_koloni_partner_id.x_namlah_koloni_code or ''
                ).strip() or member_koloni
            if koloni_code and member_koloni and koloni_code != member_koloni:
                return json_error(400, 'koloniCode tidak cocok dengan membership ini.')
            koloni_code = koloni_code or member_koloni
        else:
            partner = env['res.partner'].sudo().browse(member_ref).exists()

        scope_error = _invite_scope_error(actor, koloni_code, role_code)
        if scope_error:
            return json_error(*scope_error)

        koloni = env['res.partner'].search([
            ('x_namlah_is_koloni', '=', True),
            ('x_namlah_koloni_code', '=', koloni_code),
        ], limit=1)
        if not koloni:
            return json_error(404, 'Koloni tidak ditemukan.')
        if not partner or partner.x_namlah_is_koloni:
            return json_error(404, 'Anggota tidak ditemukan.')

        if membership:
            if (
                membership.x_partner_id != partner
                or membership.x_status != 'active'
                or not membership.x_active
            ):
                return json_error(400, 'Anggota ini tidak aktif di koloni tersebut.')
        else:
            membership = env['x_namlah.membership'].sudo().search([
                ('x_partner_id', '=', partner.id),
                ('x_koloni_partner_id', '=', koloni.id),
                ('x_status', '=', 'active'),
            ], limit=1)
            if not membership:
                return json_error(400, 'Anggota ini tidak aktif di koloni tersebut.')
        if not is_admin(actor) and (
            role_code in _PRIVILEGED_ROLES or membership.x_role_code in _PRIVILEGED_ROLES
        ):
            return json_error(403, 'Hanya Admin yang bisa mengubah role Ratu / Admin tanpa izin Ratu.')

        if not partner.x_namlah_semut_id:
            partner.sudo().write({'x_namlah_semut_id': _unique_invite_semut_id(env, role_code)})
        membership = _apply_colony_role(env, partner, koloni, koloni_code, role_code)
        effective_role = _effective_role(membership, role_code)
        return json_ok({
            'ok': True,
            'member': _member_payload(partner, effective_role),
            'membershipId': membership.id,
            'role': effective_role,
            'override': is_admin(actor),
        })

    # -------------------------------------------- remove member (arsipkan membership)
    @namlah_route('/api/koloni/members/<int:membership_id>/remove', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def koloni_member_remove(self, membership_id):
        """Keluarkan anggota dari koloni tanpa hard-delete.

        Membership dinonaktifkan (bukan dihapus) agar referensi di ledger,
        task, chat, dan riwayat transaksi tetap valid. Ratu hanya bisa
        menghapus anggota koloninya sendiri; Admin lintas koloni.
        """
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu / Admin yang boleh mengelola anggota koloni.')
        env = service_env()
        membership = env['x_namlah.membership'].sudo().browse(membership_id).exists()
        if not membership:
            return json_error(404, 'Membership anggota tidak ditemukan.')
        koloni_code = (membership.x_koloni_code or '').strip()
        if not koloni_code and membership.x_koloni_partner_id:
            koloni_code = (membership.x_koloni_partner_id.x_namlah_koloni_code or '').strip()
        if not koloni_code:
            return json_error(400, 'Koloni membership tidak ditemukan.')
        body = read_json_body()
        requested_code = str(body.get('koloniCode') or '').strip()
        if requested_code and requested_code != koloni_code:
            return json_error(400, 'koloniCode tidak cocok dengan membership ini.')
        if not is_admin(actor) and koloni_code != (actor.get('koloniCode') or '').strip():
            return json_error(403, 'Ratu hanya bisa mengelola anggota koloninya sendiri.')

        # ADR-002 D3: keluarkan anggota adalah keputusan membership. Satu-satunya
        # jalur yang sah adalah aksi model; tanpa aksi, jangan menulis x_status
        # langsung dan jangan mengklaim anggota sudah dikeluarkan.
        block = getattr(membership, 'action_block', None)
        if not block:
            _logger.warning(
                'ADR-002 D3: action_block tidak tersedia; pengeluaran anggota ditolak')
            return json_error(
                503, 'Gate membership belum tersedia; anggota belum dikeluarkan.')
        block(note=f'Anggota dikeluarkan dari koloni {koloni_code} via /api/koloni')
        membership.sudo().write({
            'x_left_at': datetime.now(timezone.utc).date().isoformat(),
        })
        return json_ok({'ok': True})

    # -------------------------------------------- list
    @namlah_route('/api/colonies', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def colonies(self, q=None, offset=None, limit=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        q = (q or request.httprequest.args.get('q') or '').strip()
        offset = max(0, int(offset or request.httprequest.args.get('offset') or 0))
        try:
            limit = min(int(limit or request.httprequest.args.get('limit') or 50), 100)
        except (TypeError, ValueError):
            limit = 50

        env = service_env()
        domain = [
            ('x_namlah_is_koloni', '=', True),
            ('x_namlah_koloni_code', 'not like', f'{_CITY_KOLONI_PREFIX}%'),
            ('x_namlah_koloni_code', '!=', False),
            ('x_namlah_koloni_code', '!=', 'koloni_mitramart'),
        ]
        if q:
            domain = ['|', ('name', 'ilike', f'%{q}%'), ('x_namlah_koloni_code', 'ilike', f'%{q}%'), *domain]

        partners = env['res.partner'].search(domain, limit=limit, offset=offset, order='name asc')
        total = env['res.partner'].search_count([
            ('x_namlah_is_koloni', '=', True),
            ('x_namlah_koloni_code', 'not like', f'{_CITY_KOLONI_PREFIX}%'),
            ('x_namlah_koloni_code', '!=', False),
            ('x_namlah_koloni_code', '!=', 'koloni_mitramart'),
        ])
        colonies = []
        for p in partners:
            code = p.x_namlah_koloni_code or ''
            if not code or code == 'false' or code in _PSEUDO_KOLONI_CODES or code.startswith(_CITY_KOLONI_PREFIX):
                continue
            colonies.append({'id': p.id, 'name': p.name or '', 'koloniCode': code})
        return json_ok({
            'colonies': colonies,
            'activeKoloniCode': actor['koloniCode'],
            'total': total,
            'offset': offset,
            'limit': limit,
            'hasMore': offset + len(colonies) < total,
        })

    # -------------------------------------------- join
    @namlah_route('/api/colonies/<string:koloni_code>/join', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def colonies_join(self, koloni_code):
        """Minta bergabung / pindah ke koloni — approval Ratu/Admin koloni tujuan.

        Bukan langsung pindah: membuat task `koloni-join-request` di project koloni
        tujuan; setelah disetujui Ratu, partner pindah (membership + x_namlah_koloni_code).
        """
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        koloni_code = koloni_code.strip()
        if koloni_code in _PSEUDO_KOLONI_CODES:
            return json_error(400, 'Koloni ini bukan koloni komunitas — tidak bisa digabungi.')
        if koloni_code == actor['koloniCode']:
            return json_ok({'koloniCode': koloni_code, 'already': True, 'pending': False})

        env = service_env()
        koloni = env['res.partner'].search([('x_namlah_is_koloni', '=', True), ('x_namlah_koloni_code', '=', koloni_code)], limit=1)
        if not koloni:
            return json_error(404, 'Koloni target tidak ditemukan.')

        # Dedup permintaan pending yang sama (task di project koloni target)
        existing = env['project.task'].search([
            ('x_namlah_template_code', '=', _JOIN_TEMPLATE),
            ('x_namlah_semut_id', '=', actor['semutId']),
            ('x_namlah_koloni_code', '=', koloni_code),
            ('x_namlah_proof_status', '=', 'pending'),
        ], limit=1, order='id desc')
        if existing:
            return json_ok({'koloniCode': koloni_code, 'pending': True, 'request': _join_task_row(existing)}, status=201)

        project, stage = _target_project_and_first_stage(koloni_code)
        task_name = f'Pengajuan bergabung {koloni_code} — {actor["semutId"]} ({actor["koloniCode"]})'
        if not project:
            return json_error(502, 'Project koloni target belum siap. Hubungi admin koloni.')

        vals = {
            'name': task_name,
            'project_id': project.id,
            'x_namlah_semut_id': actor['semutId'],
            'x_namlah_actor_partner_id': actor['partnerId'],
            'x_namlah_koloni_code': koloni_code,
            'x_lokal_wilayah_code': actor.get('wilayahCode') or '',
            'x_namlah_source_app': 'namlah-superapp',
            'x_namlah_template_code': _JOIN_TEMPLATE,
            'x_namlah_plan_code': f'koloni_join.{koloni_code}.{actor["semutId"]}',
            'x_namlah_mobile_status': 'pending',
            'x_namlah_proof_status': 'pending',
        }
        if stage:
            vals['stage_id'] = stage.id
        task = env['project.task'].namlah_create_mission(vals)
        _dm_target(
            actor['partnerId'], actor['semutId'], koloni_code,
            f'Pengajuan bergabung ke koloni Anda: {actor["semutId"]} ({actor["koloniCode"]}). Cek Aktivitas → task "{task_name}".',
        )
        return json_ok({'koloniCode': koloni_code, 'pending': True, 'request': _join_task_row(task)}, status=201)

    @namlah_route('/api/colonies/requests', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def colonies_requests(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        scope = (request.httprequest.args.get('scope') or 'mine').strip().lower()
        env = service_env()
        domain = [('x_namlah_template_code', '=', _JOIN_TEMPLATE)]
        if scope == 'queue':
            if not is_ratu_or_admin(actor):
                return json_error(403, 'Hanya Ratu Semut / admin yang boleh membuka antrean bergabung.')
            domain += koloni_or_admin(actor)
        else:
            domain += [('x_namlah_semut_id', '=', actor['semutId'])]
        domain += [('x_namlah_proof_status', '=', 'pending')]
        tasks = env['project.task'].search(domain, order='id desc', limit=50)
        return json_ok({'tasks': [_join_task_row(t) for t in tasks]})

    @namlah_route('/api/colonies/requests/<int:request_id>/approve', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def colonies_request_approve(self, request_id):
        return self._decide_join_request(request_id, True)

    @namlah_route('/api/colonies/requests/<int:request_id>/reject', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def colonies_request_reject(self, request_id):
        return self._decide_join_request(request_id, False)

    def _decide_join_request(self, request_id, approved):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu / admin koloni tujuan yang dapat memutuskan.')
        env = service_env()
        task = env['project.task'].browse(request_id).exists()
        if not task or (task.x_namlah_template_code or '') != _JOIN_TEMPLATE:
            return json_error(404, 'Pengajuan tidak ditemukan.')
        if not is_admin(actor) and (task.x_namlah_koloni_code or '') != actor['koloniCode']:
            return json_error(403, 'Pengajuan ini bukan milik koloni Anda.')
        if (task.x_namlah_proof_status or '') != 'pending':
            return json_error(400, 'Pengajuan sudah diputuskan.')

        body = read_json_body()
        reason = str(body.get('reason') or '').strip()

        _apply_join(
            task.x_namlah_actor_partner_id.id if task.x_namlah_actor_partner_id else None,
            task.x_namlah_koloni_code or actor['koloniCode'],
            approved,
            'member',
        )

        last = _last_stage(task.project_id.id) if task.project_id else None
        task.namlah_decide_proof(approved, actor=actor, stage=last)
        if task.x_namlah_actor_partner_id:
            try:
                env['x_namlah.chat.message'].create({
                    'x_from_partner_id': actor['partnerId'],
                    'x_to_partner_id': task.x_namlah_actor_partner_id.id,
                    'x_from_semut_id': actor['semutId'],
                    'x_to_semut_id': task.x_namlah_semut_id or False,
                    'x_body': (f'Pengajuan bergabung ke koloni Anda {"disetujui — koloni aktif berubah." if approved else f"ditolak. {reason}".strip()}')[:900],
                    'x_koloni_code': task.x_namlah_koloni_code,
                })
            except Exception:
                _logger.warning('DM keputusan koloni gagal (non-fatal)', exc_info=True)
        return json_ok({'approved': approved})

    # -------------------------------------------- parent-request (stub)
    @namlah_route('/api/colonies/<string:koloni_code>/parent-request', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def colonies_parent_request(self, koloni_code):
        return json_error(501, 'Adapter relasi koloni belum disambungkan.')

    @namlah_route('/api/colonies/<string:koloni_code>/parent-approval', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def colonies_parent_approval(self, koloni_code):
        return json_error(501, 'Adapter relasi koloni belum disambungkan.')

    @namlah_route('/api/colonies/<string:koloni_code>/policy', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def colonies_policy(self, koloni_code):
        return json_error(501, 'Adapter koloni belum disambungkan.')

    # -------------------------------------------- joinable (public)
    @namlah_route('/api/koloni/joinable', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def joinable(self):
        try:
            env = service_env()
            partners = env['res.partner'].search([
                ('x_namlah_is_koloni', '=', True),
                ('x_namlah_koloni_code', '!=', False),
            ], limit=1500, order='name asc')
            kolonis = []
            seen = set()
            for p in partners:
                code = (p.x_namlah_koloni_code or '').strip()
                if not code or code == 'false' or code in _PSEUDO_KOLONI_CODES:
                    continue
                if code.startswith(_CITY_KOLONI_PREFIX):
                    continue
                if code in seen:
                    continue
                seen.add(code)
                kolonis.append({
                    'code': code,
                    'name': (p.name or code).replace('Koloni LokalMart ', '').strip() or code,
                    'wilayahCode': p.x_lokal_wilayah_code or '',
                })
            return json_ok({'kolonis': kolonis, 'source': 'odoo_live'})
        except Exception:
            _logger.error('joinable list gagal', exc_info=True)
            return json_error(502, 'Daftar koloni belum bisa dimuat.')

    # -------------------------------------------- cities (public)
    @namlah_route('/api/koloni/cities', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def cities(self):
        try:
            env = service_env()
            partners = env['res.partner'].search([
                ('x_namlah_is_koloni', '=', True),
                ('x_namlah_partner_kind', '=', 'koloni'),
            ], limit=1500, order='name asc')
            by_code = {}
            for p in partners:
                code = (p.x_namlah_koloni_code or '').strip()
                lat = p.x_namlah_latitude if isinstance(p.x_namlah_latitude, (int, float)) else None
                lng = p.x_namlah_longitude if isinstance(p.x_namlah_longitude, (int, float)) else None
                if not code or lat is None or lng is None:
                    continue
                street = (p.street or '').replace(', Indonesia', '').strip()
                name = (p.name or code).replace('Koloni LokalMart ', '').strip() or code
                cand = {'code': code, 'name': name, 'city': name, 'province': street, 'latitude': lat, 'longitude': lng}
                current = by_code.get(code)
                if not current or (current['latitude'] == 0 and current['longitude'] == 0 and (lat != 0 and lng != 0)):
                    by_code[code] = cand
            cities = sorted(by_code.values(), key=lambda x: str(x['name']).lower())
            return json_ok({'cities': cities, 'count': len(cities)})
        except Exception:
            _logger.error('cities list gagal', exc_info=True)
            return json_error(502, 'Daftar koloni kota belum bisa dimuat.')

    # -------------------------------------------- network (Ratu/Admin)
    @namlah_route('/api/koloni/network', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def network(self, offset=None, limit=None, q=None):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu/admin koloni yang bisa membuka jejaring koloni.')
        offset = max(0, int(offset or request.httprequest.args.get('offset') or 0))
        try:
            limit = min(int(limit or request.httprequest.args.get('limit') or 100), 300)
        except (TypeError, ValueError):
            limit = 100
        q = (q or request.httprequest.args.get('q') or '').strip()

        env = service_env()
        domain = [('x_namlah_is_koloni', '=', True)]
        if q:
            domain = ['|', ('name', 'ilike', f'%{q}%'), ('x_namlah_koloni_code', 'ilike', f'%{q}%'), *domain]
        nodes = env['res.partner'].search(domain, limit=limit, offset=offset, order='name asc')
        links = _links_raw(env, actor['koloniCode'])
        by_pair = {}
        for row in links:
            other = row.x_to_koloni_code if row.x_from_koloni_code == actor['koloniCode'] else row.x_from_koloni_code
            status = row.x_status or 'proposed'
            direction = 'outgoing' if row.x_from_koloni_code == actor['koloniCode'] else 'incoming'
            prev = by_pair.get(other)
            if not prev or (status == 'approved' and (not prev or prev.get('status') != 'approved')):
                by_pair[other] = {'status': status, 'id': row.id, 'direction': direction}

        out_network = []
        for node in nodes:
            code = (node.x_namlah_koloni_code or '').strip()
            if not code:
                continue
            rel = by_pair.get(code)
            out_network.append({
                'odooId': node.id,
                'name': node.name or '',
                'koloniCode': code,
                'latitude': node.x_namlah_latitude if isinstance(node.x_namlah_latitude, (int, float)) else None,
                'longitude': node.x_namlah_longitude if isinstance(node.x_namlah_longitude, (int, float)) else None,
                'isMe': code == actor['koloniCode'],
                'isMega': code == MEGA_CODE,
                'linked': (rel and rel.get('status') == 'approved') or code == MEGA_CODE,
                'pending': (rel['direction'] if (rel and rel.get('status') == 'proposed') else None),
                'linkId': rel['id'] if rel else None,
            })

        links_out = _list_links(actor)
        return json_ok({
            'me': {'koloniCode': actor['koloniCode'], 'semutId': actor['semutId']},
            'network': out_network,
            'links': links_out,
        })

    @namlah_route('/api/koloni/network', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def network_propose(self):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu/admin koloni yang bisa mengajukan keterkaitan.')
        body = read_json_body()
        target = str(body.get('to') or '').strip()
        message = str(body.get('message') or '').strip()[:500]
        if not target:
            return json_error(400, 'Koloni target wajib diisi.')

        env = service_env()
        me = env['res.partner'].search([('x_namlah_is_koloni', '=', True), ('x_namlah_koloni_code', '=', actor['koloniCode'])], limit=1)
        target_partner = env['res.partner'].search([('x_namlah_is_koloni', '=', True), ('x_namlah_koloni_code', '=', target)], limit=1)
        if not me or not target_partner:
            return json_error(404, 'Koloni target tidak ditemukan.')
        if me.id == target_partner.id:
            return json_error(400, 'Tidak bisa menghubungkan koloni ke dirinya sendiri.')

        # Dedup — proposed/approved/rejected dengan pasangan yang sama: reuse
        candidates = env['x_namlah.koloni.link'].search([
            '|',
            '&', ('x_from_koloni_code', '=', actor['koloniCode']), ('x_to_koloni_code', '=', target),
            '&', ('x_from_koloni_code', '=', target), ('x_to_koloni_code', '=', actor['koloniCode']),
        ], limit=1, order='id desc')
        if candidates:
            return json_ok({'id': candidates.id})

        link = env['x_namlah.koloni.link'].create({
            'x_name': f'{actor["koloniCode"]} ↔ {target}',
            'x_from_koloni_code': actor['koloniCode'],
            'x_from_koloni_partner_id': me.id,
            'x_from_partner_id': actor['partnerId'],
            'x_from_semut_id': actor['semutId'],
            'x_to_koloni_code': target,
            'x_to_koloni_partner_id': target_partner.id,
            'x_to_partner_id': None,
            'x_message': message or '',
            'x_status': 'proposed',
        })
        return json_ok({'id': link.id})

    @namlah_route('/api/koloni/network/<int:link_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def network_review(self, link_id):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu/admin koloni yang bisa memutuskan keterkaitan.')
        body = read_json_body()
        action = str(body.get('action') or '').strip().lower()
        reason = str(body.get('reason') or '').strip()
        if action not in ('approve', 'reject', 'withdraw'):
            return json_error(400, 'Action harus approve / reject / withdraw.')

        env = service_env()
        link = env['x_namlah.koloni.link'].browse(link_id).exists()
        if not link:
            return json_error(404, 'Keterkaitan tidak ditemukan.')
        from_code = link.x_from_koloni_code or ''
        to_code = link.x_to_koloni_code or ''
        if actor['koloniCode'] not in (from_code, to_code):
            return json_error(403, 'Keterkaitan ini bukan milik koloni Anda.')

        is_target = actor['koloniCode'] == to_code
        if action == 'approve' and not is_target:
            return json_error(403, 'Hanya Ratu koloni lawan yang bisa menyetujui keterkaitan.')
        if action == 'withdraw' and actor['koloniCode'] != from_code:
            return json_error(403, 'Hanya pengusul yang bisa membatalkan.')

        vals = {
            'x_status': 'approved' if action == 'approve' else 'rejected',
            'x_reviewed_by_partner_id': actor['partnerId'],
        }
        if action == 'reject':
            vals['x_rejection_reason'] = reason or 'Ditolak Ratu koloni lawan.'
        link.write(vals)
        return json_ok({})

    # -------------------------------------------- mega picks
    @namlah_route('/api/koloni/mega-picks', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def mega_picks(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        if not is_admin(actor) and (
            actor.get('koloniCode') != MEGA_CODE or not is_ratu_or_admin(actor)
        ):
            return json_error(403, 'Kurasi Mega hanya untuk Ratu koloni mega_lokalkaryabakti / admin.')
        env = service_env()
        # candidates = published submissions non-MEGA
        subs = env['x_namlah.product.submission'].search([
            ('x_status', '=', 'published'),
            ('x_koloni_code', '!=', MEGA_CODE),
        ], limit=60, order='id desc')
        picked = env['x_namlah.mega.catalog.pick'].search([('x_active', '=', True)], limit=400)
        picked_ids = {p.x_source_submission_id.id for p in picked if p.x_source_submission_id}
        candidates = []
        for sub in subs:
            product_id = sub.x_product_id.id if sub.x_product_id else 0
            if product_id <= 0:
                continue
            candidates.append({
                'submissionId': sub.id,
                'productId': product_id,
                'name': sub.x_name or '',
                'price': sub.x_price or 0.0,
                'formattedPrice': f'Rp {int(sub.x_price or 0):,}'.replace(',', '.'),
                'image': _base64_attachment(sub.x_image_1920) if sub.x_image_1920 else None,
                'storeName': sub.x_store_partner_id.name if sub.x_store_partner_id else '',
                'sourceKoloniCode': sub.x_koloni_code or '',
                'curated': sub.id in picked_ids,
            })
        return json_ok({'candidates': candidates})

    @namlah_route('/api/koloni/mega-picks', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def mega_picks_toggle(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung.')
        if not is_admin(actor) and (
            actor.get('koloniCode') != MEGA_CODE or not is_ratu_or_admin(actor)
        ):
            return json_error(403, 'Kurasi Mega hanya untuk Ratu koloni mega_lokalkaryabakti / admin.')
        body = read_json_body()
        try:
            submission_id = int(body.get('submissionId') or 0)
        except (TypeError, ValueError):
            submission_id = 0
        active = bool(body.get('active'))
        if submission_id <= 0:
            return json_error(400, 'submissionId tidak valid.')

        env = service_env()
        sub = env['x_namlah.product.submission'].search([
            ('id', '=', submission_id),
            ('x_status', '=', 'published'),
        ], limit=1)
        if not sub:
            return json_error(400, 'Produk tidak ditemukan atau belum terbit.')
        product_id = sub.x_product_id.id if sub.x_product_id else 0

        existing = env['x_namlah.mega.catalog.pick'].search([('x_source_submission_id', '=', submission_id)], limit=1)
        if existing:
            existing.write({'x_active': active, 'x_picked_by_partner_id': actor['partnerId']})
            return json_ok({'id': existing.id, 'active': active})
        pick = env['x_namlah.mega.catalog.pick'].create({
            'x_name': sub.x_name or f'Mega Pick #{submission_id}',
            'x_product_id': product_id,
            'x_source_koloni_code': sub.x_koloni_code or '',
            'x_source_submission_id': submission_id,
            'x_active': active,
            'x_picked_by_partner_id': actor['partnerId'],
        })
        return json_ok({'id': pick.id, 'active': active})


def _base64_attachment(value):
    raw = getattr(value, 'content', value)
    if isinstance(raw, memoryview):
        raw = raw.tobytes()
    import base64
    try:
        return base64.b64encode(raw).decode('ascii')
    except Exception:
        return None
