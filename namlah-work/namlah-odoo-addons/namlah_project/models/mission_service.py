"""Service API untuk siklus hidup misi Namlah (Fase 1).

Semua modul konsumen (namlah_api, portal, catalog, jastip, notifikasi)
SEBAIKNYA memakai method di file ini, bukan menulis ``stage_id`` /
``x_namlah_proof_status`` langsung dari controller.

Prinsip penting: method di sini **mendelegasikan** ke ``create()`` / ``write()``
di ``project_task.py``. Mesin itu yang menjalankan guard fold dan mempublish
event ``misi.*`` tepat satu kali. Satu-satunya pengecualian adalah event audit
``misi.audit`` untuk aksi ``force=True`` pada ``namlah_set_stage()``: alasan
paksa harus tercatat terpisah dari event ``misi.selesai`` bawaan ``write()``.
"""

import json
from uuid import uuid4

from odoo import _, api, models
from odoo.exceptions import UserError

# Satu-satunya daftar status proof yang valid. Konsumen (termasuk
# namlah_api/controllers/task.py) mengimpor konstanta ini dari sini sejak Fase 2.
#
# ``pending`` sengaja dipertahankan sebagai status resmi: pengajuan role, join
# koloni, dan tugas foto memakainya sebagai state "menunggu keputusan Ratu",
# lengkap dengan domain filter di DB. Guard fold memperlakukannya seperti
# ``required`` (lihat project_task.py) sehingga tidak bisa ditutup sebelum
# diputuskan.
_NAMLAH_PROOF_STATUSES = frozenset({
    'none', 'required', 'pending', 'submitted', 'approved', 'rejected',
})

# Field yang hanya boleh ditulis lewat method Service API, bukan lewat extra_vals.
_PROTECTED_TASK_VALS = frozenset({'stage_id', 'x_namlah_proof_status'})

# Fallback stage untuk namlah_decide_proof bila caller tidak memberi kode eksplisit.
_APPROVE_STEP_HINTS = ('approved', 'done', 'selesai', 'terbit')
_REJECT_STEP_HINTS = ('rejected', 'ditolak')


