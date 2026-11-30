"""Katalog template program kerja Sarang Semut (pusat, bukan milik koperasi)."""

import json

from odoo import fields, models

ALLOWED_PROOF_TYPES = {
    'qr_product', 'qr_semut', 'gps', 'photo', 'file', 'text',
    'checklist', 'buyer_confirm', 'course_complete', 'signature',
}
ALLOWED_CREATES_RECORD = {'task', 'record', 'both'}


def validate_proof_schema(raw):
    """Validate template proof schema JSON.

    Returns (ok, errors). Accepts empty/None as valid (no proof schema).
    Expected shape: list of stage objects or object with "stages"/"proof" keys.
    Each proof item must declare a known type.
    """
    if not raw:
        return True, []
    try:
        data = json.loads(raw) if isinstance(raw, str) else raw
    except Exception as exc:
        return False, [f'invalid_json:{exc.__class__.__name__}']
    errors = []

    def check_item(item, path):
        if not isinstance(item, dict):
            errors.append(f'{path}:not_object')
            return
        ptype = item.get('type') or item.get('proof_type')
        if ptype and ptype not in ALLOWED_PROOF_TYPES:
            errors.append(f'{path}:unknown_proof_type:{ptype}')

    if isinstance(data, list):
        for i, item in enumerate(data):
            check_item(item, f'$[{i}]')
            if isinstance(item, dict):
                for j, p in enumerate(item.get('proof') or item.get('proofs') or []):
                    check_item(p, f'$[{i}].proof[{j}]')
    elif isinstance(data, dict):
        items = data.get('stages') or data.get('proof') or data.get('proofs') or []
        if isinstance(items, list):
            for i, item in enumerate(items):
                check_item(item, f'$.stages[{i}]')
        else:
            check_item(data, '$')
    else:
        errors.append('$:invalid_shape')
    return len(errors) == 0, errors


def validate_template_config(creates_record, target_model=None, audit_required=True):
    """Validate platform template config rules. Returns (ok, errors)."""
    errors = []
    if creates_record not in ALLOWED_CREATES_RECORD:
        errors.append(f'creates_record:{creates_record}')
    if creates_record in {'record', 'both'} and not (target_model or '').strip():
        errors.append('target_model_required')
    if audit_required is not True:
        errors.append('audit_required_must_be_true')
    return len(errors) == 0, errors


