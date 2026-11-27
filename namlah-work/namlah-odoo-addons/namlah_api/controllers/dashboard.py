"""Dashboard Ratu + aktivitas koloni — kontrak sama dengan Next (shape identik)."""
import logging
from datetime import date, datetime, timedelta, timezone

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from ..namlah_data import CONTROL_STAGES, PLAN_TEMPLATES, ROLE_LABELS, normalize, stage_by_code
from .helpers import get_actor, is_admin, is_ratu_or_admin, course_completed, json_error, json_ok, koloni_scope_error, read_json_body, require_api_session, service_env

_logger = logging.getLogger(__name__)
_ROLE_IDS = list(ROLE_LABELS.keys())
_PROOF_STATUSES = ['none', 'required', 'submitted', 'approved', 'rejected']
_MOBILE_STATUSES = ['draft', 'submitted', 'synced', 'blocked']

_VALID_VIEWS = ('kanban', 'sales_orders', 'milestones', 'balance_sheet')


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _scope_koloni_codes(koloni_code):
    """Koloni + anak-anak yang disetujui (ir.config_parameter namlah.koloni.parent.<child>)."""
    env = service_env()
    scope = [koloni_code] if koloni_code else []
    icp = env['ir.config_parameter'].sudo()
    params = env['ir.config_parameter'].sudo().search([('key', 'like', 'namlah.koloni.parent.%')], limit=200)
    for param in params:
        child = (param.key or '')[len('namlah.koloni.parent.'):].strip()
        if not child:
            continue
        value = (param.value or '').strip()
        try:
            import ast
            parent = str(ast.literal_eval(value)) if value.startswith(('"', "'")) else value
        except Exception:
            parent = value
        if parent == koloni_code and child not in scope:
            scope.append(child)
    return scope


def _koloni_node(koloni_code):
    env = service_env()
    partner = env['res.partner'].search([('x_namlah_koloni_code', '=', koloni_code), ('x_namlah_is_koloni', '=', True)], limit=1) if koloni_code else env['res.partner']
    return {
        'code': koloni_code,
        'name': (partner.name if partner else (f'Koloni {koloni_code}' if koloni_code else 'Mega Koloni (semua)')),
        'wilayahCode': (partner.x_lokal_wilayah_code if partner else '') or '',
    }


def _domain_for(koloni_scope):
    if not koloni_scope:
        # admin/super tanpa koloni: lintas-koloni penuh
        return []
    if len(koloni_scope) <= 1:
        return [('x_namlah_koloni_code', '=', koloni_scope[0])]
    return [('x_namlah_koloni_code', 'in', koloni_scope)]


def _monitor_date(raw):
    text = (raw or '').strip()
    try:
        return date.fromisoformat(text[:10]) if text else date.today()
    except (TypeError, ValueError):
        return date.today()


