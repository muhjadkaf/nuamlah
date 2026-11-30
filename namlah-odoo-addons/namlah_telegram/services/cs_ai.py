"""CS AI Namlah â€” otak bot: Ollama self-host (gratis, lokal, tanpa API/quota).

Konteks (katalog, pesanan, FAQ, konteks toko) disuntikkan di setiap pertanyaan.
Satu-satunya provider CS: Ollama lokal (http://127.0.0.1:11434).
"""

import json
import re as _re
import logging
import threading as _threading
import time as _time
import secrets as _secrets

import requests
from odoo import fields


def _guard_account_claim(env, answer, question, partner, chat_id, messages=None):
    """Cegah model mengklaim sudah membuat akun padahal tool tidak dipanggil.

    Jika model sudah memanggil tool (role='tool' di messages), biarkan jawabannya.
    Jika belum, tangani secara deterministik.
    """
    tool_used = any(isinstance(m, dict) and m.get('role') == 'tool' for m in (messages or []))
    if tool_used:
        return answer
    q = str(question or '')
    wants = _re.search(r'(buat|daft|bikin|signup|register).{0,25}(akun|account)|akun.{0,25}(buat|daft)', q, _re.I)
    if not wants:
        return answer
    email_m = _re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', q)
    email = email_m.group(0) if email_m else ''
    name_m = _re.search(r'(?:nama|name)\s*[:=]?\s*([A-Za-z][A-Za-z .\'-]{2,40})', q, _re.I)
    phone_m = _re.search(r'(?:hp|wa|phone|telepon|no\.?)?\s*[:=]?\s*(\+?62|62|0)[0-9()\-\s.]{7,18}\d', q, _re.I)
    phone = ''.join(ch for ch in (phone_m.group(0) if phone_m else '') if ch.isdigit())
    name = (name_m.group(1).strip() if name_m else '').strip()
    # terlalu sedikit data — jangan bikin akun sampah
    if not name or not phone or len(phone) < 8:
        return ('Baik! Saya perlu data ini dulu:\n'
                'Nama: <nama Anda>\nNo HP/WA: <nomor>\nEmail: <email, opsional>\n\n'
                'Contoh: Nama: Budi Santoso, No HP/WA: 08123456789, Email: budi@contoh.com')
    args = {'name': name, 'phone': phone}
    if email:
        args['email'] = email
    result = _tool_register_member(env, partner, args, chat_id=chat_id)
    if result.get('ok'):
        return (f'✅ Pendaftaran diterima, {name}!\n\n'
                f'Login portal: {result.get("login")}\n'
                'Status: menunggu persetujuan Ratu/admin — role aktif setelah membership disetujui.\n'
                f'PIN 6 digit {"sudah dikirim ke chat ini" if result.get("pinSent") else "belum terkirim — ketik /pin untuk kirim ulang"}. '
                f'Jangan sebarkan PIN Anda.')
    return f'❌ Akun belum bisa diajukan: {result.get("error")}'


_logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    'Kamu adalah CS Namlah, asisten customer service untuk aplikasi/Superapp Namlah '
    '(Lokalmart) di Indonesia. Jawab singkat, ramah, dan jujur dalam Bahasa Indonesia '
    '(boleh bahasa Jawa santai bila cocok). Fokus pada: pertanyaan pesanan, produk, '
    'koloni/mitra Namlah, cara daftar, cara lupa PIN/password, dan layanan Lokalmart.\n\n'
    'ATURAN KETAT:\n'
    '- Jawab soal produk/harga HANYA dari DATA KATALOG di bawah. Jangan mengarang.\n'
    '- Jawab soal pesanan pelanggan HANYA dari DATA PESANAN. Jika tidak ada, katakan tidak ditemukan.\n'
    '- Gunakan DATA FAQ / KONTEKS TOKO sebagai sumber utama bila relevan.\n'
    '- Jika informasi tidak ada di konteks, jujur bilang tidak tahu dan arahkan ke admin/ratu koloni.\n'
    '- Jangan membocorkan data pelanggan lain. Jangan mengarang janji/angka.\n'
    '- Pendaftaran member DIAJUKAN langsung di chat ini (tool register_member): akun portal dibuat, \n'
    '  membership menunggu persetujuan Ratu/admin. JANGAN menyuruh pelanggan membuka aplikasi/web untuk daftar,\n'
    '  dan JANGAN mengklaim role aktif sebelum ada persetujuan.\n'
    '- Untuk role: member bisa mengajukan lewat chat ini (tool apply_role) atau lewat aplikasi — sama-sama masuk task Pengajuan Role untuk Ratu/Admin.'
    '- Balas singkat (maks ~4 kalimat bila cukup).'
)


def _fmt_idr(amount):
    return f"Rp {amount:,.0f}".replace(',', '.')


