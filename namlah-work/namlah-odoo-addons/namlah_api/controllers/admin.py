"""Endpoint admin Institute: statistik ringkas + log WhatsApp.

Keputusan: DB testing = `namlah` (active). `/app` Flutter memakai endpoint ini
untuk KPI dan monitoring (belum dipakai customer).

Auth: `get_actor()` + role check ratu/admin (konsisten dengan endpoint /api/...
lainnya). Insensitive-row sekelas "marketing", bukan data identitas.
"""
import logging
from datetime import datetime

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route

from .helpers import get_actor, is_admin, is_ratu_or_admin, json_error, json_ok, read_json_body, service_env

_logger = logging.getLogger(__name__)

_WA_LOG_MODEL = 'x_namlah.whatsapp.message'
_WA_STATES = ('sent', 'skipped', 'failed')
# Field "note" tidak ada di model log; keterangan/free text tersimpan di `error`.
_WA_NOTE_FIELDS = ('note', 'x_note', 'error')


def _to_str(v):
    return (v or '').strip()


def _row_koloni(row):
    return _to_str(row.x_koloni_code) if row else ''


def _wa_guard(actor):
    return bool(actor) and is_ratu_or_admin(actor)


def _wa_log_scope_error(actor, log):
    """Ratu non-admin hanya mengelola log koloninya; admin lintas koloni."""
    if is_admin(actor) or not log:
        return None
    code = _to_str(getattr(log, 'koloni_code', False))
    if code and code != (actor.get('koloniCode') or '').strip():
        return json_error(403, 'Log WhatsApp ini bukan milik koloni Anda.')
    return None


def _wa_state_choices(env):
    field = env[_WA_LOG_MODEL]._fields.get('state')
    if not field or not field.selection:
        return set(_WA_STATES)
    selection = field.selection
    if callable(selection):
        try:
            selection = selection(env[_WA_LOG_MODEL])
        except Exception:
            return set(_WA_STATES)
    elif isinstance(selection, str):
        method = getattr(env[_WA_LOG_MODEL], selection, None)
        try:
            selection = method() if method else []
        except Exception:
            return set(_WA_STATES)
    return {str(choice[0]) for choice in selection if choice}


def _wa_audit(log, actor, action):
    who = (actor.get('semutId') or actor.get('login') or f'uid={actor.get("uid")}')
    try:
        log.message_post(
            body=f'WhatsApp log: {action} · oleh {who} ({actor.get("roleCode") or "-"})',
            subtype_xmlid='mail.mt_note',
        )
    except Exception:
        _logger.warning('whatsapp log audit chatter gagal untuk log %s', log.id, exc_info=True)


def _wa_phone_number(raw):
    """Pakai normalisasi milik namlah_whatsapp (tanpa memanggil API eksternal)."""
    try:
        from odoo.addons.namlah_whatsapp.services.whatsapp_client import normalize_wa_phone
    except ImportError:
        return ''.join(ch for ch in str(raw or '') if ch.isdigit())
    return normalize_wa_phone(raw)


def _wa_partner_by_phone(env, raw_phone):
    """Cari partner oleh nomor WhatsApp; hindari scans seluruh tabel."""
    number = _wa_phone_number(raw_phone)
    if len(number) < 8:
        return env['res.partner']
    tail = number[-8:]
    domain = [('phone', 'ilike', tail)]
    if 'x_namlah_wa_phone' in env['res.partner']._fields:
        domain = ['|', *domain, ('x_namlah_wa_phone', 'ilike', tail)]
    candidates = env['res.partner'].sudo().search(domain, limit=20)
    for partner in candidates:
        for attr in ('x_namlah_wa_phone', 'phone'):
            if _wa_phone_number(getattr(partner, attr, False)) == number:
                return partner
    return env['res.partner']