def _build_cashier_monitor(koloni_scope, target):
    """Aggregat kasir real-time dari Odoo (SO + task project + membership)."""
    env = service_env()
    start = datetime.combine(target, datetime.min.time())
    stop = datetime.combine(target + timedelta(days=1), datetime.min.time())
    so_scope = [] if not koloni_scope else [('x_namlah_koloni_code', 'in', koloni_scope)]

    orders = env['sale.order'].sudo().search([
        *so_scope,
        ('x_namlah_source_app', '=', 'namlah-kasir'),
        ('date_order', '>=', start),
        ('date_order', '<', stop),
    ], order='date_order desc')
    tasks = env['project.task'].sudo().search([
        *so_scope, ('x_namlah_template_code', '=', 'cashier_transaction_flow'),
    ], order='write_date desc')
    memberships = env['x_namlah.membership'].sudo().search([
        *([] if not koloni_scope else [('x_koloni_code', 'in', koloni_scope)]),
        ('x_status', '=', 'active'),
        '|', ('x_role_code', '=', 'kasir'), ('x_role_code', '=', 'agen'),
    ])

    by_semut = {}

    def row_for(semut_id, koloni_code=''):
        semut = (semut_id or '').strip()
        if not semut:
            return None
        row = by_semut.get(semut)
        if row is None:
            row = {
                'semutId': semut,
                'name': '',
                'koloniCode': (koloni_code or '').strip(),
                'roleCode': 'kasir',
                'membershipId': 0,
                'taskId': 0,
                'projectId': 0,
                'transactionCount': 0,
                'total': 0.0,
                'states': {},
                'lastOrder': None,
                'rekap': None,
            }
            by_semut[semut] = row
        elif not row['koloniCode'] and koloni_code:
            row['koloniCode'] = (koloni_code or '').strip()
        return row

    for task in tasks:
        row = row_for(task.x_namlah_semut_id, task.x_namlah_koloni_code)
        if not row:
            continue
        row['taskId'] = task.id
        row['projectId'] = task.project_id.id or 0
    for membership in memberships:
        partner = membership.x_partner_id
        row = row_for(membership.x_semut_id or (partner.x_namlah_semut_id if partner else ''),
                      membership.x_koloni_code)
        if not row:
            continue
        row['membershipId'] = membership.id
        row['roleCode'] = membership.x_role_code or 'kasir'
        if partner:
            row['name'] = partner.name or ''

    for order in orders:
        row = row_for(order.x_namlah_semut_id, order.x_namlah_koloni_code)
        if not row:
            continue
        row['transactionCount'] += 1
        row['total'] = round(row['total'] + float(order.amount_total or 0.0), 2)
        state = order.state or 'draft'
        row['states'][state] = row['states'].get(state, 0) + 1
        if row['lastOrder'] is None:
            row['lastOrder'] = {
                'id': order.id,
                'name': order.name or '',
                'clientOrderRef': order.client_order_ref or '',
                'state': state,
                'amount': float(order.amount_total or 0.0),
                'dateOrder': order.date_order.strftime('%Y-%m-%dT%H:%M:%S') if order.date_order else '',
                'note': (order.note or '')[:140],
            }
        move = order.x_namlah_rekap_move_id
        if move and row['rekap'] is None:
            row['rekap'] = {
                'moveId': move.id,
                'name': move.name or '',
                'state': move.state or '',
                'approval': move.x_namlah_approval or '',
            }

    semut_ids = list(by_semut)
    if semut_ids:
        for partner in env['res.partner'].sudo().search([('x_namlah_semut_id', 'in', semut_ids)]):
            row = by_semut.get((partner.x_namlah_semut_id or '').strip())
            if row:
                row['name'] = partner.name or row['name']

    cashiers = sorted(by_semut.values(), key=lambda r: (-r['total'], r['semutId']))
    return {
        'source': 'odoo_live',
        'date': target.isoformat(),
        'koloniCodes': koloni_scope,
        'generatedAt': datetime.now(timezone.utc).isoformat(),
        'summary': {
            'cashierCount': len(cashiers),
            'transactionCount': sum(r['transactionCount'] for r in cashiers),
            'total': round(sum(r['total'] for r in cashiers), 2),
        },
        'cashiers': cashiers,
    }


def _to_task(row):
    stage_name = (row.stage_id.name if row.stage_id else '') or 'Tanpa Stage'
    normalized = normalize(stage_name)
    proof = (row.x_namlah_proof_status or 'none').lower()
    if proof not in _PROOF_STATUSES:
        proof = 'none'
    role = (row.x_namlah_role_code or 'member').lower()
    if role not in _ROLE_IDS:
        role = 'member'
    children_count = len(row.child_ids) if row.child_ids else 0
    deadline = row.date_deadline.strftime('%Y-%m-%d') if row.date_deadline else ''
    is_late = bool(deadline) and date.fromisoformat(deadline) < date.today() and proof != 'approved'
    needs_validation = proof == 'submitted' or 'validasi' in normalized or 'laporan' in normalized
    return {
        'id': f'odoo_task_{row.id}',
        'title': row.name or f'Task {row.id}',
        'project': row.project_id.name if row.project_id else 'Odoo Project',
        'parentId': f'odoo_task_{row.parent_id.id}' if row.parent_id else None,
        'stageCode': normalized or 'tanpa_stage',
        'stageLabel': stage_name,
        'roleCode': role,
        'semutId': row.x_namlah_semut_id or 'SMT-ODOO',
        'koloniCode': row.x_namlah_koloni_code or '',
        'wilayahCode': row.x_lokal_wilayah_code or '',
        'sourceApp': row.x_namlah_source_app or 'odoo',
        'templateCode': row.x_namlah_template_code or 'umkm_onboarding_basic',
        'planCode': row.x_namlah_plan_code or f'odoo.task.{row.id}',
        'proofStatus': proof,
        'mobileStatus': row.x_namlah_mobile_status if (row.x_namlah_mobile_status in _MOBILE_STATUSES) else 'synced',
        'deadline': deadline,
        'priority': '1' if row.priority == '1' else '0',
        'childrenCount': children_count,
        'needsValidation': needs_validation,
        'isLate': is_late,
    }