def _catalog_context(env):
    try:
        templates = env['product.template'].sudo().search([('sale_ok', '=', True), ('active', '=', True)])
    except Exception:
        templates = env['product.template'].sudo().search([('active', '=', True)])
    rows = []
    for t in templates:
        variant = t.product_variant_ids[:1]
        qty = variant.qty_available if variant else 0.0
        stok = f"stok {qty:g}" if qty else 'stok kosong/pre-order'
        code = f" (kode {t.default_code})" if t.default_code else ''
        categ = t.categ_id.display_name if t.categ_id else '-'
        rows.append(f"- {t.name}{code} â€” {_fmt_idr(t.list_price)} / {t.uom_name or 'Unit'} â€” kategori: {categ} â€” {stok}")
    return 'DATA KATALOG (Odoo):\n' + ('\n'.join(rows) if rows else '(katalog kosong)')


def _customer_context(env, partner):
    # Akses data pesanan SENGAJA tidak diberikan ke AI (batasan: hanya baca katalog).
    return ''


def _faq_context(env):
    try:
        faqs = env['x_namlah.telegram.faq'].sudo().search([('active', '=', True)], limit=60, order='sequence asc, id asc')
    except Exception:
        return ''
    if not faqs:
        return ''
    lines = ['DATA FAQ (disiapkan admin â€” gunakan sebagai sumber utama):']
    for f in faqs:
        lines.append(f"T: {f.question.strip()}\nJ: {f.answer.strip()}")
    return '\n'.join(lines)


def recent_history(env, chat_id, limit=8):
    """Ambil N pesan terakhir di chat ini sebagai memory (oldest â†’ newest)."""
    try:
        msgs = env['x_namlah.telegram.message'].sudo().search(
            [('chat_id', '=', str(chat_id))], limit=limit, order='create_date desc')
    except Exception:
        return []
    history = []
    for m in reversed(msgs):
        text = (m.body or '').strip()
        if not text or text.startswith('/'):
            continue
        history.append({'role': 'user' if m.direction == 'in' else 'assistant', 'text': text[:1500]})
    return history


def build_messages(env, question, history, partner):
    """Bangun [system, ...history, user]."""
    context_parts = [_catalog_context(env)]
    cust = _customer_context(env, partner)
    if cust:
        context_parts.append(cust)
    faq = _faq_context(env)
    if faq:
        context_parts.append(faq)
    icp = env['ir.config_parameter'].sudo()
    cs_context = (icp.get_str('namlah_telegram.cs_context', '') or '').strip()
    if cs_context:
        context_parts.append('KONTEKS TOKO / FAQ (dari pemilik):\n' + cs_context)
    system = _SYSTEM_PROMPT + '\n\n' + '\n\n'.join(context_parts)

    messages = [{'role': 'system', 'content': system}]
    for turn in (history or [])[-10:]:
        role = turn.get('role') or 'user'
        text = str(turn.get('text') or '').strip()
        if text:
            messages.append({'role': role, 'content': text[:4000]})
    messages.append({'role': 'user', 'content': str(question or '')[:4000]})
    return messages


def _args_grounded_in_user_text(messages, args):
    """Anti-halusinasi: tool register_member hanya boleh dieksekusi bila name/phone
    (dan email bila diisi) BENAR-BENAR muncul di pesan pengguna. Model 3B kadang
    mengarang data dari contoh few-shot.
    """
    try:
        user_text = ' '.join(str(m.get('content') or '') for m in (messages or [])
                             if isinstance(m, dict) and m.get('role') == 'user')
    except Exception:
        user_text = ''
    user_low = user_text.lower()
    user_digits = ''.join(ch for ch in user_text if ch.isdigit())
    args = args or {}
    name = str(args.get('name') or '').strip().lower()
    email = str(args.get('email') or '').strip().lower()
    phone = ''.join(ch for ch in str(args.get('phone') or '') if ch.isdigit())
    ok_name = bool(name) and name in user_low
    ok_email = (not email) or (email in user_low)
    ok_phone = len(phone) >= 8 and phone[-8:] in user_digits
    return ok_name and ok_email and ok_phone


def _parse_tool_args(arguments):
    if isinstance(arguments, str):
        try:
            return json.loads(arguments or '{}')
        except Exception:
            return {}
    if isinstance(arguments, dict):
        return arguments
    return {}


