import logging

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

_VALIDATION_STAGE_HINTS = ('validasi', 'review', 'laporan', 'approval')


def _ulid_now():
    import time
    """Buat ULID-like ID (Crockford, time-ordered, tanpa I/O dependency)."""
    t = int(time.time() * 1000)
    # 10 chars for time (40-bit) + 16 random chars
    alphabet = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
    time_part = ''
    for _ in range(10):
        time_part = alphabet[t & 0x1F] + time_part
        t >>= 5
    import secrets
    rand_part = ''.join(secrets.choice(alphabet) for _ in range(16))
    return time_part + rand_part


def _now_utc():
    """Waktu untuk field Datetime Odoo (naive UTC), bukan string ISO '...Z'.

    Odoo 20 menolak string '2026-11-22T00:00:00Z' untuk fields.Datetime —
    format yang diterima adalah '%Y-%m-%d %H:%M:%S' atau objek datetime.
    """
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ProjectTask(models.Model):
    _inherit = 'project.task'

    # --- Scope koloni ---
    x_namlah_koloni_code = fields.Char(string='Namlah Koloni Code', index=True)
    x_lokal_wilayah_code = fields.Char(string='Namlah Wilayah Code')
    x_namlah_source_app = fields.Char(string='Namlah Source App')
    x_namlah_template_code = fields.Char(string='Namlah Template Code')
    x_namlah_plan_code = fields.Char(string='Namlah Plan Code', index=True)

    # --- Actor Semut-ID ---
    x_namlah_semut_id = fields.Char(string='Namlah Semut-ID', index=True)
    x_namlah_role_code = fields.Char(string='Namlah Role Code')
    x_namlah_actor_partner_id = fields.Many2one('res.partner', string='Namlah Actor Partner')
    x_namlah_actor_user_id = fields.Many2one('res.users', string='Namlah Actor User')
    x_namlah_mobile_status = fields.Char(string='Namlah Mobile Status', default='draft')
    x_namlah_proof_status = fields.Char(string='Namlah Proof Status', default='none')
    x_namlah_proof_payload = fields.Text(
        string='Namlah Proof Payload',
        help='JSON payload bukti kerja (qr_product, gps, photo, file, checklist, dll).',
    )

    # --- Relasi order / SOP ---
    x_namlah_sale_order_id = fields.Many2one('sale.order', string='Namlah Sale Order')
    x_namlah_sop_article_id = fields.Integer(string='Namlah SOP Article ID')

    # --- Misi foto produk (surveyor) ---
    x_namlah_product_id = fields.Many2one('product.product', string='Namlah Product')
    x_namlah_photo_kind = fields.Selection(
        [('existing', 'Existing'), ('new', 'New')],
        string='Namlah Photo Kind',
    )
    x_namlah_surveyor_partner_id = fields.Many2one('res.partner', string='Namlah Surveyor Partner')
    x_namlah_surveyor_semut_id = fields.Char(string='Namlah Surveyor Semut-ID')
    x_namlah_store_partner_id = fields.Many2one('res.partner', string='Namlah Store Partner')
    x_namlah_product_name = fields.Char(string='Namlah Product Name')
    x_namlah_barcode = fields.Char(string='Namlah Barcode')
    x_namlah_category = fields.Char(string='Namlah Category')
    x_namlah_price = fields.Float(string='Namlah Price')
    x_namlah_uom = fields.Char(string='Namlah UOM')
    x_namlah_photo_notes = fields.Text(string='Namlah Photo Notes')

    # --- Transport / kurir lokal ---
    x_namlah_job_kind = fields.Char(string='Namlah Job Kind')
    x_namlah_fare = fields.Float(string='Namlah Fare')
    x_namlah_pickup = fields.Char(string='Namlah Pickup')
    x_namlah_dropoff = fields.Char(string='Namlah Dropoff')
    x_namlah_passenger = fields.Char(string='Namlah Passenger')
    # --- Opsional / pickup coords + route meta + earning ---
    x_namlah_origin_lat = fields.Float(string='Namlah Origin Latitude')
    x_namlah_origin_lng = fields.Float(string='Namlah Origin Longitude')
    x_namlah_dest_lat = fields.Float(string='Namlah Destination Latitude')
    x_namlah_dest_lng = fields.Float(string='Namlah Destination Longitude')
    x_namlah_distance_m = fields.Integer(string='Namlah Distance (meters)')
    x_namlah_duration_s = fields.Integer(string='Namlah Duration (seconds)')
    x_namlah_payment_method = fields.Char(string='Namlah Payment Method')
    x_namlah_earnings = fields.Float(string='Namlah Driver Earnings')
    x_namlah_customer_rating = fields.Integer(string='Namlah Customer Rating (1-5)')
    x_namlah_driver_rating = fields.Integer(string='Namlah Driver Rating (1-5) — rating dari ojek untuk penumpang')

    # --- Assignment portal ---
    x_namlah_assignee_ids = fields.Many2many(
        'res.users',
        'project_task_x_namlah_assignee_rel',
        'task_id',
        'user_id',
        string='Namlah Assignees (Portal OK)',
        domain="[('x_namlah_is_assignable', '=', True)]",
    )
    # Antrean izin record-level yang diajukan dari task ini.
    x_namlah_data_access_ids = fields.One2many(
        'x_namlah.data_access', 'x_task_id', string='Pengajuan Akses Data',
    )

    # Mesin siklus hidup misi. Service API di `mission_service.py` sengaja
    # mendelegasikan ke create()/write() di sini agar guard + event publish
    # terjadi tepat satu kali (tidak ada duplikasi event misi.*).

    x_namlah_needs_validation = fields.Boolean(
        string='Namlah Perlu Validasi',
        compute='_compute_x_namlah_needs_validation',
        help='True bila stage task mengandung validasi/review/laporan/approval.',
    )

    @api.depends('stage_id.name')
    def _compute_x_namlah_needs_validation(self):
        for task in self:
            name = (task.stage_id.name or '').lower()
            task.x_namlah_needs_validation = any(hint in name for hint in _VALIDATION_STAGE_HINTS)

    def _namlah_resolve_work_template(self):
        """Resolve x_namlah.work.template dari x_namlah_template_code."""
        self.ensure_one()
        code = (self.x_namlah_template_code or '').strip()
        if not code:
            return self.env['x_namlah.work.template']
        Template = self.env['x_namlah.work.template'].sudo()
        return Template.search([('x_code', '=', code)], limit=1)

    def _namlah_check_fold_guard(self):
        """Blok perpindahan ke stage lipat (terminal) bila proof masih wajib."""
        if self.env.context.get('namlah_force_fold'):
            return
        for task in self:
            stage = task.stage_id
            proof = (task.x_namlah_proof_status or 'none')
            if stage and stage.fold and proof in ('required', 'pending'):
                raise UserError(_(
                    'Task "%(name)s" tidak bisa masuk stage terminal "%(stage)s": '
                    'proof berstatus %(proof)s (wajib/menunggu keputusan) belum selesai. '
                    'Proses proof terlebih dahulu, atau pakai namlah_set_stage(force=True, reason=...).',
                    name=task.name, stage=stage.name, proof=proof,
                ))

    def _namlah_check_template_proof_guard(self, old_stages=None):
        """Enforce template proof_schema/audit on stage transitions.

        Backward compatible: only enforced when template resolves and has a
        proof_schema with required items. Force via namlah_force_fold context
        is allowed (audit is emitted by caller/service).
        """
        if self.env.context.get('namlah_force_fold'):
            return
        old_stages = old_stages or {}
        for task in self:
            stage = task.stage_id
            old_stage = old_stages.get(task.id)
            if not stage or stage == old_stage:
                continue
            template = task._namlah_resolve_work_template()
            if not template:
                continue
            schema = template.x_proof_schema
            if not schema:
                continue
            try:
                from .template_application import proof_types_satisfied
            except Exception:
                from odoo.addons.namlah_project.models.template_application import proof_types_satisfied
            ok, missing, errs = proof_types_satisfied(schema, task.x_namlah_proof_payload)
            if errs:
                _logger.warning(
                    'Template proof schema/payload invalid for task %s template %s: %s',
                    task.id, template.x_code, errs,
                )
            # Enforce when moving to terminal stage or when schema requires proofs.
            if stage.fold and (not ok or missing):
                task._namlah_publish_event(
                    'template.proof_rejected',
                    task,
                    (task.x_namlah_semut_id or '').strip() or f'uid={self.env.uid}',
                    task.x_namlah_koloni_code or '',
                    f'tpl_proof_{task.id}_{stage.id}_{task.x_namlah_proof_status or "none"}',
                    {
                        'task_id': task.id,
                        'template_code': template.x_code,
                        'template_version': template.x_version,
                        'stage_id': stage.id,
                        'stage_name': stage.name,
                        'missing_proof_types': missing,
                        'errors': errs,
                    },
                )
                raise UserError(_(
                    'Task "%(name)s" tidak bisa masuk stage "%(stage)s": '
                    'proof template %(tpl)s belum lengkap. Missing: %(missing)s. '
                    'Kirim proof payload terlebih dahulu atau pakai force dengan alasan.',
                    name=task.name,
                    stage=stage.name,
                    tpl=template.x_code or template.x_name,
                    missing=', '.join(missing) if missing else ', '.join(errs),
                ))
            if template.x_audit_required:
                task._namlah_publish_event(
                    'template.stage_transition',
                    task,
                    (task.x_namlah_semut_id or '').strip() or f'uid={self.env.uid}',
                    task.x_namlah_koloni_code or '',
                    f'tpl_stage_{task.id}_{stage.id}_{(old_stage.id if old_stage else 0)}',
                    {
                        'task_id': task.id,
                        'template_code': template.x_code,
                        'template_version': template.x_version,
                        'from_stage': old_stage.name if old_stage else '',
                        'to_stage': stage.name,
                        'proof_ok': ok,
                        'missing_proof_types': missing,
                    },
                )

    def _namlah_publish_event(self, event_type, task, aktor, koloni, kunci_idempoten, payload):
        """Append-only event log + hook. Tidak boleh gagal mengacau task write."""
        try:
            env = self.env(user=2, su=True)  # service env
            # Perbaikan Fase 1: event mengikuti company misi, bukan company default
            # user service (uid=2 = PT Lokal Karya Bakti). Tanpa ini semua event
            # tersembunyi dari restriction multi-company milik koloni/Ratu setempat.
            company = task.company_id or self.env.company
            event = env['x_namlah.event'].create({
                'x_event_id': f'ev_{_ulid_now()}',
                'x_type': event_type,
                'x_waktu': _now_utc(),
                'company_id': company.id,
                # Perbaikan Fase 1: field yang benar adalah x_namlah_source_app.
                # Sebelumnya x_namlah_asal tidak terdefinisi -> event selalu gagal dibuat.
                'x_asal': (task.x_namlah_source_app or 'lokal.or.id'),
                'x_aktor': aktor or 'uid=%s' % self.env.uid,
                'x_koloni': koloni or (task.x_namlah_koloni_code or ''),
                'x_kunci_idempoten': kunci_idempoten,
                'x_payload': payload,
                'x_task_id': task.id,
            })
            hook_payload = dict(payload or {})
            hook_payload['event_id'] = event.x_event_id
            task._namlah_on_mission_event(event_type, hook_payload)
        except Exception:
            # Event/hook gagal harus tetap tidak membatalkan write task.
            _logger.exception('Namlah: gagal publish event %s untuk task %s', event_type, task.id)

    @api.model_create_multi
    def create(self, vals_list):
        tasks = super().create(vals_list)
        tasks._namlah_check_fold_guard()
        # Publish misi.dibuat for each created task that has a koloni code
        for task in tasks:
            koloni = (task.x_namlah_koloni_code or '').strip()
            if not koloni:
                continue
            aktor = (task.x_namlah_semut_id or '').strip() or f'uid={self.env.uid}'
            kunci = f'create_{task.id}'
            payload = {
                'task_id': task.id,
                'task_name': task.name,
                'koloni': koloni,
                'plan_code': task.x_namlah_plan_code or '',
                'project_id': task.project_id.id if task.project_id else None,
                'assignee_count': len(task.user_ids),
                'template_code': task.x_namlah_template_code or '',
            }
            self._namlah_publish_event('misi.dibuat', task, aktor, koloni, kunci, payload)
            if not task.user_ids:
                self._namlah_publish_event(
                    'task.direct_record',
                    task,
                    aktor,
                    koloni,
                    f'direct_{task.id}',
                    {
                        'task_id': task.id,
                        'task_name': task.name,
                        'template_code': task.x_namlah_template_code or '',
                        'reason': 'no_assignee',
                    },
                )
            if not (task.x_namlah_template_code or '').strip():
                self._namlah_publish_event(
                    'task.untemplated',
                    task,
                    aktor,
                    koloni,
                    f'untemplated_{task.id}',
                    {
                        'task_id': task.id,
                        'task_name': task.name,
                        'project_id': task.project_id.id if task.project_id else None,
                        'reason': 'missing_template_code',
                    },
                )
        return tasks

    _NAMLAH_AUDIT_FIELDS = (
        'name', 'active', 'project_id', 'user_ids', 'stage_id',
        'x_namlah_template_code', 'x_namlah_proof_status',
        'x_namlah_proof_payload', 'x_namlah_koloni_code',
    )

    @staticmethod
    def _namlah_audit_value(value):
        if hasattr(value, 'ids'):
            return value.ids
        if hasattr(value, 'id'):
            return value.id
        return value

    def write(self, vals):
        tracked = [f for f in self._NAMLAH_AUDIT_FIELDS if f in vals]
        old_stages = {t.id: t.stage_id for t in self}
        old_assignees = {t.id: set(t.user_ids.ids) for t in self}
        old_audit = {}
        if tracked:
            for task in self:
                old_audit[task.id] = {f: self._namlah_audit_value(task[f]) for f in tracked}
        result = super().write(vals)
        if 'stage_id' in vals:
            self._namlah_check_fold_guard()
            self._namlah_check_template_proof_guard(old_stages)
        # Publish events
        for task in self:
            koloni = (task.x_namlah_koloni_code or '').strip()
            if not koloni:
                continue
            aktor = (task.x_namlah_semut_id or '').strip() or f'uid={self.env.uid}'
            old_st = old_stages.get(task.id)
            new_st = task.stage_id
            # Stage changed -> maybe folded (terminal) -> misi.selesai
            if 'stage_id' in vals and old_st != new_st and new_st and new_st.fold:
                kunci = f'stage_fold_{task.id}_{new_st.id}'
                payload = {
                    'task_id': task.id,
                    'task_name': task.name,
                    'koloni': koloni,
                    'old_stage': old_st.name if old_st else '',
                    'new_stage': new_st.name,
                }
                self._namlah_publish_event('misi.selesai', task, aktor, koloni, kunci, payload)
            # Assignee ditambahkan -> misi.diambil.
            if 'user_ids' in vals:
                old_set = old_assignees.get(task.id, set())
                new_set = set(task.user_ids.ids)
                added = new_set - old_set
                if added:
                    kunci = f'assign_{task.id}_{min(added)}'
                    payload = {
                        'task_id': task.id,
                        'task_name': task.name,
                        'koloni': koloni,
                        'assignee_ids': sorted(added),
                    }
                    self._namlah_publish_event('misi.diambil', task, aktor, koloni, kunci, payload)
            # Before/after audit for sensitive changes (P3 control/audit minimum).
            if tracked:
                before = old_audit.get(task.id, {})
                after = {f: self._namlah_audit_value(task[f]) for f in tracked}
                changes = {f: {'before': before.get(f), 'after': after.get(f)}
                           for f in tracked if before.get(f) != after.get(f)}
                if changes:
                    self._namlah_publish_event(
                        'task.audit.write',
                        task, aktor, koloni,
                        f'audit_write_{task.id}_{_ulid_now()}',
                        {'task_id': task.id, 'task_name': task.name, 'changes': changes},
                    )
        return result


    def namlah_set_active(self, active, actor=None, reason=None):
        """Aktifkan/nonaktifkan misi lewat Service API + event audit.

        Penulisan ``active`` memakai hak service. Event ``misi.audit`` sengaja
        dipakai (bukan ``misi.dibuat``) agar tidak menduplikasi event yang
        sudah terbit saat task dibuat. Event tetap fail-silent lewat
        ``_namlah_publish_event()``.

        :param bool active: True = aktifkan, False = arsipkan misi
        :param actor: Semut-ID (str) atau dict ``{'semutId': ...}``
        :param str reason: alasan perubahan (dicatat di payload event)
        :return: self (untuk chaining)
        """
        self.ensure_one()
        status = bool(active)
        self.sudo().write({'active': status})

        if isinstance(actor, dict):
            actor_label = (actor.get('semutId') or actor.get('semut_id') or '').strip()
        else:
            actor_label = (actor or '').strip()
        actor_label = actor_label or (self.x_namlah_semut_id or '').strip() or f'uid={self.env.uid}'
        reason_text = (reason or '').strip() if isinstance(reason, str) else (str(reason) if reason else '')
        koloni = (self.x_namlah_koloni_code or '').strip()
        payload = {
            'task_id': self.id,
            'task_name': self.name,
            'active': status,
            'action': 'diaktifkan' if status else 'dinonaktifkan',
            'actor': actor_label,
            'reason': reason_text,
        }
        kunci = f'active_{self.id}_{int(status)}_{_ulid_now()}'
        self._namlah_publish_event('misi.audit', self, actor_label, koloni, kunci, payload)
        return self

    # ------------------------------------------------------- akses data UI
    def action_namlah_request_access(self):
        """Buka form pengajuan akses dengan konteks misi ini."""
        self.ensure_one()
        partner = self.env.user.partner_id
        code = (self.x_namlah_template_code or '').strip()
        template = self.env['x_namlah.work.template'].sudo()
        if code:
            template = template.search([('x_code', '=', code)], limit=1)
        return {
            'type': 'ir.actions.act_window',
            'name': 'Ajukan Akses Data',
            'res_model': 'x_namlah.data_access',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_x_task_id': self.id,
                'default_x_template_id': template.id if template else False,
                'default_x_partner_id': partner.id,
                'default_x_model': 'project.task',
                'default_x_res_id': self.id,
                'default_x_operation': 'read',
                'default_x_role_code': partner.x_namlah_role_code or self.x_namlah_role_code or '',
                'default_x_koloni_code': (
                    self.x_namlah_koloni_code or partner.x_namlah_koloni_code or ''
                ),
            },
        }

    def action_namlah_view_access(self):
        """Lihat semua pengajuan akses yang bertaut ke misi ini."""
        self.ensure_one()
        code = (self.x_namlah_template_code or '').strip()
        template = self.env['x_namlah.work.template'].sudo()
        if code:
            template = template.search([('x_code', '=', code)], limit=1)
        return {
            'type': 'ir.actions.act_window',
            'name': 'Pengajuan Akses Data',
            'res_model': 'x_namlah.data_access',
            'view_mode': 'tree,form',
            'domain': [('x_task_id', '=', self.id)],
            'context': {
                'default_x_task_id': self.id,
                'default_x_template_id': template.id if template else False,
            },
        }

    def action_namlah_review_access(self):
        """Antrean pengajuan `requested` untuk Ratu/admin pada misi ini."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Tinjau Pengajuan Akses',
            'res_model': 'x_namlah.data_access',
            'view_mode': 'tree,form',
            'domain': [('x_task_id', '=', self.id), ('x_state', '=', 'requested')],
            'context': {'default_x_task_id': self.id},
        }
