import re
import secrets
from datetime import date, datetime

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# Alfabet tanpa karakter yang gampang tertukar (0/O, 1/l/I) —
# aman untuk diketik ulang manual kalau stiker rusak.
_CODE_ALPHABET = 'abcdefghjkmnpqrstuvwxyz23456789'

# ADR-002 D7 / §11.3 — kunci kanonik role: <ROLECODE>@<KOLONICODE> uppercase.
_ROLE_KEY_RE = re.compile(r'^[A-Z0-9][A-Z0-9_-]*@[A-Z0-9][A-Z0-9_-]*$')
_ROLE_ACCESS_MESSAGES = {
    'membership_missing': 'Data keanggotaan tidak ditemukan.',
    'membership_inactive': 'Keanggotaan tidak aktif.',
    'membership_expired': 'Masa berlaku keanggotaan telah habis.',
    'membership_validity_ended': 'Masa berlaku role telah berakhir.',
}


def _code_part(value):
    """Bersihkan bagian kunci role/koloni menjadi token kanonik uppercase."""
    return re.sub(r'[^A-Z0-9_-]', '', str(value or '').strip().upper())


def role_identity_key(role_code, koloni_code):
    """Kunci role kanonik; kosong bila role/koloni tidak lengkap."""
    key = f'{_code_part(role_code)}@{_code_part(koloni_code)}'
    return key if _ROLE_KEY_RE.match(key) else ''


def get_record_value(rec, name, default=None):
    """Baca field recordset dengan aman (field belum ada → default)."""
    if rec is None:
        return default
    if hasattr(rec, '_fields') and name not in rec._fields:
        return default
    return getattr(rec, name, default)


