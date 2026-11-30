"""Staging smoke script for template application + proof-gate.

Usage (inside Odoo shell):
    odoo shell -d <staging_db> -c <odoo.conf> < namlah-odoo-addons/namlah_project/scripts/smoke_template_application.py

Or copy/paste the body in `odoo shell`. Expects module namlah_project upgraded.
"""

import json


def run(env):
    Template = env['x_namlah.work.template'].sudo()
    App = env['x_namlah.template.application'].sudo()
    Project = env['project.project'].sudo().create({'name': 'SMOKE Sarang Semut Project'})
    stage_open = env['project.task.type'].sudo().create({'name': 'Smoke Open', 'sequence': 1})
    stage_done = env['project.task.type'].sudo().create({'name': 'Smoke Done', 'sequence': 99, 'fold': True})
    Project.type_ids = [(6, 0, [stage_open.id, stage_done.id])]

    tpl = Template.create({
        'x_code': 'SMK-RUNTIME-01',
        'x_name': 'Smoke Runtime Template',
        'x_kind': 'misi',
        'x_menu_code': 'aktivitas',
        'x_step_codes': 'mulai,selesai',
        'x_required_proof': 'required',
        'x_proof_schema': json.dumps([{'type': 'gps', 'required': True}]),
        'x_audit_required': True,
        'x_creates_record': 'task',
    })

    app = App.create({'x_template_id': tpl.id, 'x_koloni_code': 'SMK-KOL'})
    app.action_apply()
    assert app.x_state == 'active', app.x_state
    app.action_revoke('smoke')
    assert app.x_state == 'revoked', app.x_state

    task = env['project.task'].sudo().create({
        'name': 'Smoke Proof Task',
        'project_id': Project.id,
        'stage_id': stage_open.id,
        'x_namlah_template_code': tpl.x_code,
        'x_namlah_koloni_code': 'SMK-KOL',
        'x_namlah_proof_status': 'required',
    })

    blocked = False
    try:
        task.write({'stage_id': stage_done.id})
    except Exception:
        blocked = True
    assert blocked, 'expected proof gate to block fold transition'

    task.namlah_submit_proof('submitted', proof_payload={'items': [{'type': 'gps', 'lat': 0, 'lng': 0}]})
    task.write({'stage_id': stage_done.id})
    assert task.stage_id.id == stage_done.id
    print('SMOKE_OK', app.id, task.id)


if 'env' in globals():
    run(env)