class NamlahWorkTemplate(models.Model):
    """Cetakan program kerja yang disediakan platform.

    Bukan `project.*`: ini katalog referensi. Koperasi hanya membaca dan
    memilih; penulisan hanya oleh platform (grup sistem). Hasil pemakaian
    template dibuat sebagai `project.task` lewat Service API `namlah_project`.
    """

    _name = 'x_namlah.work.template'
    _description = 'Template Program Kerja Sarang Semut'
    _order = 'x_sequence, id'

    x_code = fields.Char(string='Kode Template', required=True, index=True)
    x_name = fields.Char(string='Nama Program', required=True)
    # Menu superapp yang memakai template ini. '*' = template umum lintas menu.
    # Guard mutasi namlah_api menolak perubahan data bila menu tidak punya
    # template aktif dengan menuCode ini (atau template umum '*').
    x_menu_code = fields.Char(string='Kode Menu', index=True, default='*')
    x_metadata = fields.Text(
        string='Metadata',
        help='JSON metadata (versi SOP, KPI, SLA, referensi dokumen).',
    )
    x_require_active_task = fields.Boolean(
        string='Wajib Tugas Aktif', default=False,
        help='Pelaksanaan lapangan baru boleh bila actor punya tugas aktif dari template ini.',
    )
    x_kind = fields.Selection(
        [('aktivitas', 'Aktivitas'), ('misi', 'Misi')],
        string='Jenis Hasil', default='aktivitas', required=True, index=True,
    )
    # Beberapa role dipisah koma untuk template misi → satu task per role.
    x_role_code = fields.Char(string='Role Default', help='Daftar role dipisah koma.')
    x_step_codes = fields.Char(string='Kode Step Awal', help='Daftar stepCode dipisah koma.')
    x_required_proof = fields.Char(string='Status Proof Awal')
    x_sop = fields.Text(string='Rujukan SOP')
    x_sequence = fields.Integer(string='Urutan', default=10)
    x_active = fields.Boolean(string='Aktif', default=True)
    x_platform_owned = fields.Boolean(string='Milik Platform', default=True)

    # ── ADR-002 D4: konfigurasi membership template ──
    x_membership_required = fields.Boolean(
        string='Wajib Membership', default=False,
        help='Template ini mengaktifkan membership sebelum role/Semut-ID dikenal.')
    x_membership_fee_mode = fields.Selection(
        [('free', 'Free'), ('paid', 'Paid')],
        string='Mode Biaya Membership', default='free', required=True)
    x_course_code = fields.Char(string='Kode Kursus', index=True)
    x_approval_mode = fields.Selection(
        [
            ('none', 'None'),
            ('ratu', 'Ratu'),
            ('admin', 'Admin Namlah'),
            ('ratu_or_admin', 'Ratu atau Admin'),
        ],
        string='Mode Persetujuan', default='none', required=True,
        help='Pendaftaran koloni baru memakai admin.')
    x_membership_months = fields.Integer(
        string='Masa Berlaku (bulan)', default=12)
    x_creates_department = fields.Boolean(
        string='Membuat Department Koloni', default=False,
        help='Template pendaftaran koloni: buat hr.department draft + validasi admin.')
    x_koloni_role_code = fields.Char(string='Role Koloni', default='ratu')

    # ── Platform foundation (draft schema extension) ──
    x_domain = fields.Selection(
        [
            ('membership', 'Membership'),
            ('catalog', 'Catalog'),
            ('logistics', 'Logistics'),
            ('community', 'Community'),
            ('elearning', 'E-Learning'),
            ('finance', 'Finance'),
            ('security', 'Security'),
            ('operations', 'Operations'),
            ('other', 'Other'),
        ],
        string='Domain', default='operations', index=True,
        help='Domain platform untuk dashboard, audit, dan filter.')
    x_creates_record = fields.Selection(
        [('task', 'Task'), ('record', 'Record'), ('both', 'Both')],
        string='Hasil Template', default='task', required=True)
    x_target_model = fields.Char(
        string='Model Target',
        help='Model Odoo/domain target saat template melahirkan record langsung.')
    x_proof_schema = fields.Text(
        string='Proof Schema',
        help='JSON schema proof per stage (qr_product, qr_semut, gps, photo, file, text, checklist, buyer_confirm, course_complete).')
    x_version = fields.Char(string='Versi Template', default='1.0')
    x_valid_from = fields.Date(string='Berlaku Dari')
    x_valid_until = fields.Date(string='Berlaku Sampai')
    x_deprecated = fields.Boolean(string='Deprecated', default=False)
    x_audit_required = fields.Boolean(
        string='Wajib Audit', default=True,
        help='Setiap penerapan/perubahan record dari template ini wajib event/audit.')

    _AUDIT_FIELDS = (
        'x_code', 'x_name', 'x_menu_code', 'x_active', 'x_kind', 'x_role_code',
        'x_domain', 'x_creates_record', 'x_target_model', 'x_proof_schema',
        'x_version', 'x_valid_from', 'x_valid_until', 'x_deprecated', 'x_audit_required',
    )

    @staticmethod
    def _audit_val(v):
        if hasattr(v, 'ids'):
            return v.ids
        if hasattr(v, 'id'):
            return v.id
        return v

    def write(self, vals):
        tracked = [f for f in self._AUDIT_FIELDS if f in vals and f in self._fields]
        old = {}
        if tracked:
            for rec in self:
                old[rec.id] = {f: self._audit_val(rec[f]) for f in tracked}
        res = super().write(vals)
        Event = self.env.get('x_namlah.event')
        if tracked and Event is not None:
            for rec in self:
                before = old.get(rec.id, {})
                after = {f: self._audit_val(rec[f]) for f in tracked}
                changes = {f: {'before': before.get(f), 'after': after.get(f)}
                           for f in tracked if before.get(f) != after.get(f)}
                if not changes:
                    continue
                try:
                    import uuid
                    event_id = f'evt-{uuid.uuid4().hex[:16]}'
                    Event.sudo().create({
                        'x_event_id': event_id,
                        'x_type': 'template.audit.write',
                        'x_waktu': fields.Datetime.now(),
                        'x_asal': 'namlah_project',
                        'x_aktor': self.env.user.login or str(self.env.uid),
                        'x_koloni': 'GLOBAL',
                        'x_kunci_idempoten': f'template.audit.write:{rec.id}:{event_id}',
                        'x_payload': {'template_id': rec.id, 'template_code': rec.x_code, 'changes': changes},
                    })
                except Exception:
                    pass
        return res
