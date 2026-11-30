"""/api/koloni/kanban — papan mission per koloni (kontrak sama dengan Next)."""
from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import get_actor, json_error, json_ok, koloni_scope_error, service_env


class NamlahKoloni(http.Controller):
    @namlah_route('/api/koloni/kanban', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def kanban(self, koloniCode=None):
        actor = get_actor()
        koloni_code = (koloniCode or request.httprequest.args.get('koloniCode') or '').strip()
        denied = koloni_scope_error(actor, koloni_code)
        if denied is not None:
            return denied

        env = service_env()
        projects = env['project.project'].search([('x_namlah_koloni_code', '=', koloni_code)], limit=12, order='id asc')
        if not projects:
            return json_ok({'projects': [], 'phases': [], 'tasks': []})

        stages = env['project.task.type'].search([('project_ids', 'in', projects.ids)], order='sequence asc')
        tasks = env['project.task'].search(
            [('project_id', 'in', projects.ids)],
            order='write_date desc',
            limit=200,
        )

        names = {}
        user_ids = set()
        for task in tasks:
            user_ids.update(task.user_ids.ids)
        if user_ids:
            for user in env['res.users'].browse(list(user_ids)):
                names[user.id] = (user.name or user.login or '').strip()

        def _f(rec, name, default=''):
            return rec[name] if name in rec._fields else default

        def _task_payload(task, stage_name=None):
            milestone = task.milestone_id
            subtasks = task.child_ids.filtered(lambda c: c.active)
            tags = [{'id': t.id, 'name': t.name} for t in task.tag_ids] if 'tag_ids' in task._fields else []
            partner = task.partner_id if 'partner_id' in task._fields else False
            return {
                'id': task.id,
                'name': task.name,
                'stage': stage_name or (task.stage_id.name if task.stage_id else ''),
                'stageId': task.stage_id.id if task.stage_id else None,
                'project': task.project_id.name or 'Project',
                'projectId': task.project_id.id,
                'company': task.company_id.name if task.company_id else '',
                'koloniCode': _f(task, 'x_namlah_koloni_code', '') or '',
                'userNames': [names[i] for i in task.user_ids.ids if i in names],
                'deadline': (task.date_deadline.strftime('%Y-%m-%d') if task.date_deadline else None),
                'dateAssign': (task.date_assign.strftime('%Y-%m-%d %H:%M') if _f(task, 'date_assign') else None),
                'description': task.description or '',
                'priority': str(task.priority or '0'),
                'kanbanState': _f(task, 'state', 'normal') or 'normal',
                'sequence': task.sequence if 'sequence' in task._fields else 10,
                'parentId': task.parent_id.id if task.parent_id else None,
                'partnerName': partner.name if partner else '',
                'tags': tags,
                'proofStatus': _f(task, 'x_namlah_proof_status', '') or '',
                'roleCode': _f(task, 'x_namlah_role_code', '') or '',
                'sourceApp': _f(task, 'x_namlah_source_app', '') or '',
                'templateCode': _f(task, 'x_namlah_template_code', '') or '',
                'planCode': _f(task, 'x_namlah_plan_code', '') or '',
                'jobKind': _f(task, 'x_namlah_job_kind', '') or '',
                'pickup': _f(task, 'x_namlah_pickup', '') or '',
                'dropoff': _f(task, 'x_namlah_dropoff', '') or '',
                'fare': _f(task, 'x_namlah_fare', 0) or 0,
                'earnings': _f(task, 'x_namlah_earnings', 0) or 0,
                'milestone': ({
                    'id': milestone.id,
                    'name': milestone.name,
                    'deadline': (milestone.deadline.strftime('%Y-%m-%d') if milestone.deadline else None),
                    'isReached': bool(milestone.is_reached),
                } if milestone else None),
                'subtasks': [{
                    'id': c.id,
                    'name': c.name,
                    'stage': c.stage_id.name if c.stage_id else '',
                    'state': c.state if 'state' in c._fields else '',
                    'priority': str(c.priority or '0'),
                    'deadline': (c.date_deadline.strftime('%Y-%m-%d') if c.date_deadline else None),
                } for c in subtasks[:20]],
                'subtaskCount': len(subtasks),
                'subtaskDoneCount': len(subtasks.filtered(lambda c: c.state in ('1_done', '1_canceled') if 'state' in c._fields else False)),
            }

        phases = []
        for stage in stages:
            stage_tasks = []
            for task in tasks:
                if not task.stage_id or task.stage_id.id != stage.id:
                    continue
                stage_tasks.append(_task_payload(task, stage.name))
            phases.append({'id': stage.id, 'name': stage.name, 'sequence': stage.sequence, 'tasks': stage_tasks})

        milestones = env['project.milestone'].search([('project_id', 'in', projects.ids)], order='deadline asc, id asc')
        return json_ok({
            'projects': [{
                'id': p.id,
                'name': p.name,
                'partner': p.partner_id.name if p.partner_id else '',
                'company': p.company_id.name if p.company_id else '',
                'koloniCode': _f(p, 'x_namlah_koloni_code', '') or '',
                'wilayahCode': _f(p, 'x_lokal_wilayah_code', '') or '',
                'templateCode': _f(p, 'x_namlah_template_code', '') or '',
                'planCode': _f(p, 'x_namlah_plan_code', '') or '',
                'sourceApp': _f(p, 'x_namlah_source_app', '') or '',
                'labelTasks': p.label_tasks if 'label_tasks' in p._fields else 'Tasks',
                'description': p.description or '',
                'taskCount': p.task_count if 'task_count' in p._fields else 0,
            } for p in projects],
            'phases': phases,
            'tasks': [_task_payload(t) for t in tasks],
            'milestones': [{
                'id': m.id,
                'name': m.name,
                'projectId': m.project_id.id,
                'project': m.project_id.name or '',
                'deadline': (m.deadline.strftime('%Y-%m-%d') if m.deadline else None),
                'isReached': bool(m.is_reached),
            } for m in milestones],
        })
