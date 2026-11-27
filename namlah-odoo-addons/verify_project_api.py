#!/usr/bin/env python3
"""Smoke test endpoint Project/Task API — Phase 2 & 3 (fixes applied 2026-11).

Menguji keamanan scope & kontrak dasar namlah_api (auth, koloni scope).

Jalankan (butuh akun member koloni_localpilot):
  NAMLAH_SMOKE_LOGIN=member.pilot@namlah.local NAMLAH_SMOKE_PASSWORD=xxx python verify_project_api.py
"""
import json
import os
import sys
import urllib.request
import urllib.error
import http.cookiejar

BASE = os.environ.get('NAMLAH_SMOKE_URL', 'http://127.0.0.1:8069')
LOGIN = os.environ.get('NAMLAH_SMOKE_LOGIN', '')
PASSWORD = os.environ.get('NAMLAH_SMOKE_PASSWORD', '')

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def req(method, path, body=None, cookie=True):
    data = json.dumps(body).encode() if body is not None else None
    headers = {'Content-Type': 'application/json'} if data else {}
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        resp = opener.open(r, timeout=20)
        text = resp.read().decode('utf-8', errors='replace')
        try:
            return resp.status, json.loads(text)
        except Exception:
            return resp.status, text
    except urllib.error.HTTPError as e:
        text = e.read().decode('utf-8', errors='replace')
        try:
            return e.code, json.loads(text)
        except Exception:
            return e.code, text

def login(login_, password):
    status, body = req('POST', '/api/auth/login', {'login': login_, 'password': password})
    if status != 200:
        raise RuntimeError(f'login gagal: {status} {str(body)[:200]}')
    return None

results = []
def check(label, status, body, expect):
    codes = expect if isinstance(expect, (list, tuple)) else [expect]
    ok = status in codes
    detail = ''
    if not ok:
        detail = f'  (aktual: {str(body)[:160]})'
    results.append(ok)
    mark = 'ok' if ok else 'FAIL'
    print(f'  [{mark}] {status} {label}{detail}')

print('=== namlah_api project/task smoke test ===\n')
print('-- publik/anonimous --')
check('GET /api/odoo/health', *req('GET', '/api/odoo/health'), 200)
check('GET /api/dashboard/koloni?role=admin (anonim)', *req('GET', '/api/dashboard/koloni?role=admin&view=kanban&koloniCode=koloni_localpilot'), [401, 403])
check('GET /api/koloni/kanban (anonim)', *req('GET', '/api/koloni/kanban?koloniCode=koloni_localpilot'), [401, 403])
check('GET /api/activity/koloni (anonim)', *req('GET', '/api/activity/koloni?koloniCode=koloni_localpilot'), [401, 403])
check('GET /api/ratu/photo-tasks (anonim)', *req('GET', '/api/ratu/photo-tasks'), [401, 403])
check('GET /api/survey/photo-tasks (anonim)', *req('GET', '/api/survey/photo-tasks'), [401, 403])
check('PATCH /api/tasks/999999/status (anonim)', *req('PATCH', '/api/tasks/999999/status', {'stageCode': 'x'}), [401, 403])
check('POST /api/tasks/999999/proof (anonim)', *req('POST', '/api/tasks/999999/proof', {'status': 'submitted'}), [401, 403])
check('GET /api/driver/jobs (anonim)', *req('GET', '/api/driver/jobs'), [401, 403])

if not LOGIN or not PASSWORD:
    print('\n(sesi member dilewati — set NAMLAH_SMOKE_LOGIN/NAMLAH_SMOKE_PASSWORD)')
else:
    login(LOGIN, PASSWORD)
    print('\n-- member koloni_localpilot --')
    k_self = req('GET', '/api/koloni/kanban?koloniCode=koloni_localpilot')
    check('kanban koloni sendiri', k_self[0], k_self[1], 200)
    k_other = req('GET', '/api/koloni/kanban?koloniCode=koloni_kaliwates')
    check('kanban koloni lain ditolak', k_other[0], k_other[1], [401, 403])
    a_other = req('GET', '/api/activity/koloni?koloniCode=koloni_kaliwates')
    check('activity koloni lain ditolak', a_other[0], a_other[1], [401, 403])
    act = req('GET', '/api/activity/koloni?koloniCode=koloni_localpilot')
    check('activity koloni sendiri', act[0], act[1], 200)
    dash = req('GET', '/api/dashboard/koloni?role=admin&koloniCode=koloni_kaliwates')
    check('dashboard koloni lain ditolak', dash[0], dash[1], [401, 403])
    act_post = req('POST', '/api/activity', {'type': 'misi.dibuat', 'actorSemutId': 'PALSU', 'koloniCode': 'koloni_kaliwates', 'title': 'x'})
    check('activity POST spoofing ditolak', act_post[0], act_post[1], [401, 403])
    proof = req('POST', '/api/tasks/999999/proof', {'status': 'submitted'})
    check('proof task tidak ada', proof[0], proof[1], [401, 403, 404])
    status = req('PATCH', '/api/tasks/999999/status', {'stageCode': 'x'})
    check('status task tidak ada', status[0], status[1], [401, 403, 404])

print()
total = len(results)
ok_n = sum(1 for r in results if r)
print(f'Result: {ok_n}/{total} lulus')
sys.exit(0 if ok_n == total else 1)