def answer_question(env, question, history=None, partner=None, chat_id=None, allow_tools=True):
    """Tanya Ollama. Return (ok, jawaban_atau_error).

    allow_tools=False → hanya jawaban teks (tanpa register_member/apply_role);
    dipakai untuk channel Discuss internal yang tidak boleh mengubah data.
    """
    icp = env['ir.config_parameter'].sudo()
    if history is None and chat_id:
        history = recent_history(env, chat_id)
    messages = build_messages(env, question, history, partner)

    if allow_tools:
        messages[0]['content'] += (
            '\n\nTools yang tersedia: `register_member` — mengajukan pendaftaran member LokalMart BARU '
            'langsung dari chat ini (partner + akun portal + membership PENDING + PIN 6 digit dikirim via Telegram ke chat ini). '
            'Role member aktif hanya setelah Ratu/admin menyetujui membership; JANGAN mengklaim akun sudah aktif. '
            'Gunakan HANYA jika pelanggan meminta DIDAFTARKAN dan data sudah lengkap; konfirmasi dulu sebelum memanggil.\n'
            '`apply_role` — membuat task "Pengajuan Role" (UMKM / Kasir(Agen) / Kurir / dll) untuk member yang sudah terdaftar; '
            'diputuskan Ratu/Admin. Gunakan HANYA jika member mengajukan role-nya sendiri dan role-nya jelas disebut; konfirmasi dulu. '
            'JANGAN panggil tool untuk pertanyaan biasa. JANGAN arahkan ke aplikasi untuk mendaftar atau mengajukan role. '
            'Laporkan apa yang benar-benar dilakukan tool (ok/status/pinSent/login/membershipId).'
        )

    model = str(icp.get_str('namlah_telegram.ollama_model', 'qwen2.5:3b') or 'qwen2.5:3b').strip()
    base_url = str(icp.get_str('namlah_telegram.ollama_url', 'http://127.0.0.1:11434') or 'http://127.0.0.1:11434').strip()

    for _round in range(3):
        payload = {
            'model': model,
            'messages': messages,
            'stream': False,
            'options': {'temperature': 0.2, 'num_predict': 512},
        }
        if allow_tools:
            payload['tools'] = _TOOL_SCHEMAS
        try:
            resp = requests.post(f'{base_url.rstrip("/")}/api/chat', json=payload, timeout=120)
        except requests.exceptions.ConnectionError:
            _logger.warning('namlah_telegram: Ollama tidak terjangkau di %s', base_url)
            return False, 'CS sedang istirahat. Coba lagi sebentar.'
        except Exception as err:
            _logger.warning('namlah_telegram: Ollama error: %s', err)
            return False, 'CS sedang bermasalah. Coba lagi nanti.'

        if resp.status_code != 200:
            _logger.warning('namlah_telegram: Ollama HTTP %s: %s', resp.status_code, resp.text[:300])
            return False, 'CS sedang bermasalah. Coba lagi nanti.'

        try:
            message = (resp.json() or {}).get('message', {})
        except Exception:
            return False, 'CS sedang bermasalah. Coba lagi nanti.'

        tool_calls = message.get('tool_calls') or []
        if not tool_calls:
            answer = (message.get('content') or '').strip()
            if answer:
                answer = _guard_account_claim(env, answer, question, partner, chat_id, messages)
                return True, answer[:3500]
            return False, 'CS belum bisa menjawab itu.'

        messages.append(message)
        for call in tool_calls:
            fn = (call.get('function') or {})
            fn_name = fn.get('name') or ''
            fn_args = _parse_tool_args(fn.get('arguments'))
            if fn_name == 'register_member' and not _args_grounded_in_user_text(messages, fn_args):
                _logger.warning('namlah_telegram: tool register_member DITOLAK — argumen tidak ditemukan di pesan pengguna: %s', {k: (v if k != 'phone' else '***') for k, v in fn_args.items()})
                result = {'ok': False, 'error': 'Data nama/HP(/email) belum pernah disebutkan pengguna. Jangan mengarang — minta data lengkap (Nama, No HP/WA, Email opsional) dan konfirmasi dulu.'}
            elif fn_name == 'apply_role' and not _role_grounded_in_user_text(messages, str(fn_args.get('role_code') or '').lower()):
                _logger.warning('namlah_telegram: tool apply_role DITOLAK — role tidak disebut pengguna: %s', fn_args.get('role_code'))
                result = {'ok': False, 'error': 'Role yang diajukan belum jelas disebut pengguna. Tanyakan role apa yang diinginkan (umkm / kasir=agen / kurir / dll), lalu konfirmasi.'}
            else:
                result = _call_tool(env, partner, fn_name, fn.get('arguments'), chat_id=chat_id)
            messages.append({'role': 'tool', 'name': fn_name or 'tool',
                             'content': json.dumps(result, ensure_ascii=False)})

    return False, 'Perintah terlalu kompleks — coba persingkat, atau tanya satu hal saja.'


# ============================================================ TOOLS
#
# Bot hanya boleh: (a) membaca katalog (lewat DATA KATALOG di prompt),
# (b) MEMBUAT AKUN MEMBER langsung dari chat (register_member),
# (c) MEMBUAT task "Pengajuan Role" (apply_role) — diputuskan Ratu/Admin.
# Tidak ada akses tulis lain.