def _wa_mark_queued(log, actor, reason, note=None):
    """Fallback tanpa pengiriman: tandai antrean bila didukung, selalu audit.

    Model standar hanya punya state sent/skipped/failed. Bila tidak ada state
    'pending'/'queued', status asli dipertahankan dan alasan dicatat — jangan
    pernah mengklaim pesan terkirim.
    """
    fields = log._fields
    choices = _wa_state_choices(log.env)
    target = 'pending' if 'pending' in choices else 'queued' if 'queued' in choices else None
    state_field = 'state' if 'state' in fields else ('x_status' if 'x_status' in fields else None)
    vals = {}
    if target and state_field:
        vals[state_field] = target
    audit = f'Retry WhatsApp: {reason}'
    if note:
        audit += f' · catatan: {str(note).strip()[:160]}'
    note_field = next((name for name in _WA_NOTE_FIELDS if name in fields), None)
    if note_field:
        vals[note_field] = audit[:250]
    if vals:
        log.sudo().write(vals)
    _wa_audit(log, actor, audit)
    return target or _to_str(getattr(log, 'state', False))


class NamlahAdminApi(http.Controller):

    @namlah_route('/api/admin/stats', type='http', auth='none', methods=['GET'], csrf=False, peran=['admin', 'ratu'], scope=['global'])
    def admin_stats(self, **_):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh membuka statistik.')
        env = service_env()
        today = datetime.now().replace(hour=0, minute=0, second=0)

        semut = env['res.partner'].sudo().search_count([('x_namlah_semut_id', '!=', False), ('x_namlah_semut_id', '!=', '')])
        pending = env['x_namlah.product.submission'].sudo().search_count([('x_status', '=', 'pending')])

        from odoo.fields import Datetime
        today_str = Datetime.to_string(today)
        orders_today = env['sale.order'].sudo().search([('date_order', '>=', today_str)])
        order_val_today = sum(float(o.amount_total or 0) for o in orders_today)

        tugas = env['project.task'].sudo().search_count([
            ('user_ids', 'in', [actor['uid']]),
            ('stage_id.fold', '=', False),
        ])

        # Koloni terdaftar (tetap supaya admin tahu puluhan koloni ada)
        koloni_terdaftar = env['res.partner'].sudo().search_count([('x_namlah_is_koloni', '=', True)])

        return json_ok({
            'semutTerdaftar': semut,
            'menungguValidasi': pending,
            'orderHariIni': len(orders_today),
            'orderNilaiHariIni': round(order_val_today, 2),
            'tugasSaya': tugas,
            'koloniTerdaftar': koloni_terdaftar,
        })

    @namlah_route('/api/whatsapp/logs', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def whatsapp_logs(self, limit=50, koloniCode=None, **_):
        actor = get_actor()
        if not actor or not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh membuka log WhatsApp.')
        env = service_env()
        try:
            limit = min(max(int(limit or 50), 1), 200)
        except (TypeError, ValueError):
            limit = 50

        domain = []
        # Scope: Reko admin = filter koloni-nya; Institute = lihat semua
        koloni = (koloniCode or '').strip()
        if koloni:
            domain.append(('koloni_code', '=', koloni))

        rows = env['x_namlah.whatsapp.message'].sudo().search(domain, order='create_date desc, id desc', limit=limit)
        out = []
        for r in rows:
            out.append({
                'id': r.id,
                'name': r.name or '',
                'state': r.state or '',
                'error': r.error or '',
                'phone': r.phone or '',
                'partnerName': r.partner_id.name if r.partner_id else '',
                'koloniCode': _to_str(r.koloni_code),
                'resModel': r.res_model or '',
                'resId': r.res_id or 0,
                'date': r.create_date.strftime('%Y-%m-%d %H:%M:%S') if r.create_date else '',
            })
        return json_ok({'logs': out, 'total': len(out)})

    # ---------------------------------------------------------- retry log
    @namlah_route('/api/whatsapp/logs/<int:log_id>/retry', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def whatsapp_log_retry(self, log_id):
        actor = get_actor()
        if not _wa_guard(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh mengelola log WhatsApp.')

        body = read_json_body()
        note = str(body.get('note') or '').strip()
        env = service_env()
        log = env[_WA_LOG_MODEL].sudo().browse(log_id).exists()
        if not log:
            return json_error(404, 'Log WhatsApp tidak ditemukan.')
        denied = _wa_log_scope_error(actor, log)
        if denied is not None:
            return denied
        if log.state not in ('failed', 'skipped'):
            return json_error(400, 'Hanya log gagal/dilewati yang bisa dicoba ulang.')

        # Pakai sender resmi: ia menulis log baru + chatter dan tidak pernah
        # mengklaim "sent" bila gateway dry-run / gagal / opt-out.
        partner = log.partner_id or _wa_partner_by_phone(env, log.phone)
        if partner and _to_str(log.body):
            try:
                from odoo.addons.namlah_whatsapp.services.whatsapp_sender import send_whatsapp
                sent_logs = send_whatsapp(
                    env, partner, log.body,
                    res_model=log.res_model or False,
                    res_id=log.res_id or 0,
                    koloni_code=log.koloni_code or False,
                )
                new_log = sent_logs[:1] if sent_logs else env[_WA_LOG_MODEL]
                status = _to_str(new_log.state) or 'failed'
                reason = (
                    f'dicoba ulang → {status} (log #{new_log.id})'
                    if new_log else 'dicoba ulang tetapi log baru tidak terbentuk'
                )
                if note:
                    reason += f' · catatan: {note[:160]}'
                _wa_audit(log, actor, reason)
                if new_log and note:
                    new_log.sudo().write({'error': (new_log.error or '')[:180] + f' | retry note: {note[:48]}'})
                return json_ok({
                    'id': log.id,
                    'retryLogId': new_log.id if new_log else None,
                    'status': status,
                    'error': _to_str(new_log.error) if new_log else 'retry gagal',
                })
            except ImportError:
                return json_error(501, 'Pengirim WhatsApp belum terpasang di instalasi ini.')
            except Exception as err:
                _logger.exception('whatsapp retry gagal untuk log %s', log.id)
                status = _wa_mark_queued(log, actor, 'gagal memanggil pengirim WhatsApp', note=note)
                return json_ok({'id': log.id, 'status': status, 'queued': True, 'error': str(err) or 'retry gagal'})

        # Tidak ada partner/isi pesan yang bisa dipakai ulang dengan aman.
        status = _wa_mark_queued(
            log, actor, 'tidak ada partner/isi pesan untuk retry otomatis', note=note,
        )
        return json_ok({'id': log.id, 'status': status, 'queued': True})

    # ---------------------------------------------------------- update log
    @namlah_route('/api/whatsapp/logs/<int:log_id>', type='http', auth='none', methods=['PATCH'], csrf=False, peran=['member'], scope=['koloni'])
    def whatsapp_log_update(self, log_id):
        actor = get_actor()
        if not _wa_guard(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh mengelola log WhatsApp.')

        body = read_json_body()
        env = service_env()
        log = env[_WA_LOG_MODEL].sudo().browse(log_id).exists()
        if not log:
            return json_error(404, 'Log WhatsApp tidak ditemukan.')
        denied = _wa_log_scope_error(actor, log)
        if denied is not None:
            return denied

        fields = log._fields
        vals = {}
        if 'status' in body or 'state' in body:
            raw_status = body.get('status', body.get('state'))
            status = _to_str(raw_status).lower()
            if status not in _wa_state_choices(env):
                return json_error(400, f'Status "{status}" tidak dikenal.')
            state_field = 'state' if 'state' in fields else ('x_status' if 'x_status' in fields else None)
            if state_field:
                vals[state_field] = status
        if 'note' in body:
            note = str(body.get('note') or '').strip()[:250]
            note_field = next((name for name in _WA_NOTE_FIELDS if name in fields), None)
            if note_field:
                vals[note_field] = note
            _wa_audit(log, actor, f'catatan diperbarui: {note[:160]}' if note else 'catatan dikosongkan')

        if vals:
            try:
                log.write(vals)
            except Exception as err:
                _logger.exception('whatsapp log update gagal untuk log %s', log.id)
                return json_error(400, str(err) or 'Gagal memperbarui log WhatsApp.')
        return json_ok({'ok': True, 'id': log.id, 'status': _to_str(log.state)})

    # ---------------------------------------------------------- delete log
    @namlah_route('/api/whatsapp/logs/<int:log_id>', type='http', auth='none', methods=['DELETE'], csrf=False, peran=['member'], scope=['koloni'])
    def whatsapp_log_delete(self, log_id):
        actor = get_actor()
        if not _wa_guard(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh mengelola log WhatsApp.')

        env = service_env()
        log = env[_WA_LOG_MODEL].sudo().browse(log_id).exists()
        if not log:
            return json_error(404, 'Log WhatsApp tidak ditemukan.')
        denied = _wa_log_scope_error(actor, log)
        if denied is not None:
            return denied

        # Model ini tidak punya field `active` (hanya mail.thread), jadi tidak
        # bisa diarsipkan — hapus record log sesuai kapabilitas model.
        try:
            log.unlink()
        except Exception as err:
            _logger.exception('whatsapp log delete gagal untuk log %s', log_id)
            return json_error(400, str(err) or 'Gagal menghapus log WhatsApp.')
        _logger.info('whatsapp log %s dihapus oleh uid=%s', log_id, actor.get('uid'))
        return json_ok({'ok': True})

    # ---------------------------------------------------------- manual send
    @namlah_route('/api/whatsapp/send', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def whatsapp_send(self):
        actor = get_actor()
        if not _wa_guard(actor):
            return json_error(403, 'Hanya Ratu/admin yang boleh mengirim WhatsApp manual.')

        body = read_json_body()
        phone = str(body.get('phone') or '').strip()
        message = str(body.get('message') or '').strip()
        if len(_wa_phone_number(phone)) < 8:
            return json_error(400, 'Nomor WhatsApp tidak valid (minimal 8 digit).')
        if not message:
            return json_error(400, 'Isi pesan wajib diisi.')

        koloni_code = str(body.get('koloniCode') or '').strip() or (actor.get('koloniCode') or '').strip()
        if not is_admin(actor) and koloni_code and koloni_code != (actor.get('koloniCode') or '').strip():
            return json_error(403, 'Anda tidak memiliki akses ke koloni ini.')

        try:
            from odoo.addons.namlah_whatsapp.services.whatsapp_sender import send_whatsapp
        except ImportError:
            return json_error(501, 'Pengirim WhatsApp belum terpasang di instalasi ini — tidak ada pengiriman yang dilakukan.')

        env = service_env()
        partner = _wa_partner_by_phone(env, phone)
        if not partner:
            # Nomor baru: buat partner minimal agar seluruh kirim tetap lewat
            # sender resmi (log + chatter + aturan opt-in/dry-run dipertahankan).
            try:
                vals = {'name': phone, 'phone': phone}
                if 'x_namlah_koloni_code' in env['res.partner']._fields and koloni_code:
                    vals['x_namlah_koloni_code'] = koloni_code
                if 'x_namlah_wa_phone' in env['res.partner']._fields:
                    vals['x_namlah_wa_phone'] = phone
                partner = env['res.partner'].sudo().create(vals)
            except Exception as err:
                _logger.exception('whatsapp send: gagal menyiapkan partner tujuan')
                return json_error(400, str(err) or 'Nomor tujuan tidak dapat disiapkan.')

        try:
            logs = send_whatsapp(
                env, partner, message,
                res_model=False, res_id=0,
                koloni_code=koloni_code or False,
            )
        except Exception as err:
            _logger.exception('whatsapp send gagal untuk uid=%s', actor.get('uid'))
            return json_error(502, str(err) or 'Pengiriman WhatsApp gagal.')

        log = logs[:1] if logs else env[_WA_LOG_MODEL]
        if log:
            _wa_audit(log, actor, 'kirim manual lewat API')
        status = _to_str(log.state) or 'failed'
        return json_ok({
            'id': log.id if log else None,
            'logId': log.id if log else None,
            'status': status,
            'error': _to_str(log.error) if log else 'log tidak terbentuk',
        })