def _as_date(value):
    """Terima date/datetime/ISO string; return date atau None."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value or '').strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except (TypeError, ValueError):
        return None


def membership_role_access(membership, today=None):
    """Gate akses role dari membership (Odoo source of truth, ADR-002 D3/D7).

    Return `(allowed, reason)`. Gagal ditutup (deny) bila data tidak lengkap.
    """
    if not membership:
        return False, 'membership_missing'
    status = str(get_record_value(membership, 'x_status', '') or '').strip().lower()
    if status and status != 'active':
        return False, 'membership_inactive'
    if get_record_value(membership, 'x_active', True) is False:
        return False, 'membership_inactive'
    renewal = str(get_record_value(membership, 'x_renewal_state', '') or '').strip().lower()
    if renewal == 'expired':
        return False, 'membership_expired'
    valid_until = _as_date(get_record_value(membership, 'x_valid_until', False))
    if valid_until and valid_until < (today or date.today()):
        return False, 'membership_validity_ended'
    return True, 'active'


def active_membership_for_partner(env, partner, semut_id=None):
    """Cari membership aktif untuk partner/Semut-ID (ADR-002 D3/D7).

    Satu sumber aturan untuk penerbitan QR Semut-ID (admin & hook aktivasi)
    maupun pembacaan kartu identitas. Kandidat dicocokkan dari field yang
    tersedia, lalu tetap disaring `membership_role_access()` — jadi status
    `pending`, `x_active=False`, renewal expired, dan `x_valid_until` lewat
    tidak pernah dianggap aktif hanya karena status string-nya.
    """
    try:
        Membership = env['x_namlah.membership'].sudo()
    except Exception:
        return False
    try:
        clauses = []
        if partner and 'x_partner_id' in Membership._fields:
            clauses.append(('x_partner_id', '=', partner.id))
        clean_semut = str(semut_id or '').strip().upper()
        if clean_semut and 'x_semut_id' in Membership._fields:
            clauses.append(('x_semut_id', '=', clean_semut))
        if not clauses:
            return Membership.browse()
        domain = ['|'] * (len(clauses) - 1) + clauses
        for row in Membership.search(domain, order='id desc', limit=50):
            allowed, _reason = membership_role_access(row)
            if allowed:
                return row
    except Exception:
        return Membership.browse()
    return Membership.browse()


def role_payload(rec=None, membership=None, tier='public', access=None, today=None):
    """Payload QR role — TANPA Semut-ID / data pribadi (ADR-002 D7).

    Tier rendah hanya menerima role, koloni, status, dan keberlakuannya.
    Detail membership hanya untuk `owner|ops|admin` DAN membership masih aktif.
    """
    membership = membership or get_record_value(rec, 'x_membership_id', False)
    allowed, reason = access if access is not None else membership_role_access(membership, today=today)
    # ADR-002 D7: role/koloni HANYA dari membership aktif. Mirror pada QR dan
    # identityKey tidak boleh menaikkan role bila membership berubah.
    role_code = str(get_record_value(membership, 'x_role_code', '') or '').strip().upper()
    koloni_code = str(get_record_value(membership, 'x_koloni_code', '') or '').strip().upper()
    identity_key = str(get_record_value(rec, 'x_identity_key', '') or '').strip()
    code = str(get_record_value(rec, 'x_code', '') or '').strip()
    valid_until = _as_date(get_record_value(membership, 'x_valid_until', False))
    payload = {
        'kind': 'identity_role',
        'identityType': 'role',
        'identityKey': identity_key,
        'code': code,
        'url': f'/q/{code}' if code else '',
        'status': get_record_value(rec, 'x_status', 'draft') or 'draft',
        'tier': tier,
        'roleCode': role_code,
        'koloniCode': koloni_code,
        'memberActive': allowed,
        'accessActive': allowed,
        'accessReason': reason,
        'accessMessage': '' if allowed else _ROLE_ACCESS_MESSAGES.get(reason, 'Akses role tidak aktif.'),
        'validUntil': valid_until.isoformat() if valid_until else '',
        'renewalState': str(get_record_value(membership, 'x_renewal_state', '') or '').strip().lower(),
        'membershipStatus': str(get_record_value(membership, 'x_status', '') or '').strip().lower(),
        'detailAccess': False,
    }
    if allowed and tier in ('owner', 'ops', 'admin'):
        payload['detailAccess'] = True
        payload['membershipId'] = membership.id if membership else 0
    return payload


def role_qr_decision(existing_by_membership, resolved, revoked, key):
    """Tabel keputusan idempoten `_ensure_role_qr` (murni, tanpa DB).

    QR yang sudah dicabut TIDAK pernah dipakai ulang (revoke permanen).
    """
    if not key:
        return 'blocked', None
    if existing_by_membership:
        return 'existing', existing_by_membership
    if revoked:
        return 'blocked', None
    if resolved:
        return 'existing', resolved
    return 'create', None


def _generate_code(length=10):
    return ''.join(secrets.choice(_CODE_ALPHABET) for _ in range(length))


def _identity_code(semut_id):
    """Kode URL stabil untuk kartu identitas.

    URL tetap opaque (tidak mengandung spasi/tanda baca) agar lolos
    `_CODE_RE` di landing, tapi turunan Semut-ID sehingga satu Semut
    selalu punya satu URL kartu yang sama.
    """
    cleaned = re.sub(r'[^a-z0-9]', '', str(semut_id or '').lower())
    return cleaned[:32] if len(cleaned) >= 6 else ''


def normalize_identity_key(value, identity_type, fallback_id=None):
    """Kunci identitas kanonik: uppercase + trim.

    Semut-ID dibersihkan dengan regex `[A-Z0-9-]`; serial cukup di-uppercase.
    Produk tanpa `default_code`/barcode memakai fallback `product:<id>`
    supaya kuncinya tetap stabil (tidak bergantung pada nama produk).
    """
    text = str(value or '').strip()
    if identity_type == 'semut':
        return re.sub(r'[^A-Z0-9-]', '', text.upper())
    if identity_type == 'role':
        # Terima spasi di sekitar '@' (hasil scan/ketikan manual), lalu validasi.
        cleaned = re.sub(r'\s*@\s*', '@', text.upper())
        return cleaned if _ROLE_KEY_RE.match(cleaned) else ''
    if identity_type == 'product' and not text and fallback_id:
        return f'product:{fallback_id}'
    return text.upper()


def _resolve_record(env, value, model_name):
    """Normalisasi nilai many2one (id/string/recordset) jadi record existing."""
    model = env[model_name]
    if not value:
        return model.browse()
    if isinstance(value, (int, str)):
        try:
            return model.browse(int(value)).exists()
        except (TypeError, ValueError):
            return model.browse()
    return value.exists() if hasattr(value, 'exists') else model.browse()


class XNamlahQr(models.Model):
    _name = 'x_namlah.qr'
    _description = 'Namlah QR Code — stiker QR Unik produk/aktivitas Namlah'
    _order = 'id desc'

    _code_unique = models.Constraint(
        'unique(x_code)',
        'Kode QR harus unik.',
    )
    # Nama SQL: x_namlah_qr_identity_key_unique. NULL diperbolehkan agar QR lama
    # yang belum punya kunci tidak saling bentrok.
    _identity_key_unique = models.Constraint(
        'unique(x_identity_type, x_identity_key)',
        'Satu entitas hanya boleh punya satu QR.',
    )

    x_name = fields.Char(string='Nama (label default)', required=True, index=True)
    x_code = fields.Char(string='Kode Unik', required=True, readonly=True, index=True,
                         default=lambda self: _generate_code(10),
                         help='Bagian unik dari URL publik: /q/<kode>')
    x_category_id = fields.Many2one('x_namlah.qr.category', string='Kategori',
                                    ondelete='set null', index=True)
    x_kind = fields.Selection(
        [('product', 'Produk'), ('activity', 'Aktivitas'), ('custom', 'Kustom'),
         ('identity', 'Kartu Identitas Semut'),
         ('identity_role', 'Role ID (Akses)')],
        string='Jenis', default='product', required=True, index=True,
    )
    x_product_id = fields.Many2one('product.template', string='Produk Terkait',
                                   ondelete='set null')
    x_task_id = fields.Many2one('project.task', string='Aktivitas Terkait',
                                ondelete='set null')

    # Kartu identitas: satu QR statis per Semut/partner.
    x_partner_id = fields.Many2one('res.partner', string='Pemilik Kartu',
                                   ondelete='set null', index=True)
    x_semut_id = fields.Char(string='Semut-ID Pemilik', index=True,
                             help='Diisi otomatis untuk QR jenis Kartu Identitas.')

    # Registry identitas terpadu: field lama tetap dipertahankan, field di bawah
    # diisi dari field lama bila belum diisi eksplisit (lihat _sync_identity_ref).
    x_identity_type = fields.Selection(
        [('semut', 'Semut-ID'), ('product', 'Produk'), ('serial', 'Serial'),
         ('activity', 'Aktivitas'), ('custom', 'Kustom'), ('role', 'Role ID')],
        string='Jenis Identitas', index=True,
        help='Entitas yang dipetakan; x_kind tetap dipakai untuk tampilan/landing.',
    )
    x_identity_key = fields.Char(string='Kunci Identitas', index=True,
                                 help='Kunci kanonik uppercase, unik per jenis identitas. '
                                      'Role: <ROLECODE>@<KOLONICODE>.')
    # ADR-002 D7/§11.3 — QR role terikat membership; TIDAK menyimpan Semut-ID.
    x_role_code = fields.Char(string='Kode Role', index=True,
                              help='Diisi dari membership; dipakai untuk tampilan & tier akses.')
    x_membership_id = fields.Many2one('x_namlah.membership', string='Membership',
                                      ondelete='set null', index=True)
    x_ref = fields.Reference(
        selection=[('res.partner', 'Partner'), ('product.product', 'Produk (variant)'),
                   ('product.template', 'Produk'), ('x_namlah.qr.unit', 'Unit Trace'),
                   ('project.task', 'Aktivitas'), ('x_namlah.membership', 'Membership')],
        string='Record Sumber',
    )
    x_owner_partner_id = fields.Many2one('res.partner', string='Pemilik QR (registry)',
                                         ondelete='set null', index=True)
    x_owner_semut_id = fields.Char(string='Semut-ID Pemilik (registry)', index=True)
    x_image_ids = fields.One2many('x_namlah.qr.image', 'x_qr_id', string='Galeri Foto')

    # Konten landing page publik (/q/<kode>)
    x_title = fields.Char(string='Judul Landing',
                          help='Contoh: nama produk atau nama aktivitas di bawah QR. Kosong = pakai nama produk/aktivitas terkait.')
    x_body = fields.Text(string='Deskripsi Landing')
    x_cta_label = fields.Char(string='Teks Tombol (opsional)')
    x_cta_url = fields.Char(string='URL Tombol (opsional)',
                            help='Harus diawali http:// atau https://')
    x_image = fields.Binary(string='Gambar Landing')
    x_landing_blocks = fields.Text(string='Blok Landing (JSON)',
                                   help='Blok terurut: text/image/spec/transaction. Fallback ke judul + deskripsi.')
    x_show_transactions = fields.Boolean(string='Tampilkan Transaksi Pemilik', default=False)
    x_transaction_limit = fields.Integer(string='Batas Transaksi', default=5)

    x_status = fields.Selection(
        [('draft', 'Draft'), ('active', 'Aktif'), ('revoked', 'Dicabut')],
        string='Status', default='active', required=True, index=True,
    )
    x_revoked_at = fields.Datetime(string='Waktu Cabut', readonly=True)
    x_revoked_by_id = fields.Many2one('res.users', string='Dicabut Oleh',
                                      readonly=True, ondelete='set null')
    x_scan_count = fields.Integer(string='Jumlah Scan', readonly=True, default=0)
    x_last_scan = fields.Datetime(string='Scan Terakhir', readonly=True)

    @api.constrains('x_cta_url')
    def _check_cta_url(self):
        for rec in self:
            url = (rec.x_cta_url or '').strip()
            if url and not (url.startswith('http://') or url.startswith('https://')):
                raise ValidationError(_('URL tombol harus diawali http:// atau https://'))

    _rec_name = 'x_name'

    def write(self, vals):
        """Status `revoked` bersifat final: tidak bisa diubah kembali."""
        if vals.get('x_status') and vals['x_status'] != 'revoked' \
                and any(rec.x_status == 'revoked' for rec in self):
            raise ValidationError(_('QR yang sudah dicabut tidak dapat diaktifkan kembali.'))
        sync_sources = {
            'x_kind', 'x_semut_id', 'x_partner_id', 'x_product_id', 'x_task_id',
            'x_code', 'x_identity_type', 'x_identity_key', 'x_ref',
            'x_owner_partner_id', 'x_owner_semut_id',
            'x_membership_id', 'x_role_code',
        }
        if any(key in vals for key in sync_sources):
            vals = dict(vals)
            vals.update(self._sync_identity_ref(vals))
        return super().write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('x_kind') == 'identity':
                partner = self.env['res.partner'].sudo().browse(
                    vals.get('x_partner_id')).exists()
                if not partner:
                    raise ValidationError(
                        _('Kartu identitas wajib terikat ke partner/semut.'))
                semut_id = (vals.get('x_semut_id') or partner.x_namlah_semut_id or '').strip()
                if not semut_id:
                    raise ValidationError(_('Partner belum memiliki Semut-ID.'))
                vals['x_semut_id'] = semut_id
                vals.setdefault('x_name', f'Kartu {semut_id}')
                vals.setdefault('x_title', 'Kartu Anggota Namlah')
                candidate = _identity_code(semut_id)
                if candidate and not self.search_count([('x_code', '=', candidate)]):
                    vals['x_code'] = candidate
            code = (vals.get('x_code') or '').strip().lower()
            if not code:
                vals['x_code'] = self._unique_code()
            elif self.search_count([('x_code', '=', code)]):
                raise ValidationError(_('Kode QR "%s" sudah dipakai.') % code)
            else:
                vals['x_code'] = code
            vals.update(self._sync_identity_ref(vals))
        return super().create(vals_list)

    @api.model
    def _ensure_identity_qr(self, partner):
        """Satu QR identitas kanonik per Semut-ID (QR dicabut tidak dipakai ulang).

        ADR-002 D3/§11.3: QR Semut-ID hanya diterbitkan bila membership partner
        aktif. Fungsi ini dipanggil hook `action_activate()` setelah status
        aktif, jadi jalur normal tetap bekerja; tanpa membership aktif fungsi
        mengembalikan empty recordset (tidak ada QR aktif baru).
        """
        model = self.sudo()
        if not partner:
            return model.browse()
        if 'x_namlah_semut_id' in partner._fields:
            semut_id = (partner.x_namlah_semut_id or '').strip()
        else:
            semut_id = ''
        if not semut_id:
            return model.browse()
        membership = active_membership_for_partner(model.env, partner, semut_id)
        allowed, _reason = membership_role_access(membership)
        if not allowed:
            return model.browse()
        key = normalize_identity_key(semut_id, 'semut')
        rec = model.resolve_identity('semut', key)
        if rec:
            return rec
        # QR lama belum punya identity_key: pakai yang masih aktif/draft.
        rec = model.search([
            ('x_kind', '=', 'identity'),
            ('x_partner_id', '=', partner.id),
            ('x_status', '!=', 'revoked'),
        ], limit=1)
        if rec:
            return rec
        # Kunci lama sudah dicabut -> permanen; pengganti dibuat manual oleh admin.
        if model.search([('x_identity_type', '=', 'semut'),
                         ('x_identity_key', '=', key)], limit=1):
            return model.browse()
        code = _identity_code(semut_id)
        if not code or model.search([('x_code', '=', code)], limit=1):
            code = model._unique_code()
        return model.create({
            'x_name': f'Kartu {semut_id}',
            'x_kind': 'identity',
            'x_identity_type': 'semut',
            'x_identity_key': key,
            'x_ref': f'res.partner,{partner.id}',
            'x_owner_partner_id': partner.id,
            'x_owner_semut_id': semut_id,
            'x_title': 'Kartu Anggota Namlah',
            'x_status': 'active',
            'x_partner_id': partner.id,
            'x_semut_id': semut_id,
            'x_membership_id': membership.id,
            'x_code': code,
        })

    @api.model
    def _ensure_role_qr(self, membership):
        """Satu QR role aktif per membership (ADR-002 D7 / §11.3).

        Kontrak:
        - kunci kanonik `<ROLECODE>@<KOLONICODE>` uppercase dari membership;
        - idempoten: QR non-revoked yang sudah terikat membership dipakai ulang;
        - QR revoked tidak pernah dipakai ulang (revoke permanen) → empty recordset;
        - hanya diterbitkan bila membership aktif & belum kedaluwarsa;
        - QR role tidak menyimpan Semut-ID/partner pribadi (privacy by design).
        """
        model = self.sudo()
        if not membership:
            return model.browse()
        allowed, _reason = membership_role_access(membership)
        if not allowed:
            return model.browse()
        role_code = str(get_record_value(membership, 'x_role_code', '') or '').strip()
        koloni_code = str(get_record_value(membership, 'x_koloni_code', '') or '').strip()
        key = role_identity_key(role_code, koloni_code)
        if not key:
            return model.browse()

        existing = model.search([
            ('x_membership_id', '=', membership.id),
            ('x_status', '!=', 'revoked'),
        ], limit=1)
        resolved = model.resolve_identity('role', key)
        revoked = model.search([
            ('x_identity_type', '=', 'role'),
            ('x_identity_key', '=', key),
            ('x_status', '=', 'revoked'),
        ], limit=1)
        decision, chosen = role_qr_decision(existing, resolved, revoked, key)
        if decision == 'existing':
            return chosen[:1]
        if decision == 'blocked':
            return model.browse()

        return model.create({
            'x_name': f'Role {role_code.upper()} · {koloni_code.upper()}',
            'x_kind': 'identity_role',
            'x_identity_type': 'role',
            'x_identity_key': key,
            'x_role_code': role_code.upper(),
            'x_membership_id': membership.id,
            'x_ref': f'x_namlah.membership,{membership.id}',
            'x_title': 'Role ID Namlah',
            'x_status': 'active',
            'x_code': model._unique_code(),
        })

    def _unique_code(self):
        for _attempt in range(20):
            code = _generate_code(10)
            if not self.search_count([('x_code', '=', code)]):
                return code
        # Sangat tidak mungkin; fallback lebih panjang.
        return _generate_code(16)

    def _landing_title(self):
        self.ensure_one()
        return (self.x_title or '').strip() \
            or (self.x_product_id.name if self.x_product_id else '') \
            or (self.x_task_id.name if self.x_task_id else '') \
            or self.x_name

    @api.model
    def normalize_identity_key(self, value, identity_type, fallback_id=None):
        """Normalisasi kunci identitas (accessible dari controller)."""
        return normalize_identity_key(value, identity_type, fallback_id=fallback_id)

    def _sync_identity_ref(self, vals=None):
        """Isi field identitas baru dari field lama tanpa menimpa nilai eksplisit.

        Dipanggil `create()`/`write()` dengan `vals`. Tanpa `vals`, nilai dihitung
        dari record (dipakai saat migrasi/backfill).
        """
        source = dict(vals or {})
        first = self[:1]

        def value(name):
            if name in source:
                return source[name]
            return first[name] if first else False

        kind = value('x_kind')
        partner = _resolve_record(self.env, value('x_partner_id'), 'res.partner')
        product = _resolve_record(self.env, value('x_product_id'), 'product.template')
        task = _resolve_record(self.env, value('x_task_id'), 'project.task')
        membership = _resolve_record(self.env, value('x_membership_id'), 'x_namlah.membership')
        # Semut-ID eksplisit > Semut-ID partner (terutama saat partner berganti)
        # > nilai lama di record.
        semut = ''
        if 'x_semut_id' in source:
            semut = (source['x_semut_id'] or '').strip()
        if not semut and partner and 'x_namlah_semut_id' in partner._fields:
            semut = (partner.x_namlah_semut_id or '').strip()
        if not semut and 'x_semut_id' not in source:
            semut = (value('x_semut_id') or '').strip()
        identity_type = source.get('x_identity_type') or {
            'identity': 'semut',
            'identity_role': 'role',
            'product': 'product',
            'activity': 'activity',
            'custom': 'custom',
        }.get(kind)

        result = {}
        if identity_type == 'role':
            # QR role: kunci eksplisit tidak boleh ditimpa; jika kosong, hitung
            # dari membership. Data pribadi sengaja dikosongkan (privacy).
            role_code = str(source.get('x_role_code')
                            or get_record_value(membership, 'x_role_code', '') or '').strip().upper()
            if 'x_role_code' not in source:
                result['x_role_code'] = role_code
            if 'x_identity_key' not in source:
                key = role_identity_key(role_code,
                                        get_record_value(membership, 'x_koloni_code', ''))
                if key:
                    result['x_identity_key'] = key
            if 'x_ref' not in source and membership:
                result['x_ref'] = f'x_namlah.membership,{membership.id}'
            result['x_semut_id'] = False
            result['x_owner_semut_id'] = False
            result['x_owner_partner_id'] = False
            result['x_partner_id'] = False
            return result
        if identity_type and 'x_identity_type' not in source:
            result['x_identity_type'] = identity_type
        if identity_type and 'x_identity_key' not in source:
            key = ''
            if identity_type == 'semut':
                key = normalize_identity_key(semut, 'semut')
            elif identity_type == 'product':
                if product:
                    seed = product.default_code or ''
                    if not seed and 'barcode' in product._fields:
                        seed = product.barcode or ''
                    key = normalize_identity_key(seed, 'product', product.id)
            elif identity_type == 'activity':
                key = f'task:{task.id}' if task else ''
            elif identity_type == 'custom':
                code = value('x_code')
                key = f'custom:{code}' if code else ''
            elif identity_type == 'serial':
                key = normalize_identity_key(value('x_identity_key') or semut, 'serial')
            if key:
                result['x_identity_key'] = key
        if 'x_partner_id' in source and 'x_owner_partner_id' not in source:
            result['x_owner_partner_id'] = partner.id or False
        elif partner and 'x_owner_partner_id' not in source:
            result['x_owner_partner_id'] = partner.id
        if 'x_semut_id' in source and 'x_owner_semut_id' not in source:
            result['x_owner_semut_id'] = semut or False
        elif semut and 'x_owner_semut_id' not in source:
            result['x_owner_semut_id'] = semut
        if 'x_ref' not in source:
            ref = False
            if partner and identity_type in (False, 'semut'):
                ref = f'res.partner,{partner.id}'
            elif product and identity_type == 'product':
                ref = f'product.template,{product.id}'
            elif task and identity_type == 'activity':
                ref = f'project.task,{task.id}'
            if ref:
                result['x_ref'] = ref
            elif any(key in source for key in ('x_kind', 'x_partner_id',
                                               'x_product_id', 'x_task_id')):
                result['x_ref'] = False
        if (identity_type != 'role' and 'x_identity_type' in source
                and source.get('x_identity_type') != 'role'):
            # Konversi keluar dari role: buang jejak role/membership lama.
            # QR Semut-ID sengaja sudah membawa x_membership_id eksplisit dari
            # gate membership aktif — jangan dihapus (ADR-002 D3/D7).
            result['x_role_code'] = False
            if 'x_membership_id' not in source:
                result['x_membership_id'] = False
        return result

    @api.model
    def resolve_identity(self, identity_type, key):
        """Satu QR kanonik untuk (jenis, kunci); QR revoked dilewati."""
        cleaned = normalize_identity_key(key, identity_type)
        if not cleaned:
            return self.sudo().browse()
        return self.sudo().search([
            ('x_identity_type', '=', identity_type),
            ('x_identity_key', '=', cleaned),
            ('x_status', '!=', 'revoked'),
        ], limit=1)

    def action_revoke(self):
        """Cabut QR permanen — tidak ada reaktivasi."""
        now = fields.Datetime.now()
        for rec in self:
            if rec.x_status == 'revoked':
                raise ValidationError(_('QR ini sudah dicabut (permanen).'))
            rec.write({
                'x_status': 'revoked',
                'x_revoked_at': now,
                'x_revoked_by_id': self.env.user.id,
            })
        return True

    def _public_url(self):
        self.ensure_one()
        base = (self.env['ir.config_parameter'].sudo().get_str('web.base.url', '') or '').strip()
        return f'{base.rstrip("/")}/q/{self.x_code}' if base else f'/q/{self.x_code}'

    def qr_snapshot(self):
        """Payload ringkas & stabil untuk API/controller (tanpa data sensitif)."""
        self.ensure_one()
        rec = self.sudo()
        product = rec.x_product_id
        task = rec.x_task_id
        images = [{
            'id': image.id,
            'caption': image.x_caption or '',
            'sequence': int(image.x_sequence or 10),
            'isCover': bool(image.x_is_cover),
        } for image in rec.x_image_ids.sorted(lambda image: (image.x_sequence, image.id))]
        product_name = product.name if product else ''
        if not product_name and rec.x_ref and rec.x_ref._name in ('product.product', 'product.template'):
            product_name = rec.x_ref.display_name or ''
        snapshot = {
            'id': rec.id,
            'code': rec.x_code or '',
            'url': rec._public_url(),
            'name': rec.x_name or '',
            'kind': rec.x_kind or 'custom',
            'identityType': rec.x_identity_type or '',
            'identityKey': rec.x_identity_key or '',
            'status': rec.x_status or 'draft',
            'title': rec._landing_title(),
            'body': (rec.x_body or '').strip(),
            'ctaLabel': (rec.x_cta_label or '').strip(),
            'ctaUrl': (rec.x_cta_url or '').strip(),
            'hasImage': bool(rec.x_image) or bool(images),
            'productId': product.id if product else 0,
            'productName': product_name,
            'taskId': task.id if task else 0,
            'partnerId': rec.x_partner_id.id if rec.x_partner_id else 0,
            'semutId': rec.x_semut_id or '',
            'ownerPartnerId': rec.x_owner_partner_id.id if rec.x_owner_partner_id else 0,
            'ownerSemutId': rec.x_owner_semut_id or '',
            'scanCount': int(rec.x_scan_count or 0),
            'lastScan': rec.x_last_scan.strftime('%Y-%m-%d %H:%M:%S') if rec.x_last_scan else '',
            'showTransactions': bool(rec.x_show_transactions),
            'transactionLimit': int(rec.x_transaction_limit or 5),
            'categoryId': rec.x_category_id.id if rec.x_category_id else 0,
            'landingBlocks': rec.x_landing_blocks or '',
            'images': images,
        }
        if rec.x_identity_type == 'role' or rec.x_kind == 'identity_role':
            # Pertahanan kedua: snapshot role TIDAK boleh membawa data pribadi.
            snapshot.update({
                'kind': 'identity_role',
                'semutId': '',
                'ownerSemutId': '',
                'partnerId': 0,
                'ownerPartnerId': 0,
                'showTransactions': False,
            })
            membership = get_record_value(rec, 'x_membership_id', False)
            snapshot.update({
                'roleCode': str(get_record_value(membership, 'x_role_code', '') or '').upper(),
                'membershipId': membership.id if membership else 0,
                'koloniCode': str(get_record_value(membership, 'x_koloni_code', '') or '').upper(),
            })
        return snapshot