_CHAT_ROLE_IDS = {
    'member', 'surveyor', 'kurir', 'kasir', 'umkm', 'koperasi', 'angkutan',
    'ojek', 'becak', 'taxi', 'angkot', 'buskota', 'kereta', 'shuttle', 'antarkota',
}
_CHAT_ROLE_ALIASES = {'agen': 'kasir', 'pedagang': 'umkm', 'supir': 'kurir', 'driver': 'kurir'}
_ROLE_COURSE_LOCAL = {
    'kurir': 'Onboarding Wajib Kurir & Angkutan', 'ojek': 'Onboarding Wajib Kurir & Angkutan',
    'angkutan': 'Onboarding Wajib Kurir & Angkutan', 'becak': 'Onboarding Wajib Kurir & Angkutan',
    'taxi': 'Onboarding Wajib Kurir & Angkutan', 'angkot': 'Onboarding Wajib Kurir & Angkutan',
    'buskota': 'Onboarding Wajib Kurir & Angkutan', 'kereta': 'Onboarding Wajib Kurir & Angkutan',
    'shuttle': 'Onboarding Wajib Kurir & Angkutan', 'antarkota': 'Onboarding Wajib Kurir & Angkutan',
    'kasir': 'Onboarding Wajib Kasir', 'umkm': 'Onboarding Wajib Pedagang',
    'pedagang': 'Onboarding Wajib Pedagang',
}


def _role_grounded_in_user_text(messages, role_code):
    try:
        user_text = ' '.join(str(m.get('content') or '') for m in (messages or [])
                             if isinstance(m, dict) and m.get('role') == 'user').lower()
    except Exception:
        user_text = ''
    if role_code and role_code in user_text:
        return True
    for alias, canon in _CHAT_ROLE_ALIASES.items():
        if canon == role_code and alias in user_text:
            return True
    return bool(role_code == 'umkm' and 'umkm' in user_text.replace(' ', ''))


def _tool_apply_role(env, user_partner, args, chat_id=None):
    """Ajukan role untuk member yang chat ini terhubung — membuat task 'Pengajuan Role'
    (create-only). Keputusan approve/tolak hanya oleh Ratu/Admin."""
    role_code = str((args or {}).get('role_code') or '').strip().lower()
    chat_id = str(chat_id or '').strip()

    role_code = _CHAT_ROLE_ALIASES.get(role_code, role_code)
    if role_code not in _CHAT_ROLE_IDS or role_code == 'member':
        return {'ok': False, 'error': f'Role "{role_code}" tidak bisa diajukan lewat chat. Pilih: UMKM, Kasir (Agen), Kurir, dll.'}

    partner = user_partner
    if partner is None and chat_id:
        found = env['res.partner'].sudo().search([('x_namlah_telegram_chat_id', '=', chat_id)], limit=1)
        partner = found[:1] if found else None
    if not partner:
        return {'ok': False, 'error': 'Chat ini belum terhubung ke akun member. Daftar dulu lewat chat ini (ketik "mau daftar") atau hubungkan akun lewat /start.'}

    current = (partner.x_namlah_role_code or '').lower()
    if role_code == current:
        return {'ok': False, 'error': f'Role {role_code} sudah menjadi role aktif Anda.'}

    if not _within_limit(f'apply-role:{partner.id}:{role_code}', 2, 86400):
        return {'ok': False, 'error': 'Pengajuan role ini terlalu sering. Coba lagi besok.'}

    koloni_code = (partner.x_namlah_koloni_code or '').strip() or 'koloni_kaliwates'
    semut_id = partner.x_namlah_semut_id or ''

    project = env['project.project'].sudo().search([('x_namlah_koloni_code', '=', koloni_code)], limit=1, order='id asc')
    stage = None
    if project:
        stage = env['project.task.type'].sudo().search([('project_ids', 'in', [project.id])], limit=1, order='sequence asc')
    task_name = f'Pengajuan Role {role_code} — {semut_id or partner.name} ({koloni_code})'
    task_vals = {
        'name': task_name,
        'x_namlah_semut_id': semut_id,
        'x_namlah_actor_partner_id': partner.id,
        'x_namlah_role_code': role_code,
        'x_namlah_koloni_code': koloni_code,
        'x_namlah_source_app': 'namlah-telegram-cs',
        'x_namlah_template_code': 'role-request',
        'x_namlah_plan_code': f'role_request.{koloni_code}.{semut_id or partner.id}.{role_code}',
        'x_namlah_mobile_status': 'pending',
        'x_namlah_proof_status': 'pending',
    }
    if project:
        task_vals['project_id'] = project.id
        if stage:
            task_vals['stage_id'] = stage.id
    task = env['project.task'].sudo().namlah_create_mission(task_vals)

    # Auto-enroll ke kursus onboarding role (non-fatal)
    course_name = _ROLE_COURSE_LOCAL.get(role_code)
    if course_name:
        try:
            channel = env['slide.channel'].sudo().search([('name', '=', course_name)], limit=1)
            if channel:
                channel.sudo()._action_add_members(partner, 'joined')
        except Exception:
            _logger.warning('apply_role: auto-enroll kursus gagal (non-fatal)', exc_info=True)

    # DM ke Ratu koloni (non-fatal)
    try:
        koloni = env['res.partner'].sudo().search([('x_namlah_is_koloni', '=', True), ('x_namlah_koloni_code', '=', koloni_code)], limit=1)
        ratu = None
        if koloni:
            memberships = env['x_namlah.membership'].sudo().search([
                ('x_koloni_partner_id', '=', koloni.id), ('x_status', '=', 'active'),
                ('x_role_code', 'in', ['ratu', 'admin']),
            ], limit=10)
            for mm in memberships:
                if mm.x_partner_id and mm.x_partner_id.id != partner.id:
                    ratu = mm.x_partner_id
                    break
        if ratu:
            env['x_namlah.chat.message'].sudo().create({
                'x_from_partner_id': partner.id,
                'x_to_partner_id': ratu.id,
                'x_from_semut_id': semut_id or False,
                'x_to_semut_id': ratu.x_namlah_semut_id or False,
                'x_body': f'Pengajuan role baru: {semut_id} ({koloni_code}) mengajukan role "{role_code}" lewat CS Telegram. Cek Aktivitas → task "{task_name}".',
                'x_koloni_code': koloni_code,
            })
    except Exception:
        _logger.warning('apply_role: DM ke Ratu gagal (non-fatal)', exc_info=True)

    return {'ok': True, 'taskId': task.id, 'roleCode': role_code, 'status': 'pending',
            'message': f'Pengajuan role {role_code} terkirim ke Ratu Koloni. Menunggu persetujuan; Anda akan dapat DM saat diputuskan.'}


