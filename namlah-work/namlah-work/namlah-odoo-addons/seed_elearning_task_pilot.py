# Seed project "Onboarding Koloni" + task eLearning untuk pilot (12 Nov 2026)
# Idempoten: aman di-run ulang.
# Jalankan: python seed_elearning_task_pilot.py
import datetime
import os
import xmlrpc.client

URL = 'http://127.0.0.1:8069'
DB = 'namlah'
USER = 'admin'
PASSWORD = os.environ.get('ODOO_PASSWORD')
if not PASSWORD:
    raise SystemExit('Set env ODOO_PASSWORD (password XML-RPC Odoo) sebelum menjalankan seed ini.')
KOLONI = 'koloni_localpilot'

common = xmlrpc.client.ServerProxy(URL + '/xmlrpc/2/common')
models = xmlrpc.client.ServerProxy(URL + '/xmlrpc/2/object')
uid = common.authenticate(DB, USER, PASSWORD, {})
assert uid, 'Autentikasi admin gagal'


def exec_kw(model, method, args=None, kw=None):
    return models.execute_kw(DB, uid, PASSWORD, model, method, args or [], kw or {})


def find_one(model, domain):
    ids = exec_kw(model, 'search', [domain], {'limit': 1})
    return ids[0] if ids else None


# 1) Project "Onboarding Koloni" (x_namlah_koloni_code -> ikut /api/koloni/kanban)
project_id = find_one('project.project', [('name', '=', 'Onboarding Koloni'), ('x_namlah_koloni_code', '=', KOLONI)])
if not project_id:
    project_id = exec_kw('project.project', 'create', [{
        'name': 'Onboarding Koloni',
        'x_namlah_koloni_code': KOLONI,
    }])
    print(f'+ project ({project_id})')
else:
    print(f'= project sudah ada ({project_id})')


def ensure_stage(name, sequence, fold=False):
    sid = find_one('project.task.type', [('name', '=', name), ('project_ids', 'in', [project_id])])
    if sid:
        return sid
    sid = exec_kw('project.task.type', 'create', [{'name': name, 'sequence': sequence, 'fold': fold, 'project_ids': [(6, 0, [project_id])]}])
    print(f'  + stage {name} ({sid})')
    return sid


stage_baru = ensure_stage('Baru', 10, fold=False)
ensure_stage('Berjalan', 20, fold=False)
stage_selesai = ensure_stage('Selesai', 30, fold=True)


def ensure_task(name, user_id, partner_id, semut_id, deadline_days):
    tid = find_one('project.task', [('name', '=', name), ('project_id', '=', project_id)])
    if tid:
        print(f'= task "{name}" sudah ada ({tid})')
        return tid
    tid = exec_kw('project.task', 'namlah_create_mission', [{
        'name': name,
        'project_id': project_id,
        'stage_id': stage_baru,
        'user_ids': [(6, 0, [user_id])],
        'x_namlah_koloni_code': KOLONI,
        'x_namlah_semut_id': semut_id,
        'x_namlah_role_code': 'member',
        'date_deadline': (datetime.date.today() + datetime.timedelta(days=deadline_days)).isoformat(),
        'description': (
            '<p>Ikuti pelatihan wajib sebelum peranmu di koloni diaktifkan:</p>'
            '<ol><li>Buka kursus <a href="/slides/2">Onboarding Wajib Semut Ratu</a></li>'
            '<li>Baca semua artikel (Pengenalan, Nilai &amp; Etika, Standar Operasional)</li>'
            '<li>Lulus <strong>Kuis: Pemahaman Onboarding Ratu</strong> (5 soal, 10 XP)</li></ol>'
            '<p>Setelah lulus, laporkan ke Ratu untuk proses pengangkatan peran. '
            'Kemajuan tercatat otomatis di eLearning — Ratu bisa memantau di /namlah/ratu.</p>'
        ),
    }])
    print(f'+ task "{name}" ({tid})')
    return tid


member_user_id = find_one('res.users', [('login', '=', 'member.pilot@namlah.local')])
if not member_user_id:
    raise SystemExit('member.pilot@namlah.local belum ada — jalankan seed_member_pilot.cjs dulu.')
ensure_task('Selesaikan Onboarding Wajib Semut Ratu (eLearning) + Kuis', member_user_id, None, 'SMT-MEMBER-LOCAL', 14)

print('\nSeed task eLearning selesai.')