def _sales_order_to_row(row):
    amount = row.amount_total or 0.0
    fmt = 'Rp {:,.0f}'.format(amount).replace(',', '.')
    return {
        'id': f'odoo_so_{row.id}',
        'orderNumber': row.name or f'SO-{row.id}',
        'customer': row.partner_id.name if row.partner_id else 'Customer Odoo',
        'sourceApp': row.x_namlah_source_app or 'odoo-sales',
        'amount': fmt,
        'status': (row.state or 'unknown').capitalize(),
        'linkedTask': row.x_namlah_task_id.name if row.x_namlah_task_id else '-',
        'date': row.date_order.strftime('%Y-%m-%d') if row.date_order else '',
        'koloniCode': row.x_namlah_koloni_code or '',
    }


def _milestone_to_row(row, task_count_by_project):
    project = row.project_id
    count = task_count_by_project.get(project.id) if project else None
    progress = 100 if row.is_reached else (round((count['done'] / count['total']) * 100) if count and count['total'] else 0)
    return {
        'id': f'odoo_ms_{row.id}',
        'milestone': row.name or f'Milestone {row.id}',
        'project': project.name if project else 'Odoo Project',
        'deadline': row.deadline.strftime('%Y-%m-%d') if row.deadline else '',
        'reached': bool(row.is_reached),
        'progress': f'{progress}%',
        'koloniCode': row.x_namlah_koloni_code or '',
    }


def _balance_sheet(lines):
    from collections import defaultdict
    grouped = defaultdict(lambda: {'debit': 0.0, 'credit': 0.0, 'balance': 0.0})
    for line in lines:
        account = (line.account_id.display_name if line.account_id else 'Unclassified')
        period = (line.date.strftime('%Y-%m') if line.date else datetime.now(timezone.utc).strftime('%Y-%m'))
        key = (line.x_namlah_koloni_code or '', period, account)
        bucket = grouped[key]
        bucket['debit'] += line.debit or 0.0
        bucket['credit'] += line.credit or 0.0
        bucket['balance'] += line.balance or 0.0
    out = []
    for index, (key, values) in enumerate(grouped.items(), start=1):
        koloni, period, account = key
        out.append({
            'id': f'odoo_bs_{index}',
            'accountGroup': account,
            'debit': f'Rp {values["debit"]:,.0f}'.replace(',', '.'),
            'credit': f'Rp {values["credit"]:,.0f}'.replace(',', '.'),
            'balance': f'Rp {values["balance"]:,.0f}'.replace(',', '.'),
            'period': period,
            'koloniCode': koloni,
        })
    return out


def _count_by_stage(tasks):
    counts = {}
    for task in tasks:
        current = counts.setdefault(task['stageCode'], {'stageCode': task['stageCode'], 'label': task['stageLabel'], 'count': 0})
        current['count'] += 1
    return sorted(counts.values(), key=lambda item: item['label'])


def _count_by_role(tasks):
    counts = {role: 0 for role in ROLE_LABELS}
    for task in tasks:
        role = task['roleCode']
        if role in counts:
            counts[role] += 1
    return [{'roleCode': role, 'label': ROLE_LABELS[role], 'count': count} for role, count in counts.items() if count > 0]


def _top_templates(tasks):
    counts = {}
    for task in tasks:
        counts[task['templateCode']] = counts.get(task['templateCode'], 0) + 1
    out = []
    for template in PLAN_TEMPLATES:
        count = counts.get(template['code'], 0)
        if count:
            out.append({'code': template['code'], 'title': template['title'], 'activeCount': count})
    out.sort(key=lambda item: -item['activeCount'])
    return out