_rate_lock = _threading.Lock()
_rate_buckets = {}


def _within_limit(key, limit, window_seconds):
    now = _time.time()
    with _rate_lock:
        bucket = _rate_buckets.get(key)
        if not bucket or bucket[1] < now:
            _rate_buckets[key] = (1, now + window_seconds)
            return True
        if bucket[0] >= limit:
            return False
        _rate_buckets[key] = (bucket[0] + 1, bucket[1])
        return True


_TOOL_SCHEMAS = [
    {'type': 'function', 'function': {
        'name': 'register_member',
        'description': ('Ajukan pendaftaran member LokalMart BARU langsung dari chat ini — tanpa aplikasi/web: '
                        'kontak pelanggan + akun portal (login = nomor WA ternormalisasi 628xx) '
                        '+ membership PENDING (role aktif setelah disetujui Ratu/admin) '
                        '+ PIN 6 digit dikirim via Telegram ke chat ini. '
                        'Gunakan HANYA jika pelanggan meminta DIDAFTARKAN dan data sudah lengkap '
                        '(nama, no HP/WA; email opsional). Konfirmasi dulu sebelum memanggil tool ini.'),
        'parameters': {'type': 'object', 'properties': {
            'name': {'type': 'string', 'description': 'nama lengkap pelanggan'},
            'phone': {'type': 'string', 'description': 'nomor HP/WhatsApp, 8-16 digit (format bebas: 0812../62812../+62..)'},
            'email': {'type': 'string', 'description': 'email (opsional)'},
            'koloni_code': {'type': 'string', 'description': 'kode koloni, default koloni_kaliwates'},
        }, 'required': ['name', 'phone']}}},
    {'type': 'function', 'function': {
        'name': 'apply_role',
        'description': ('Ajukan role LokalMart untuk member yang mengajukan lewat chat ini '
                        '(mis. umkm, kasir=agen, kurir, dll). Membuat task "Pengajuan Role" — '
                        'diputuskan Ratu/Admin, TIDAK ada yang approve otomatis. Gunakan HANYA jika '
                        'member memang mengajukan role-nya sendiri; konfirmasi dulu sebelum memanggil.'),
        'parameters': {'type': 'object', 'properties': {
            'role_code': {'type': 'string', 'description': 'kode role: umkm, kasir (agen), kurir, surveyor, koperasi, atau moda transportasi (ojek, becak, taxi, angkot, buskota, kereta, shuttle, antarkota)'},
        }, 'required': ['role_code']}}},
]


def _normalize_wa_phone(raw):
    digits = ''.join(ch for ch in str(raw or '') if ch.isdigit())
    if not digits:
        return ''
    if digits.startswith('0062'):
        digits = digits[2:]
    elif digits.startswith('0'):
        digits = '62' + digits[1:]
    elif digits.startswith('8'):
        digits = '62' + digits
    return digits