class ProjectTaskMissionService(models.Model):
    _inherit = 'project.task'

    # ------------------------------------------------------------------ hook
    def _namlah_on_mission_event(self, event_type, payload):
        """Hook efek samping, dipanggil owner setelah event berhasil ditulis.

        Modul konsumen (WA/Telegram/dsb.) cukup meng-override method ini pada
        Fase 2, tanpa perlu meng-override ``write()`` lagi.

        Default: tidak melakukan apa pun. Dipanggil di dalam blok fail-silent
        ``_namlah_publish_event()``, jadi exception di sini tidak membatalkan
        write task.
        """
        return True

    # --------------------------------------------------------------- helpers
    @api.model
    def _namlah_safe_extra_vals(self, extra_vals):
        """Field tambahan untuk write, tanpa domain stage/proof.

        Dipakai agar konsumen tetap bisa mengirim field non-domain (mis.
        ``x_namlah_fare``) lewat satu panggilan Service API, sambil menjamin
        tidak ada jalan pintas menulis ``stage_id`` / proof langsung.
        """
        return {
            k: v for k, v in (extra_vals or {}).items()
            if k not in _PROTECTED_TASK_VALS
        }

    @api.model
    def _namlah_resolve_stage(self, stage, stage_code, project):
        """Terima stage (record/id) ATAU kode; kembalikan record stage."""
        Stage = self.env['project.task.type']
        if stage is not None:
            if isinstance(stage, int):
                stage = Stage.browse(stage)
            return stage.exists()
        return self.namlah_stage_for(stage_code, project)

    def _namlah_actor_vals(self, actor):
        """Ubah actor dict gaya API ({semutId, roleCode}) jadi vals field task."""
        if not actor:
            return {}
        vals = {}
        semut = (actor.get('semutId') or '').strip()
        role = (actor.get('roleCode') or '').strip()
        if semut:
            vals['x_namlah_semut_id'] = semut
        if role:
            vals['x_namlah_role_code'] = role
        return vals

    @api.model
    def _namlah_validate_proof(self, status):
        status = (status or '').strip().lower()
        if status not in _NAMLAH_PROOF_STATUSES:
            raise UserError(_(
                'Status proof tidak dikenal: %(status)s. Nilai yang valid: %(valid)s.',
                status=status, valid=', '.join(sorted(_NAMLAH_PROOF_STATUSES)),
            ))
        return status

    # ----------------------------------------------------------- resolver
    @api.model
    def namlah_stage_for(self, step_code, project=None):
        """Resolve ``step_code`` -> project.task.type.

        Prioritas: ``x_namlah_sop_step_code`` persis, lalu ``name ilike``.
        Jika ``project`` diberikan, pencarian dibatasi stage project itu dulu,
        baru fallback global. Mengembalikan recordset kosong bila tidak ada.
        """
        code = (step_code or '').strip()
        if not code:
            return self.env['project.task.type']

        Stage = self.env['project.task.type']
        base_domain = [('project_ids', 'in', project.ids)] if project else []

        stage = Stage.search(base_domain + [('x_namlah_sop_step_code', '=', code)], limit=1)
        if not stage:
            stage = Stage.search(base_domain + [('name', 'ilike', code)], limit=1)
        if not stage and project:
            stage = Stage.search([('x_namlah_sop_step_code', '=', code)], limit=1)
        if not stage and project:
            stage = Stage.search([('name', 'ilike', code)], limit=1)
        return stage

    # ----------------------------------------------------------- service API
    @api.model
    def namlah_create_mission(self, vals):
        """Buat misi baru.

        Menambah validasi proof + meneruskan ke ``create()`` milik owner,
        sehingga event ``misi.dibuat`` terbit otomatis untuk task berkode koloni.

        :param dict vals: vals `project.task` (disarankan: x_namlah_koloni_code,
            x_namlah_template_code, x_namlah_plan_code, x_namlah_source_app)
        :return: task yang dibuat
        """
        vals = dict(vals or {})
        if 'x_namlah_proof_status' in vals:
            vals['x_namlah_proof_status'] = self._namlah_validate_proof(vals['x_namlah_proof_status'])
        return self.create(vals)

    def namlah_assign(self, user_ids, actor=None):
        """Tetapkan assignee misi.

        Event ``misi.diambil`` otomatis terbit lewat ``write()`` untuk setiap
        assignee baru; assignee yang sudah ada tidak memicu event ulang
        (idempoten).

        :param user_ids: list/dict penulisan Many2many Odoo, mis. ``[(6, 0, [12])]``
        """
        vals = {
            'user_ids': user_ids,
            # Portal memakai field ini (LIHAT project_task.py); keduanya harus
            # sinkron supaya assignee tidak hilang saat caller memakai Service API.
            'x_namlah_assignee_ids': user_ids,
        }
        vals.update(self._namlah_actor_vals(actor))
        return self.write(vals)

    def namlah_set_stage(self, stage_code=None, actor=None, proof_status=None,
                         force=False, reason=None, mobile_status=None,
                         extra_vals=None, stage=None):
        """Pindahkan misi ke stage berdasarkan ``step_code`` / nama stage.

        - ``stage`` boleh berisi record/id stage yang sudah di-resolve caller;
          bila kosong, ``stage_code`` dipakai (kompatibel dengan Fase 1).
        - Stage dengan ``x_namlah_required_proof`` otomatis menetapkan
          ``proof_status='required'`` bila caller tidak mengirim ``proof_status``.
          Status ``pending`` tidak ditimpa (masih menunggu keputusan Ratu).
        - Guard fold tetap berlaku. Gunakan ``force=True`` HANYA untuk aksi
          istimewa Ratu/Admin; ``reason`` wajib diisi, kalau kosong naikkan
          ``UserError``. Alasan dicatat di chatter dan event audit.
        - Event ``misi.selesai`` terbit otomatis bila stage baru ``fold=True``.
          Untuk ``force=True`` tetap terbit event ``misi.audit`` berisi alasan
          (tambahan, tidak menggantikan event bawaan ``write()``).

        :return: self (untuk chaining)
        """
        code = (stage_code or '').strip()
        if not code and stage is None:
            raise UserError(_('stage_code wajib diisi untuk namlah_set_stage().'))
        alasan = (reason or '').strip() if isinstance(reason, str) else (str(reason) if reason else '')
        if force and not alasan:
            raise UserError(_('Alasan (reason) wajib diisi bila memakai force=True.'))

        proof_override = None
        if proof_status is not None:
            proof_override = self._namlah_validate_proof(proof_status)
        extra = self._namlah_safe_extra_vals(extra_vals)
        actor_vals = self._namlah_actor_vals(actor)

        for task in self:
            resolved = self._namlah_resolve_stage(stage, code, task.project_id)
            if not resolved:
                raise UserError(_(
                    'Stage dengan kode "%(code)s" tidak ditemukan untuk project "%(project)s".',
                    code=code or (resolved.name if resolved else '-'),
                    project=task.project_id.name or '-',
                ))
            required = (resolved.x_namlah_required_proof or '').strip()
            current = (task.x_namlah_proof_status or 'none')
            if proof_override is not None:
                proof = proof_override
            elif current in ('none', 'required'):
                proof = 'required' if required else 'none'
            else:
                # submitted/pending/approved/rejected tidak boleh ditimpa jadi
                # required, kalau tidak task yang sudah diproses akan diblokir guard.
                proof = current
            vals = {
                'stage_id': resolved.id,
                'x_namlah_proof_status': proof,
                'x_namlah_mobile_status': mobile_status if mobile_status is not None else 'synced',
                **actor_vals,
                **extra,
            }
            task.with_context(namlah_force_fold=force).write(vals)
            if force and alasan:
                task.message_post(
                    body=_('Perpindahan stage dipaksa (force=True). Alasan: %s') % alasan,
                    subtype_xmlid='mail.mt_note',
                )
                # Tetap audit: write() sudah mempublish misi.selesai bila stage
                # fold, tapi aksi paksa butuh jejak alasan yang terpisah.
                aktor = actor_vals.get('x_namlah_semut_id') or f'uid={self.env.uid}'
                task._namlah_publish_event(
                    'misi.audit', task, aktor, task.x_namlah_koloni_code or '',
                    f'force_stage_{task.id}_{resolved.id}_{uuid4().hex[:8]}',
                    {
                        'task_id': task.id,
                        'task_name': task.name,
                        'event': 'stage_forced',
                        'stage_id': resolved.id,
                        'stage_name': resolved.name,
                        'actor': aktor,
                        'reason': alasan,
                    },
                )
        return self

    def namlah_submit_proof(self, status, note=None, actor=None,
                            mobile_status=None, extra_vals=None, proof_payload=None):
        """Perbarui status proof misi + catatan chatter. Tidak mengubah stage.

        ``mobile_status`` hanya ditulis bila diberikan; field lain di luar
        domain boleh lewat ``extra_vals`` (filter ``stage_id``/proof berlaku).
        ``proof_payload`` (dict/list/JSON string) disimpan ke x_namlah_proof_payload.
        Bila template punya proof_schema, payload divalidasi dan event audit
        template.proof_submitted diterbitkan (backward compatible).
        """
        from .template_application import normalize_proof_payload, proof_types_satisfied

        status = self._namlah_validate_proof(status)
        for task in self:
            vals = {'x_namlah_proof_status': status, **self._namlah_actor_vals(actor)}
            if mobile_status is not None:
                vals['x_namlah_mobile_status'] = mobile_status
            normalized = None
            missing = []
            errs = []
            template = task._namlah_resolve_work_template()
            if proof_payload is not None:
                try:
                    normalized = normalize_proof_payload(proof_payload)
                except Exception as exc:
                    raise UserError(_('Proof payload tidak valid: %s') % exc)
                vals['x_namlah_proof_payload'] = json.dumps(normalized, ensure_ascii=False)
                if template and template.x_proof_schema:
                    _ok, missing, errs = proof_types_satisfied(template.x_proof_schema, normalized)
            vals.update(self._namlah_safe_extra_vals(extra_vals))
            task.write(vals)
            body = note or _('Proof status → %s (lewat Service API Namlah).') % status
            if missing or errs:
                body += _('\nTemplate proof check: missing=%(missing)s errors=%(errs)s') % {
                    'missing': ', '.join(missing) if missing else '-',
                    'errs': ', '.join(errs) if errs else '-',
                }
            task.message_post(body=body, subtype_xmlid='mail.mt_note')
            if proof_payload is not None and template:
                aktor = vals.get('x_namlah_semut_id') or f'uid={self.env.uid}'
                task._namlah_publish_event(
                    'template.proof_submitted',
                    task,
                    aktor,
                    task.x_namlah_koloni_code or '',
                    f'tpl_proof_submit_{task.id}_{uuid4().hex[:8]}',
                    {
                        'task_id': task.id,
                        'template_code': template.x_code or '',
                        'status': status,
                        'missing_proof_types': missing,
                        'errors': errs,
                    },
                )
        return self

    def namlah_decide_proof(self, approve, actor=None,
                            approve_stage_code=None, reject_stage_code=None,
                            stage=None, mobile_status=None):
        """Setujui/tolak proof sekaligus tutup misi ke stage terminal.

        Urutan: tulis proof + mobile_status dulu, lalu pindahkan stage. Karena
        proof sudah bukan ``required``/``pending``, guard fold tidak menolak.

        :param bool approve: True = approved, False = rejected
        :param str approve_stage_code: opsional, step_code stage hasil setujui
        :param str reject_stage_code: opsional, step_code stage hasil tolak
        :param stage: opsional, record/id stage yang sudah di-resolve caller
            (dipakai bila alur lama sudah memilih stage terakhir project)
        :return: self
        """
        status = 'approved' if approve else 'rejected'
        self.write({
            'x_namlah_proof_status': status,
            'x_namlah_mobile_status': mobile_status if mobile_status is not None else 'done',
            **self._namlah_actor_vals(actor),
        })

        explicit = approve_stage_code if approve else reject_stage_code
        hints = _APPROVE_STEP_HINTS if approve else _REJECT_STEP_HINTS
        for task in self:
            resolved = self._namlah_resolve_stage(stage, explicit, task.project_id)
            if not resolved and not stage:
                for hint in hints:
                    resolved = self.namlah_stage_for(hint, task.project_id)
                    if resolved:
                        break
            if resolved and task.stage_id != resolved:
                task.write({'stage_id': resolved.id})
        return self

    def namlah_submit_template_proof(self, proof_payload, actor=None, mobile_status='submitted'):
        """Simpan proof payload JSON dan validasi terhadap template proof_schema.

        Tidak memaksa pindah stage. Mengembalikan hasil validasi per task.
        """
        from .template_application import proof_types_satisfied, normalize_proof_payload

        results = []
        for task in self:
            try:
                normalized = normalize_proof_payload(proof_payload)
            except Exception as exc:
                raise UserError(_('Proof payload tidak valid: %s') % exc)
            vals = {
                'x_namlah_proof_payload': json.dumps(normalized, ensure_ascii=False),
                'x_namlah_mobile_status': mobile_status,
                **self._namlah_actor_vals(actor),
            }
            # If payload satisfies required schema, mark submitted (not approved).
            template = task._namlah_resolve_work_template()
            ok, missing, errs = (True, [], [])
            if template and template.x_proof_schema:
                ok, missing, errs = proof_types_satisfied(template.x_proof_schema, normalized)
            if ok and template and template.x_proof_schema:
                vals['x_namlah_proof_status'] = 'submitted'
            task.write(vals)
            task._namlah_publish_event(
                'template.proof_submitted',
                task,
                vals.get('x_namlah_semut_id') or f'uid={self.env.uid}',
                task.x_namlah_koloni_code or '',
                f'tpl_proof_submit_{task.id}_{uuid4().hex[:8]}',
                {
                    'task_id': task.id,
                    'template_code': template.x_code if template else '',
                    'ok': ok,
                    'missing_proof_types': missing,
                    'errors': errs,
                },
            )
            results.append({'task_id': task.id, 'ok': ok, 'missing': missing, 'errors': errs})
        return results
