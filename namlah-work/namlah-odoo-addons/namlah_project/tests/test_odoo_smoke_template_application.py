"""Odoo-runnable smoke tests for template application and proof-gate flow.

Safe for plain unittest discovery when Odoo is not installed (skipped).
Run in Odoo:
    odoo -d <db> -i namlah_project --test-tags=namlah_project_smoke --stop-after-init
"""

import json
import unittest

try:
    from odoo.exceptions import UserError
    from odoo.tests import TransactionCase, tagged
    ODOO_AVAILABLE = True
except Exception:  # pragma: no cover - plain python env
    UserError = Exception
    TransactionCase = unittest.TestCase
    def tagged(*args, **kwargs):
        def deco(c):
            return c
        return deco
    ODOO_AVAILABLE = False


@tagged('post_install', '-at_install', 'namlah_project_smoke')
class TestTemplateApplicationSmoke(TransactionCase):
    @classmethod
    def setUpClass(cls):
        if not ODOO_AVAILABLE:
            raise unittest.SkipTest('Odoo not installed')
        super().setUpClass()
        cls.Template = cls.env['x_namlah.work.template'].sudo()
        cls.App = cls.env['x_namlah.template.application'].sudo()
        cls.Project = cls.env['project.project'].sudo().create({'name': 'Smoke Project'})
        cls.stage_open = cls.env['project.task.type'].sudo().create({'name': 'Open', 'sequence': 1})
        cls.stage_done = cls.env['project.task.type'].sudo().create({'name': 'Done', 'sequence': 99, 'fold': True})
        cls.Project.type_ids = [(6, 0, [cls.stage_open.id, cls.stage_done.id])]

    def _make_template(self, code='SMK-01', schema=None):
        return self.Template.create({
            'x_code': code,
            'x_name': 'Smoke Template ' + code,
            'x_kind': 'misi',
            'x_menu_code': 'aktivitas',
            'x_step_codes': 'mulai,selesai',
            'x_required_proof': 'required' if schema else 'none',
            'x_proof_schema': json.dumps(schema) if schema else False,
            'x_audit_required': True,
            'x_creates_record': 'task',
        })

    def test_apply_revoke_application(self):
        if not ODOO_AVAILABLE:
            self.skipTest('Odoo not installed')
        tpl = self._make_template('SMK-APP-01')
        app = self.App.create({
            'x_template_id': tpl.id,
            'x_koloni_code': 'KOL-SMK',
        })
        self.assertEqual(app.x_state, 'draft')
        app.action_apply()
        self.assertEqual(app.x_state, 'active')
        self.assertTrue(app.x_applied_at)
        app.action_revoke('smoke revoke')
        self.assertEqual(app.x_state, 'revoked')
        self.assertEqual(app.x_revoke_reason, 'smoke revoke')

    def test_stage_proof_gate_and_submit_proof_payload(self):
        if not ODOO_AVAILABLE:
            self.skipTest('Odoo not installed')
        schema = [{'type': 'qr_product', 'required': True}, {'type': 'gps', 'required': True}]
        tpl = self._make_template('SMK-PROOF-01', schema=schema)
        task = self.env['project.task'].sudo().create({
            'name': 'Smoke Proof Task',
            'project_id': self.Project.id,
            'stage_id': self.stage_open.id,
            'x_namlah_template_code': tpl.x_code,
            'x_namlah_koloni_code': 'KOL-SMK',
            'x_namlah_proof_status': 'required',
        })
        # missing proof should block fold
        with self.assertRaises(UserError):
            task.write({'stage_id': self.stage_done.id})

        # submit payload via existing service API
        task.namlah_submit_proof('submitted', proof_payload={'items': [{'type': 'qr_product'}, {'type': 'gps', 'lat': 1, 'lng': 2}]})
        task.invalidate_recordset()
        self.assertEqual(task.x_namlah_proof_status, 'submitted')
        payload = json.loads(task.x_namlah_proof_payload)
        self.assertTrue(payload.get('items'))

        # now stage transition should be allowed
        task.write({'stage_id': self.stage_done.id})
        self.assertEqual(task.stage_id.id, self.stage_done.id)
        # P3 minimum: before/after audit event for sensitive write
        audit_events = self.env['x_namlah.event'].sudo().search([
            ('x_type', '=', 'task.audit.write'),
            ('x_task_id', '=', task.id),
        ])
        self.assertTrue(audit_events, 'expected task.audit.write event')
        changes = audit_events[0].x_payload.get('changes', {})
        self.assertIn('stage_id', changes)
        self.assertIn('before', changes['stage_id'])
        self.assertIn('after', changes['stage_id'])

    def test_direct_record_audit_and_apply_guards(self):
        if not ODOO_AVAILABLE:
            self.skipTest('Odoo not installed')
        Event = self.env['x_namlah.event'].sudo()
        tpl = self._make_template('SMK-GRD-01')
        app = self.App.create({'x_template_id': tpl.id, 'x_koloni_code': 'KOL-GRD'})
        app.action_apply()
        # duplicate active same template+koloni should fail
        app2 = self.App.create({'x_template_id': tpl.id, 'x_koloni_code': 'KOL-GRD'})
        with self.assertRaises(UserError):
            app2.action_apply()
        # re-apply/re-revoke guard
        with self.assertRaises(UserError):
            app.action_apply()
        app.action_revoke('done')
        with self.assertRaises(UserError):
            app.action_revoke('again')

        # direct record: task created with koloni but no assignees emits audit
        task = self.env['project.task'].sudo().create({
            'name': 'No Assignee Task',
            'project_id': self.Project.id,
            'stage_id': self.stage_open.id,
            'x_namlah_koloni_code': 'KOL-GRD',
            'user_ids': [(6, 0, [])],
        })
        events = Event.search([('x_koloni', '=', 'KOL-GRD'), ('x_type', 'in', ['misi.dibuat', 'task.direct_record', 'task.untemplated'])])
        types = set(events.mapped('x_type'))
        self.assertIn('misi.dibuat', types)
        self.assertIn('task.direct_record', types)
        self.assertIn('task.untemplated', types)

        # P1/P3: template.application before/after audit
        ta_audits = Event.search([('x_type', '=', 'template.application.audit')])
        self.assertTrue(ta_audits, 'expected template.application.audit events')
        ta_changes = ta_audits[0].x_payload.get('changes', {})
        self.assertTrue(ta_changes)

        # P1/P3: project.project before/after audit
        proj = self.Project.sudo()
        proj.write({'x_namlah_template_code': 'AUDIT-SMK'})
        proj_audits = Event.search([('x_type', '=', 'project.audit.write')])
        self.assertTrue(proj_audits, 'expected project.audit.write event')
        pchanges = proj_audits[0].x_payload.get('changes', {})
        self.assertIn('x_namlah_template_code', pchanges)