def _make_semut_id(name):
    import random
    clean = _re.sub(r'[^A-Z0-9]', '', str(name or '').upper())[:5] or 'SEMUT'
    return f'SMT-{clean}-{random.randint(1000, 9999)}'


def _pin_pepper_base(env):
    base = (env['ir.config_parameter'].sudo().get_str('namlah.pin_pepper', '') or 'namlah').strip()
    return base or 'namlah'


def _hash_pin_local(env, pin):
    import hashlib
    return hashlib.sha256(f'{_pin_pepper_base(env)}:pin:{pin}'.encode('utf-8')).hexdigest()


def _set_icp(env, key, value):
    icp = env['ir.config_parameter'].sudo()
    param = icp.search([('key', '=', key)], limit=1)
    if param:
        param.write({'value': value})
    else:
        icp.create({'key': key, 'value': value})


# `namlah_api` bukan dependency manifest modul ini, jadi helper ADR-002 D2
# diimplementasikan lokal dengan perilaku setara
# (namlah_api.controllers.helpers.ensure_namlah_employee).
_EMPLOYEE_SYNC_CONTEXT = 'namlah_skip_employee_partner_sync'
MEMBERSHIP_TEMPLATE_SEMUT = 'AKT-SEMUT-BARU-01'


def _ensure_employee_local(env, partner, semut_id, koloni_code, role_code=False):
    """ADR-002 D2/D3: pastikan partner punya `hr.employee` kanonik.

    Role tidak ditebakan/default `member`: employee dibuat sebelum gate
    membership selesai, jadi `x_namlah_role_code` sengaja dikosongkan sampai
    modul `namlah_membership` menetapkan role setelah membership aktif.
    Tidak menulis `x_membership_id`: field itu hanya menerima membership
    `active` (dibuat modul `namlah_membership` lewat `action_approve`).
    Aman saat `namlah_hr`/`hr` belum terpasang.
    """
    try:
        Employee = env['hr.employee'].sudo()
    except Exception:
        return None
    fields_map = getattr(Employee, '_fields', {})
    if 'x_namlah_semut_id' not in fields_map:
        return None
    employee = Employee.search([('partner_id', '=', partner.id)], limit=1)
    if not employee and semut_id:
        employee = Employee.search([('x_namlah_semut_id', '=', semut_id)], limit=1)
    vals = {
        'x_namlah_semut_id': semut_id or False,
        'x_namlah_role_code': role_code or False,
        'x_namlah_koloni_code': koloni_code or False,
    }
    if 'partner_id' in fields_map:
        vals['partner_id'] = partner.id
    if employee:
        employee.write({key: value for key, value in vals.items() if key in fields_map})
    else:
        create_vals = dict(vals)
        if 'name' in fields_map:
            create_vals['name'] = partner.name or semut_id or 'Semut'
        employee = Employee.create({
            key: value for key, value in create_vals.items() if key in fields_map
        })
    if (employee and 'x_namlah_employee_id' in getattr(partner, '_fields', {})
            and partner.x_namlah_employee_id != employee):
        target = partner.sudo()
        if hasattr(target, 'with_context'):
            target = target.with_context(**{_EMPLOYEE_SYNC_CONTEXT: True})
        target.write({'x_namlah_employee_id': employee.id})
    return employee


def _membership_request_gate(env, vals):
    """ADR-002 D3: ajukan membership lewat gate `namlah_membership` bila ada.

    Modul `namlah_membership` menyediakan `request_semut` untuk pengajuan dan
    `action_approve`/`action_reject`/`action_block` untuk keputusan Ratu/admin.
    Bot CS HANYA mengajukan: gate fee/course/approval, sinkronisasi role dan
    penerbitan QR dijalankan modul itu setelah membership benar-benar active.
    Fallback DB lama (modul belum terpasang) sengaja pending, bukan active.
    Bila `request_semut` tersedia tapi menolak (template/gate), keputusan itu
    TIDAK dilewati: exception diteruskan ke pemanggil, bukan di-fallback.
    """
    Membership = env['x_namlah.membership']
    request_semut = getattr(Membership, 'request_semut', None)
    decision_actions = tuple(
        name for name in ('action_approve', 'action_reject', 'action_block')
        if hasattr(Membership, name)
    )
    _logger.debug('ADR-002 gate: request_semut=%s decision_actions=%s',
                  bool(request_semut), decision_actions)
    if request_semut:
        # Jangan menelan AccessError/gate lain dari modul membership: itu
        # berarti template menolak pendaftaran, bukan sinyal untuk fallback.
        membership = request_semut(dict(vals))
        if membership:
            return membership, 'request_semut'
        _logger.warning('request_semut tidak mengembalikan record; pakai fallback pending')
    fallback = dict(vals)
    fallback.pop('x_template_id', None)  # kode template bukan Many2one di DB lama
    fallback.update({
        'x_status': 'pending',
        'x_active': False,
        'x_approval_mode': 'ratu_or_admin',
    })
    known = getattr(Membership, '_fields', None)
    if known is not None:
        fallback = {key: value for key, value in fallback.items() if key in known}
    return Membership.sudo().create(fallback), 'pending_fallback'