def _audit_trail(tasks):
    trail = []
    for index, task in enumerate(tasks[:8], start=1):
        trail.append({
            'id': f'odoo_audit_{index}',
            'actorSemutId': task['semutId'],
            'roleCode': task['roleCode'],
            'actionType': f"odoo.live.{task['mobileStatus']}",
            'targetModel': 'project.task',
            'targetExternalId': task['planCode'],
            'sourceApp': task['sourceApp'],
            'summary': f"{task['title']} dibaca dari Odoo oleh service account bridge.",
            'timestamp': datetime.now(timezone.utc).isoformat(),
        })
    return trail


def _build_dashboard(koloni_code, active_view):
    env = service_env()
    scope = _scope_koloni_codes(koloni_code)
    domain = _domain_for(scope)

    task_rows = env['project.task'].search(domain, limit=500, order='write_date desc')
    sales_rows = env['sale.order'].search(domain, limit=200, order='date_order desc')
    milestone_rows = env['project.milestone'].search(domain, limit=200, order='deadline asc')
    move_line_rows = env['account.move.line'].search(domain + [('parent_state', '=', 'posted')], limit=2000, order='date desc')

    tasks = [_to_task(row) for row in task_rows]
    sales_orders = [_sales_order_to_row(row) for row in sales_rows]

    task_counts_by_project = {}
    for task_row in task_rows:
        pid = task_row.project_id.id if task_row.project_id else None
        if not pid:
            continue
        bucket = task_counts_by_project.setdefault(pid, {'total': 0, 'done': 0})
        bucket['total'] += 1
        if (task_row.x_namlah_proof_status or '') == 'approved' or 'selesai' in (task_row.stage_id.name or '').lower():
            bucket['done'] += 1

    milestones = [_milestone_to_row(row, task_counts_by_project) for row in milestone_rows]
    balance = _balance_sheet(move_line_rows)

    node = _koloni_node(koloni_code)
    metrics = [
        {'label': 'Task aktif', 'value': str(len(tasks)), 'detail': 'Odoo live project.task'},
        {'label': 'Sales order', 'value': str(len(sales_orders)), 'detail': 'Odoo live sale.order'},
        {'label': 'Milestone', 'value': str(len(milestones)), 'detail': 'Odoo live project.milestone'},
        {'label': 'Balance line', 'value': str(len(balance)), 'detail': 'Odoo live account.move.line'},
    ]

    late = [t for t in tasks if t['isLate']][:6]
    validating = [t for t in tasks if t['needsValidation']][:6]
    active_umkm = len({t['semutId'] for t in tasks if t['templateCode'] == 'umkm_onboarding_basic'})
    donations = len([t for t in tasks if t['templateCode'] == 'donation_execution_plan'])

    return {
        'koloniCode': koloni_code,
        'wilayahCode': node['wilayahCode'],
        'generatedAt': datetime.now(timezone.utc).isoformat(),
        'activeView': active_view,
        'metrics': metrics,
        'stages': CONTROL_STAGES,
        'templates': PLAN_TEMPLATES,
        'taskByStage': _count_by_stage(tasks),
        'taskByRole': _count_by_role(tasks),
        'topTemplates': _top_templates(tasks),
        'activeUmkm': active_umkm,
        'donationPrograms': donations,
        'lateTasks': late,
        'validationTasks': validating,
        'tasks': tasks,
        'salesOrders': sales_orders,
        'milestones': milestones,
        'balanceSheetLines': balance,
        'auditTrail': _audit_trail(tasks),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Views
# ─────────────────────────────────────────────────────────────────────────────

class NamlahDashboard(http.Controller):
    @namlah_route('/api/dashboard/koloni', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def dashboard_koloni(self, role=None, view=None, koloniCode=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Ratu/Admin koloni role required.')
        active_view = (view or request.httprequest.args.get('view') or 'kanban').strip().lower()
        if active_view not in _VALID_VIEWS:
            active_view = 'kanban'
        koloni_code = (koloniCode or request.httprequest.args.get('koloniCode') or '').strip()
        if not koloni_code:
            koloni_code = actor['koloniCode']
        denied = koloni_scope_error(actor, koloni_code)
        if denied is not None:
            return denied
        return json_ok(_build_dashboard(koloni_code, active_view),
                       headers={'x-namlah-dashboard-source': 'odoo_live'})

    @namlah_route('/api/ratu/dashboard', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def ratu_dashboard(self, view=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Ratu/Admin koloni role required.')
        if not course_completed(actor.get('partnerId')):
            return json_error(403, 'Onboarding Wajib Semut Ratu belum selesai — buka kursus /slides/2 dan luluskan kuisnya.')
        active_view = (view or request.httprequest.args.get('view') or 'kanban').strip().lower()
        if active_view not in _VALID_VIEWS:
            active_view = 'kanban'
        return json_ok(_build_dashboard(actor['koloniCode'], active_view),
                       headers={'x-namlah-dashboard-source': 'odoo_live'})

    # -------- Monitoring kasir real-time (Ratu/Admin) -----------------------
    @namlah_route('/api/cashier/monitor', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def cashier_monitor(self, koloniCode=None, date=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu/Admin yang boleh memantau kasir.')
        args = request.httprequest.args
        koloni_code = (koloniCode or args.get('koloniCode') or '').strip()
        admin_all = not koloni_code and is_admin(actor)
        if not koloni_code and not admin_all:
            koloni_code = actor['koloniCode']
        if not admin_all:
            denied = koloni_scope_error(actor, koloni_code)
            if denied is not None:
                return denied
        scope = [] if admin_all else _scope_koloni_codes(koloni_code)
        target = _monitor_date(date or args.get('date'))
        return json_ok(_build_cashier_monitor(scope, target),
                       headers={'x-namlah-monitor-source': 'odoo_live'})


_ACTIVITY_CACHE = {}


class NamlahActivity(http.Controller):
    # -------- GET feed global (cache in-process, ganti nanti dengan Odoo) -----
    @namlah_route('/api/activity', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def activity_list(self, koloniCode=None, visibility=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        koloni_code = (koloniCode or request.httprequest.args.get('koloniCode') or '').strip()
        if not koloni_code:
            koloni_code = actor['koloniCode']
        denied = koloni_scope_error(actor, koloni_code)
        if denied is not None:
            return denied
        visibility = (visibility or request.httprequest.args.get('visibility') or '').strip()
        items = [item for item in _ACTIVITY_CACHE.values() if (not koloni_code or item['koloniCode'] == koloni_code) and (not visibility or item['visibility'] == visibility)]
        return json_ok({'items': sorted(items, key=lambda x: x['createdAt'], reverse=True)})

    @namlah_route('/api/activity', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def activity_add(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        body = read_json_body()
        required = ['type', 'title']
        if any(not body.get(k) for k in required):
            return json_error(400, 'type dan title wajib.')
        koloni_code = (body.get('koloniCode') or '').strip() or actor['koloniCode']
        denied = koloni_scope_error(actor, koloni_code)
        if denied is not None:
            return denied
        import uuid
        ev = {
            'id': f'act_{uuid.uuid4().hex[:12]}',
            'type': str(body.get('type')),
            'actorSemutId': actor['semutId'],
            'koloniCode': koloni_code,
            'title': str(body.get('title')),
            'visibility': 'private' if str(body.get('visibility') or '') == 'private' else 'public',
            'createdAt': datetime.now(timezone.utc).isoformat(),
        }
        _ACTIVITY_CACHE[ev['id']] = ev
        return json_ok({'event': ev}, status=201)

    # -------- GET feed live dari Odoo (8 task + 6 SO digabung) ---------------
    @namlah_route('/api/activity/koloni', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    @require_api_session()
    def activity_koloni(self, koloniCode=None, templateCode=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        koloni_code = (koloniCode or request.httprequest.args.get('koloniCode') or '').strip()
        admin_all = not koloni_code and is_admin(actor)
        if not koloni_code and not admin_all:
            koloni_code = actor['koloniCode']
        if not admin_all:
            denied = koloni_scope_error(actor, koloni_code)
            if denied is not None:
                return denied

        template_code = (templateCode or request.httprequest.args.get('templateCode') or '').strip()
        scope = [] if admin_all else [('x_namlah_koloni_code', '=', koloni_code)]
        template_scope = [('x_namlah_template_code', '=', template_code)] if template_code else []
        env = service_env()
        tasks = env['project.task'].search(scope + template_scope, limit=8 if not admin_all else 20, order='write_date desc')
        orders = env['sale.order'].search(scope + template_scope, limit=6 if not admin_all else 12, order='date_order desc')

        records = []
        for row in tasks:
            records.append({
                'id': f'task_{row.id}',
                'model': 'project.task',
                'odooId': row.id,
                'title': row.name or f'Task {row.id}',
                'detail': f'{row.project_id.name if row.project_id else "Odoo Project"} / {row.stage_id.name if row.stage_id else "Stage"}',
                'semutId': row.x_namlah_semut_id or 'SMT-ODOO',
                'roleCode': row.x_namlah_role_code or 'member',
                'koloniCode': row.x_namlah_koloni_code or '',
                'updatedAt': row.write_date.strftime('%Y-%m-%dT%H:%M:%S') if row.write_date else '',
            })
        for row in orders:
            records.append({
                'id': f'sale_order_{row.id}',
                'model': 'sale.order',
                'odooId': row.id,
                'title': row.name or f'Sale Order {row.id}',
                'detail': f'{row.partner_id.name if row.partner_id else "Customer Odoo"} / {row.state or "state"}',
                'semutId': row.x_namlah_semut_id or 'SMT-ODOO',
                'roleCode': row.x_namlah_role_code or 'kasir',
                'koloniCode': row.x_namlah_koloni_code or '',
                'updatedAt': row.date_order.strftime('%Y-%m-%dT%H:%M:%S') if row.date_order else '',
            })
        records.sort(key=lambda item: str(item['updatedAt']), reverse=True)

        # eLearning milestones koloni (bergabung / menyelesaikan kursus / lulus kuis)
        partner_ids = env['res.partner'].search(scope, limit=1000).ids
        elearning = []
        if partner_ids:
            for row in env['slide.channel.partner'].search([('partner_id', 'in', partner_ids)], limit=20, order='create_date desc'):
                stamp = row.create_date
                elearning.append({
                    'id': f'slide_channel_partner_{row.id}',
                    'model': 'slide.channel.partner',
                    'odooId': row.id,
                    'kind': 'course_joined',
                    'title': f'{row.partner_id.name} bergabung kursus',
                    'detail': row.channel_id.name or 'Kursus',
                    'semutId': row.partner_id.x_namlah_semut_id or 'SMT-ODOO',
                    'roleCode': row.partner_id.x_namlah_role_code or 'member',
                    'koloniCode': koloni_code,
                    'updatedAt': stamp.strftime('%Y-%m-%dT%H:%M:%S') if stamp else '',
                })
                if row.member_status == 'completed':
                    stamp = row.write_date
                    elearning.append({
                        'id': f'slide_channel_partner_{row.id}_done',
                        'model': 'slide.channel.partner',
                        'odooId': row.id,
                        'kind': 'course_completed',
                        'title': f'{row.partner_id.name} menyelesaikan kursus',
                        'detail': row.channel_id.name or 'Kursus',
                        'semutId': row.partner_id.x_namlah_semut_id or 'SMT-ODOO',
                        'roleCode': row.partner_id.x_namlah_role_code or 'member',
                        'koloniCode': koloni_code,
                        'updatedAt': stamp.strftime('%Y-%m-%dT%H:%M:%S') if stamp else '',
                    })
            for row in env['slide.slide.partner'].search([('partner_id', 'in', partner_ids), ('completed', '=', True)], limit=20, order='write_date desc'):
                slide = row.slide_id
                if (slide.slide_type or '') != 'quiz':
                    continue
                elearning.append({
                    'id': f'slide_slide_partner_{row.id}',
                    'model': 'slide.slide.partner',
                    'odooId': row.id,
                    'kind': 'quiz_passed',
                    'title': f'{row.partner_id.name} lulus kuis',
                    'detail': f'{(slide.channel_id.name or "Kursus")} — {slide.name or "Kuis"}',
                    'semutId': row.partner_id.x_namlah_semut_id or 'SMT-ODOO',
                    'roleCode': row.partner_id.x_namlah_role_code or 'member',
                    'koloniCode': koloni_code,
                    'updatedAt': row.write_date.strftime('%Y-%m-%dT%H:%M:%S') if row.write_date else '',
                })
        elearning.sort(key=lambda e: e['updatedAt'], reverse=True)

        return json_ok({
            'source': 'odoo_live',
            'templateCode': template_code,
            'records': records[:10],
            'elearning': elearning[:10],
            'elearningCount': len(elearning),
        })