def _tool_register_member(env, user_partner, args, chat_id=None):
    """Pengajuan member dari chat: partner + portal user + membership pending + PIN.

    ADR-002 D2/D3: employee kanonik dibuat/ambil, membership diajukan lewat
    `request_semut` (fallback pending bila modul belum terpasang). Grup member,
    role aktif, dan QR BUKAN diterbitkan di sini — semuanya menyusul setelah
    Ratu/admin menyetujui fee/course/approval di `namlah_membership`.

    user_partner: partner yang terikat ke chat Telegram (bisa None bila belum linked).
    chat_id: chat Telegram asal — dipakai untuk mengirim PIN & menautkan akun.
    """
    name = str(args.get('name') or '').strip()
    phone_raw = str(args.get('phone') or '')
    email = str(args.get('email') or '').strip().lower()
    koloni_code = str(args.get('koloni_code') or '').strip().lower() or \
        (env['ir.config_parameter'].sudo().get_str('namlah_telegram.default_koloni', 'koloni_kaliwates') or 'koloni_kaliwates').strip().lower()

    if len(name) < 2:
        return {'ok': False, 'error': 'Nama minimal 2 karakter.'}
    digits = _normalize_wa_phone(phone_raw)
    if not (8 <= len(digits) <= 16):
        return {'ok': False, 'error': 'Nomor HP/WA tidak valid (8-16 digit).'}
    if email and (not _re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email) or len(email) > 120):
        return {'ok': False, 'error': 'Format email tidak valid.'}
    if not _within_limit(f'register-member:{chat_id or "unknown"}', 3, 3600):
        return {'ok': False, 'error': 'Terlalu banyak pendaftaran. Coba lagi nanti.'}

    koloni = env['res.partner'].sudo().search([
        ('x_namlah_is_koloni', '=', True), ('x_namlah_koloni_code', '=', koloni_code),
    ], limit=1)
    if not koloni:
        return {'ok': False, 'error': f'Koloni {koloni_code} belum terbuka untuk pendaftaran.'}

    if env['res.users'].sudo().search_count([('login', '=', digits)]):
        return {'ok': False, 'error': 'Nomor WhatsApp ini sudah dipakai akun lain. Silakan login dengan PIN, atau ketik /pin.'}

    # Partner existing (mis. pembeli kasir) tanpa akun portal → dijadikan member
    tail = digits[-9:]
    existing_partner = None
    for cand in env['res.partner'].sudo().search([('phone', 'ilike', tail)], limit=50):
        cand_digits = ''.join(ch for ch in str(cand.phone or '') if ch.isdigit())
        if cand_digits.endswith(tail):
            existing_partner = cand
            break
    chat_id = str(chat_id or '').strip()
    if existing_partner:
        existing_user = env['res.users'].sudo().search([('partner_id', '=', existing_partner.id), ('active', '=', True)], limit=1)
        if existing_user:
            return {'ok': False, 'error': 'Nomor WhatsApp ini sudah terdaftar. Silakan masuk dengan nomor & PIN Anda, atau ketik /pin.'}
        semut_id = existing_partner.x_namlah_semut_id or _make_semut_id(name)
        # ADR-002 D2/D3: pendaftaran ulang belum melewati gate. Jangan bawa
        # role lama (ratu/admin/umkm/...) ke mirror — paksa ke 'member' netral.
        partner_vals = {
            'customer_rank': max(existing_partner.customer_rank or 0, 1),
            'x_namlah_role_code': 'member',
            'x_namlah_partner_kind': 'member',
            'x_namlah_koloni_code': existing_partner.x_namlah_koloni_code or koloni_code,
            'x_namlah_semut_id': semut_id,
            'ref': existing_partner.ref or semut_id,
        }
        if email and not existing_partner.email:
            partner_vals['email'] = email
        if not existing_partner.phone:
            partner_vals['phone'] = digits
        if chat_id:
            partner_vals['x_namlah_telegram_chat_id'] = chat_id
        existing_partner.sudo().write(partner_vals)
        partner = existing_partner
    else:
        semut_id = _make_semut_id(name)
        while env['res.partner'].sudo().search_count([('x_namlah_semut_id', '=', semut_id)]):
            semut_id = _make_semut_id(name)
        partner_vals = {
            'name': name,
            'ref': semut_id,
            'phone': digits,
            'email': email or False,
            'customer_rank': 1,
            'x_namlah_semut_id': semut_id,
            'x_namlah_role_code': 'member',
            'x_namlah_koloni_code': koloni_code,
            'x_namlah_partner_kind': 'member',
            'x_namlah_is_koloni': False,
        }
        if chat_id:
            partner_vals['x_namlah_telegram_chat_id'] = chat_id
        partner = env['res.partner'].sudo().create(partner_vals)

    portal_group = env.ref('base.group_portal', raise_if_not_found=False)
    if not portal_group:
        return {'ok': False, 'error': 'Grup portal belum ada. Hubungi admin.'}

    # D3: sebelum approval, user hanya portal — tidak diberi group member/role.
    password = _secrets.token_urlsafe(24)
    user = env['res.users'].with_context(no_reset_password=True, tracking_disable=True).sudo().create({
        'name': name,
        'login': digits,
        'partner_id': partner.id,
        'password': password,
        'active': True,
        'group_ids': [(6, 0, [portal_group.id])],
    })
    user.write({'x_namlah_active_koloni_code': koloni_code})

    # Template menentukan fee/course/approval (D3/D4). Jangan mengirim
    # x_status/x_active/x_fee_mode: gate yang memutuskan, bukan tool chat.
    membership, gate = _membership_request_gate(env, {
        'x_partner_id': partner.id,
        'x_user_id': user.id,
        'x_koloni_partner_id': koloni.id,
        'x_semut_id': semut_id,
        'x_koloni_code': koloni_code,
        'x_role_code': 'member',
        'x_template_id': MEMBERSHIP_TEMPLATE_SEMUT,
    })

    # D2: employee kanonik (namlah_hr melakukan mirror ke partner). Tautan
    # employee ↔ membership aktif dibuat modul membership saat approve.
    # D2: employee kanonik dibuat tanpa role aktif; tautan employee ↔
    # membership aktif dibuat modul membership saat approval, bukan di sini.
    employee = _ensure_employee_local(
        env, partner, semut_id, koloni_code, role_code=False)
    if employee and 'x_employee_id' in getattr(membership, '_fields', {}):
        try:
            membership.sudo().write({'x_employee_id': employee.id})
        except Exception:
            _logger.warning('register_member: gagal menautkan employee ke membership', exc_info=True)

    # PIN 6 digit → hash disimpan, isi dikirim di chat ini (chat sudah terhubung)
    pin_sent = False
    pin_note = ''
    if chat_id:
        try:
            from odoo.addons.namlah_telegram.services.telegram_sender import send_pin_telegram
            pin = str(_secrets.randbelow(900000) + 100000)
            pin_sent, pin_note = send_pin_telegram(env, partner, pin, koloni_code=koloni_code, chat_id=chat_id)
            if pin_sent:
                _set_icp(env, f'namlah.pin.{user.id}', _hash_pin_local(env, pin))
                _set_icp(env, f'namlah.pin_login_limit.{user.id}', '0')
                _set_icp(env, f'namlah.pin_channel.{user.id}', 'telegram')
        except Exception:
            _logger.warning('register_member: kirim PIN Telegram gagal', exc_info=True)
            pin_note = 'telegram_error'

    message_pin = ('PIN dikirim ke chat ini.' if pin_sent
                   else 'PIN belum terkirim — ketik /pin untuk kirim ulang.')
    return {'ok': True, 'status': 'pending', 'approvalRequired': True,
            'partner_id': partner.id, 'user_id': user.id,
            'membership_id': membership.id, 'gate': gate,
            'membershipStatus': getattr(membership, 'x_status', 'pending') or 'pending',
            'semutId': semut_id, 'login': digits,
            'pinSent': bool(pin_sent), 'pinNote': pin_note,
            'message': ('Pendaftaran diterima; membership menunggu persetujuan Ratu/admin. '
                        + message_pin)}


_TOOL_DISPATCH = {
    'register_member': _tool_register_member,
    'apply_role': _tool_apply_role,
}


def _call_tool(env, user_partner, name, arguments, chat_id=None):
    name = (name or '').strip()
    fn = _TOOL_DISPATCH.get(name)
    if not fn:
        return {'ok': False, 'error': f'Tool "{name}" tidak tersedia.'}
    try:
        if isinstance(arguments, str):
            args = json.loads(arguments or '{}')
        elif isinstance(arguments, dict):
            args = arguments
        else:
            args = {}
        return fn(env, user_partner, args, chat_id=chat_id)
    except Exception as err:
        _logger.warning('namlah_telegram tool %s gagal: %s', name, err, exc_info=True)
        return {'ok': False, 'error': f'Tool gagal: {err}'}



