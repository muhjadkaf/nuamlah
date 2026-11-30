#!/usr/bin/env python
"""Guard CI Fase 4 ADR-001: domain `project.*` hanya dimiliki `namlah_project`.

Dua lapisan pemeriksaan:

1. `_inherit` di `models/**` yang memuat `'project.<model>'` di luar owner
   dianggap pelanggaran, KECUALI modul konsumen terdaftar di ``ALLOWLIST``
   beserta alasannya. Cek lama ini dipertahankan apa adanya.
2. Scan AST runtime pada **semua** ``namlah-odoo-addons/**/*.py`` (termasuk
   `controllers/`, `services/`, `tests/`, `hooks.py`, `migrations/`) untuk
   pemakaian `env['project.task' | 'project.project' | 'project.task.type' |
   'project.milestone']`. Temuan diklasifikasikan:

   * ``svc`` -- pemanggilan `.namlah_*` (diperbolehkan; justru jalur resmi);
   * ``read`` -- `search`, `search_read`, `browse`, `search_count`,
     `fields_get` (default WARN);
   * ``write`` -- `create`, `write`, `unlink`, `action*` termasuk lewat alias
     record set lokal (`task = env['project.task'].browse(...)` lalu
     `task.write(...)`);
   * ``force_fold`` -- string/keyword `namlah_force_fold` (dilarang di luar
     owner, tidak bisa dikecualikan lewat allowlist/baseline).

Kebijakan: mutasi inti misi wajib lewat Service API `namlah_project`. Penulisan
field domain konsumen yang sah dikecualikan per **field + modul + file**
(``RUNTIME_WRITE_ALLOWLIST``), bukan per modul saja. Temuan lain yang sudah
disetujui bisa masuk baseline ``scripts/project_owner_runtime.json`` yang
dibuat dengan ``--write-baseline`` setelah migrasi selesai.

CLI:

* default = WARN (cetak ringkas, exit 0 bila hanya ada violation runtime);
* ``--enforce`` = exit 1 bila ada violation (dipakai CI);
* ``--enforce-runtime=none|read|write`` (default ``write``): menentukan
  kategori runtime yang dihitung sebagai violation. ``none`` menurunkan
  `read`/`write` ke warn; `force_fold` tetap violation di luar owner;
* ``--enforce-adr002`` menganggap temuan company-as-koloni sebagai violation
  (default WARN agar migrasi tim lain tidak memecah CI ADR-001);
* ``--write-baseline`` menulis temuan saat ini ke baseline JSON;
* anti-vacuous: kalau tidak ada file yang ter-scan, guard GAGAL walaupun
  dalam mode warn.
"""

import argparse
import ast
import fnmatch
import glob
import json
import os
import re
import sys

OWNER_MODULE = 'namlah_project'

ADR002_ANNOTATION_RE = re.compile(r'ADR-002\s*(?:§\s*)?7\.5', re.IGNORECASE)
ADR002_COMPANY_FIELDS = frozenset({'company_id', 'company_ids'})
ADR002_KOLONI_FIELDS = frozenset({
    'x_namlah_koloni_code', 'x_koloni_code', 'x_namlah_department_id',
    'x_namlah_is_koloni',
})
ADR002_SCOPE_RE = re.compile(r'koloni.*(company|scope)|(company|scope).*koloni', re.IGNORECASE)

# Modul konsumen `_inherit` yang sah. Setiap entri WAJIB punya alasan singkat.
ALLOWLIST = {
    'namlah_catalog': 'field usulan produk + sinkronisasi stage task kurasi',
    'namlah_pinjam': 'field transaksi pinjam pada project/task',
    'namlah_accounting': 'field akuntansi (accrual/revenue) pada task',
    'namlah_api': 'mail.activity otomatis saat task dibuat/stage selesai',
    'namlah_web_backend': (
        'ADR-002 §7.5 transitional (sunset: 2026-12-31): compute '
        'company_id project sebagai mirror ledger, BUKAN pemetaan koloni'),
    'namlah_whatsapp': 'hook _namlah_on_mission_event (Fase 2)',
    'namlah_telegram': 'hook _namlah_on_mission_event (Fase 2)',
    'pandu_abi_prokercab': 'field dokumen PROKERCAB (modul terpisah)',
}

# Allowlist BARU untuk penulisan runtime. Format triplet:
#   (module, file_glob, pola field / 'reason: ...')
# `file_glob` relatif terhadap direktori modul (memakai '/'). Elemen ketiga
# adalah regex yang dicocokkan terhadap field yang ditulis + nama method;
# atau awalan ``reason:`` untuk pengecualian berbasis alasan (dipakai fixture
# tests/). Entri tanpa alasan di RUNTIME_WRITE_REASONS dianggap tidak valid.
RUNTIME_WRITE_ALLOWLIST = (
    ('namlah_accounting', 'models/project_task.py', r'x_namlah_revenue_move_id'),
    ('namlah_accounting', 'models/project_task.py', r'x_namlah_accrual_move_id'),
    ('namlah_accounting', 'models/trip_invoice.py', r'x_namlah_invoice_id'),
    ('namlah_accounting', 'models/project_task.py', r'x_namlah_rekap_date'),
    ('namlah_api', 'controllers/cashier.py', r'x_namlah_sale_order_id'),
    ('namlah_portal_kasir', 'controllers/main.py', r'x_namlah_sale_order_id'),
    ('namlah_jastip', 'models/jastip_config.py', r'x_namlah_sale_order_id'),
    ('namlah_api', 'controllers/transport_app.py', r'x_namlah_(customer|driver)_rating'),
    ('*', 'tests/**', 'reason: fixture test, bukan mutasi inti misi'),
)

RUNTIME_WRITE_REASONS = {
    ('namlah_accounting', 'models/project_task.py', r'x_namlah_revenue_move_id'):
        'field domain akuntansi: jurnal pendapatan trip',
    ('namlah_accounting', 'models/project_task.py', r'x_namlah_accrual_move_id'):
        'field domain akuntansi: accrual insentif kurir',
    ('namlah_accounting', 'models/trip_invoice.py', r'x_namlah_invoice_id'):
        'field domain akuntansi: invoice trip',
    ('namlah_accounting', 'models/project_task.py', r'x_namlah_rekap_date'):
        'field domain akuntansi: tanggal rekap kasir',
    ('namlah_api', 'controllers/cashier.py', r'x_namlah_sale_order_id'):
        'field domain kasir: tautan ke sale.order',
    ('namlah_portal_kasir', 'controllers/main.py', r'x_namlah_sale_order_id'):
        'field domain kasir portal: tautan ke sale.order',
    ('namlah_jastip', 'models/jastip_config.py', r'x_namlah_sale_order_id'):
        'field domain jastip: tautan ke sale.order',
    ('namlah_api', 'controllers/transport_app.py', r'x_namlah_(customer|driver)_rating'):
        'field domain rating penumpang/ojek',
}

RUNTIME_MODELS = frozenset({
    'project.task',
    'project.project',
    'project.task.type',
    'project.milestone',
})
READ_METHODS = frozenset({
    'search', 'search_read', 'browse', 'search_count', 'fields_get',
})
WRITE_METHODS = frozenset({'create', 'write', 'unlink'})
FORCE_FOLD = 'namlah_force_fold'
ENFORCE_LEVELS = ('none', 'read', 'write')

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(_SCRIPT_DIR)
DEFAULT_ADDONS = os.path.join(_REPO_ROOT, 'namlah-odoo-addons')
DEFAULT_BASELINE = os.path.join(_SCRIPT_DIR, 'project_owner_runtime.json')


# ---------------------------------------------------------------- util

def _rel(path, root=DEFAULT_ADDONS):
    """Path stabil memakai '/' (baseline sama di Linux/macOS/Windows)."""
    text = os.fspath(path)
    try:
        rel = os.path.relpath(os.path.abspath(text), os.path.abspath(root))
        if not rel.startswith('..' + os.sep) and rel != '..':
            return rel.replace(os.sep, '/')
    except (ValueError, OSError):
        pass
    return text.replace(os.sep, '/')


def _split_addons(path, addons):
    """Return (module, file_relatif_modul, relatif_addons)."""
    label = _rel(path, addons)
    parts = label.split('/')
    if len(parts) > 1 and not parts[0].startswith('.'):
        return parts[0], '/'.join(parts[1:]), label
    return parts[0], '', label


def iter_addon_files(root):
    """SEMUA file Python di bawah addons (semua folder, bukan cuma models/)."""
    files = glob.glob(os.path.join(root, '**', '*.py'), recursive=True)
    return sorted(p for p in files if '__pycache__' not in p)


def iter_model_files(root):
    """File `_inherit` lama: hanya `*/models/**/*.py`."""
    pattern = os.path.join(root, '*', 'models', '**', '*.py')
    return sorted(p for p in glob.glob(pattern, recursive=True)
                  if '__pycache__' not in p)


def _parse(path, label):
    try:
        with open(path, 'r', encoding='utf-8-sig', errors='ignore') as fh:
            source = fh.read()
    except OSError as exc:
        return None, [f'{label}:0: gagal membaca file: {exc}']
    try:
        return ast.parse(source, filename=label), []
    except SyntaxError as exc:
        return None, [f'{label}:{exc.lineno or 1}: gagal parse syntax: {exc.msg}']


# ---------------------------------------------------------------- cek lama

def scan(path):
    """Cek `_inherit` lama. Return (temuan, error); temuan = [(lineno, model)]."""
    tree, errors = _parse(path, _rel(path))
    if tree is None:
        return [], errors
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == '_inherit'
                   for t in node.targets):
            continue
        values = node.value.elts if isinstance(node.value, (ast.List, ast.Tuple)) \
            else [node.value]
        for value in values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                if value.value.startswith('project.'):
                    found.append((node.lineno, value.value))
    return found, errors


def _validate_allowlists(addons):
    """Perketat allowlist: alasan wajib + modul harus masih ada di disk."""
    problems = []
    for module, reason in ALLOWLIST.items():
        if not isinstance(reason, str) or not reason.strip():
            problems.append(f'ALLOWLIST: modul {module!r} tanpa alasan')
        if not os.path.isdir(os.path.join(addons, module)):
            problems.append(
                f'ALLOWLIST: modul {module!r} sudah tidak ada di disk '
                f'(hapus entri dari scripts/check_project_owner.py)')
    for entry in RUNTIME_WRITE_ALLOWLIST:
        if not isinstance(entry, tuple) or len(entry) != 3:
            problems.append(f'RUNTIME_WRITE_ALLOWLIST: entri bukan triplet: {entry!r}')
            continue
        module, file_glob, pattern = entry
        if not all(isinstance(x, str) and x.strip() for x in (module, file_glob, pattern)):
            problems.append(f'RUNTIME_WRITE_ALLOWLIST: entri kosong: {entry!r}')
            continue
        if module != '*' and not os.path.isdir(os.path.join(addons, module)):
            problems.append(
                f'RUNTIME_WRITE_ALLOWLIST: modul {module!r} sudah tidak ada di disk')
        if not pattern.startswith('reason:'):
            try:
                re.compile(pattern)
            except re.error as exc:
                problems.append(f'RUNTIME_WRITE_ALLOWLIST: pola {pattern!r} invalid: {exc}')
            reason = RUNTIME_WRITE_REASONS.get(entry)
            if not isinstance(reason, str) or not reason.strip():
                problems.append(
                    f'RUNTIME_WRITE_ALLOWLIST: entri {entry!r} tanpa alasan di '
                    f'RUNTIME_WRITE_REASONS')
    return problems


# ---------------------------------------------------------------- ADR-002

def _adr002_strings(node):
    return [child.value for child in ast.walk(node)
            if isinstance(child, ast.Constant) and isinstance(child.value, str)]


def inspect_adr002_file(path, addons=DEFAULT_ADDONS):
    """Temuan company-as-koloni pada satu file Python addon.

    Fungsi/domain yang mencampur ``company_id``/``company_ids`` dengan kode
    koloni wajib memuat anotasi transisi ADR-002 §7.5.
    """
    label = _rel(path, addons)
    try:
        with open(path, 'r', encoding='utf-8-sig', errors='ignore') as fh:
            source = fh.read()
    except OSError:
        return []
    if ADR002_ANNOTATION_RE.search(source):
        return []
    try:
        tree = ast.parse(source, filename=label)
    except SyntaxError:
        return []
    findings = []
    for func in ast.walk(tree):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if not ADR002_SCOPE_RE.search(func.name):
            continue
        constants = set(_adr002_strings(func))
        if not (constants & ADR002_COMPANY_FIELDS) or not (constants & ADR002_KOLONI_FIELDS):
            continue
        findings.append(
            f'{label}:{func.lineno}: {func.name} memetakan company ke koloni '
            'tanpa anotasi ADR-002 §7.5')
    for node in ast.walk(tree):
        if not isinstance(node, (ast.List, ast.Tuple)):
            continue
        fields = {
            item.elts[0].value for item in node.elts
            if (isinstance(item, ast.Tuple) and len(item.elts) >= 3
                and isinstance(item.elts[0], ast.Constant)
                and isinstance(item.elts[0].value, str))
        }
        if (fields & ADR002_COMPANY_FIELDS) and (fields & ADR002_KOLONI_FIELDS):
            findings.append(
                f'{label}:{node.lineno}: domain menggabungkan company dan koloni '
                'tanpa anotasi ADR-002 §7.5')
    return list(dict.fromkeys(findings))


def collect_adr002(addons=DEFAULT_ADDONS):
    findings = []
    for path in iter_addon_files(addons):
        findings.extend(inspect_adr002_file(path, addons))
    return findings


def scan_adr002(path):
    """Temuan ADR-002 untuk satu file addon."""
    return inspect_adr002_file(path)


# ---------------------------------------------------------------- runtime AST

def _parents(tree):
    return {child: parent for parent in ast.walk(tree)
            for child in ast.iter_child_nodes(parent)}


def _is_env_ref(node):
    """env[...] / self.env[...] / request.env[...] / service_env()[...]."""
    if isinstance(node, ast.Name):
        return node.id == 'env'
    if isinstance(node, ast.Attribute):
        return node.attr == 'env'
    if isinstance(node, ast.Call):
        func = node.func
        return isinstance(func, ast.Name) and 'env' in func.id.lower()
    return False


def _env_model(node):
    if not isinstance(node, ast.Subscript) or not _is_env_ref(node.value):
        return None
    slice_value = node.slice
    if isinstance(slice_value, ast.Constant) and isinstance(slice_value.value, str):
        if slice_value.value in RUNTIME_MODELS:
            return slice_value.value
    return None


def _root(node):
    """Turun ke akar ekspresi, berhenti di `env['project.*']` bila ada."""
    cur = node
    while True:
        if _env_model(cur):
            return cur
        if isinstance(cur, ast.Call):
            cur = cur.func
        elif isinstance(cur, ast.Attribute):
            cur = cur.value
        elif isinstance(cur, ast.Subscript):
            cur = cur.value
        else:
            return cur


def _outer_calls(node, parents):
    """Rantai panggilan di luar subscript: `.sudo().search(...)`, dst."""
    calls = []
    cur = node
    while True:
        parent = parents.get(cur)
        if parent is None:
            break
        if isinstance(parent, ast.Attribute) and parent.value is cur:
            cur = parent
            continue
        if isinstance(parent, ast.Subscript) and parent.value is cur:
            cur = parent
            continue
        if isinstance(parent, ast.Call) and parent.func is cur:
            calls.append(parent)
            cur = parent
            continue
        break
    return calls


def _method_name(func):
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return ''


def _literal_fields(call):
    """Field literal dari argumen dict pertama pada create()/write()."""
    candidates = [a for a in call.args if isinstance(a, ast.Dict)]
    candidates += [kw.value for kw in call.keywords if isinstance(kw.value, ast.Dict)]
    if not candidates:
        return []
    keys = set()
    for node in candidates:
        for key in node.keys:
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                keys.add(key.value)
    return sorted(keys)


def _classify(calls):
    """Kategori dari rantai panggilan; prioritas write > svc > read."""
    kinds = set()
    for call in calls:
        method = _method_name(call.func)
        if method in WRITE_METHODS or method.startswith('action'):
            kinds.add('write')
        elif method.startswith('namlah_'):
            kinds.add('svc')
        elif method in READ_METHODS:
            kinds.add('read')
    if 'write' in kinds:
        return 'write'
    if 'svc' in kinds:
        return 'svc'
    if 'read' in kinds:
        return 'read'
    return None


def _scope_of(node, parents):
    cur = node
    while cur is not None:
        parent = parents.get(cur)
        if parent is None:
            return None
        if isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            return (parent.lineno, getattr(parent, 'name', '<lambda>'))
        cur = parent
    return None


def _make_finding(module, file_rel, lineno, model, kind, method, fields, source):
    return {
        'module': module,
        'file': f'{module}/{file_rel}' if file_rel else module,
        'line': lineno,
        'model': model,
        'kind': kind,
        'method': method,
        'fields': fields,
        'source': (source or '').strip()[:200],
    }


def inspect_runtime(path, addons=DEFAULT_ADDONS):
    """Return (temuan, error) untuk satu file Python."""
    module, file_rel, label = _split_addons(path, addons)
    tree, errors = _parse(path, label)
    if tree is None:
        return [], errors

    parents = _parents(tree)
    findings = []
    try:
        with open(path, 'r', encoding='utf-8-sig', errors='ignore') as fh:
            source_text = fh.read()
    except OSError:
        source_text = ''
    env_models = []  # (node, model)
    for node in ast.walk(tree):
        model = _env_model(node)
        if model:
            env_models.append((node, model))

    # (1) rantai langsung dari env['project.*']
    for node, model in env_models:
        calls = _outer_calls(node, parents)
        kind = _classify(calls)
        if kind is None:
            continue
        call = calls[-1] if calls else node
        method = _method_name(call.func) if calls else ''
        findings.append(_make_finding(
            module, file_rel, node.lineno, model, kind, method,
            _literal_fields(call) if kind == 'write' else [],
            ast.get_source_segment(source_text, call) or ''))

    # (2) alias record set lokal: task = env[...].browse(...) ; task.write(...)
    tracked = {}  # (scope, nama) -> [model, ...]
    assignments = sorted(
        (n for n in ast.walk(tree)
         if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None),
        key=lambda n: (n.lineno, n.col_offset))

    for stmt in assignments:
        targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
        origins = None
        root = _root(stmt.value)
        env_model = _env_model(root)
        if env_model:
            origins = [env_model]
        elif isinstance(root, ast.Name):
            origins = tracked.get((_scope_of(stmt, parents), root.id))
        for target in targets:
            if not isinstance(target, ast.Name):
                continue
            key = (_scope_of(stmt, parents), target.id)
            if origins:
                tracked[key] = list(origins)
            else:
                tracked.pop(key, None)

    for call in sorted((n for n in ast.walk(tree) if isinstance(n, ast.Call)),
                       key=lambda n: (n.lineno, n.col_offset)):
        func = call.func
        if not isinstance(func, ast.Attribute):
            continue
        method = func.attr
        if method not in WRITE_METHODS and not method.startswith('action'):
            continue
        root = _root(func)
        if not isinstance(root, ast.Name):
            continue
        origins = tracked.get((_scope_of(call, parents), root.id))
        if not origins:
            continue
        for model in origins:
            findings.append(_make_finding(
                module, file_rel, call.lineno, model, 'write', method,
                _literal_fields(call),
                ast.get_source_segment(source_text, call) or ''))

    # (3) namlah_force_fold: string / keyword, di mana pun dalam file.
    for node in ast.walk(tree):
        hit = ((isinstance(node, ast.keyword) and node.arg == FORCE_FOLD)
               or (isinstance(node, ast.Constant) and node.value == FORCE_FOLD))
        if hit:
            findings.append(_make_finding(
                module, file_rel, node.lineno, '-', 'force_fold', 'with_context',
                [], ast.get_source_segment(source_text, node) or ''))

    unique = {}
    for finding in findings:
        key = (finding['file'], finding['line'], finding['kind'],
               finding['model'], finding['method'], tuple(finding['fields']))
        unique.setdefault(key, finding)
    return list(unique.values()), errors


def collect_runtime(addons=DEFAULT_ADDONS):
    files = iter_addon_files(addons)
    findings = []
    errors = []
    for path in files:
        found, problems = inspect_runtime(path, addons)
        findings.extend(found)
        errors.extend(problems)
    findings.sort(key=lambda f: (f['file'], f['line'], f['kind'], f['model'],
                                 f['method'], f['fields']))
    return files, findings, errors


# ---------------------------------------------------------------- baseline

def _finding_key(finding):
    """Tanpa nomor baris: baseline tetap cocok setelah edit kecil."""
    return (finding['file'], finding['kind'], finding['model'],
            finding['method'], tuple(finding.get('fields') or ()))


def write_baseline(out, findings, level):
    data = {
        'version': 1,
        'owner': OWNER_MODULE,
        'enforce_runtime': level,
        'finding_count': len(findings),
        'findings': findings,
    }
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write('\n')
    return data


def load_baseline(path):
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get('findings'), list):
        return None
    return data


# ---------------------------------------------------------------- allowlist runtime

def _runtime_write_allowed(finding, addons=DEFAULT_ADDONS):
    """Cocokkan (module, file, pola field/alasan) satu per satu."""
    module = finding['module']
    file_rel = _split_addons(os.path.join(addons, finding['file']), addons)[1]
    evidence = ' '.join([finding['method']] + list(finding.get('fields') or []))
    for allowed_module, file_glob, pattern in RUNTIME_WRITE_ALLOWLIST:
        if allowed_module != '*' and allowed_module != module:
            continue
        if not fnmatch.fnmatchcase(file_rel, file_glob):
            continue
        if pattern.startswith('reason:'):
            return pattern[len('reason:'):].strip() or 'alasan kosong'
        try:
            if re.search(pattern, evidence, re.IGNORECASE):
                return RUNTIME_WRITE_REASONS.get(
                    (allowed_module, file_glob, pattern), 'field domain konsumen')
        except re.error:
            continue
    return None


# ---------------------------------------------------------------- CLI

def _format(finding):
    fields = ','.join(finding.get('fields') or [])
    extra = f' [{fields}]' if fields else ''
    return (f"{finding['file']}:{finding['line']}: {finding['kind']} "
            f"{finding['model']}.{finding['method']}{extra}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='guard kepemilikan project.* (_inherit + runtime AST)')
    parser.add_argument('--enforce', action='store_true',
                        help='exit 1 bila ada violation (default: warn, exit 0); '
                             'anti-vacuous & allowlist invalid tetap gagal')
    parser.add_argument('--enforce-runtime', choices=ENFORCE_LEVELS,
                        default='write',
                        help='none|read|write; default write. read: default WARN '
                             'kecuali level=read. force_fold selalu violation.')
    parser.add_argument('--root', default=DEFAULT_ADDONS,
                        help='root addons yang di-scan')
    parser.add_argument('--baseline', default=DEFAULT_BASELINE,
                        help='baseline temuan yang disetujui (JSON)')
    parser.add_argument('--enforce-adr002', action='store_true',
                        help='hitung temuan company-as-koloni sebagai violation')
    parser.add_argument('--write-baseline', action='store_true',
                        help='tulis temuan runtime saat ini ke --baseline, lalu '
                             'pakai baseline tersebut dalam run ini')
    parser.add_argument('--verbose', action='store_true',
                        help='cetak semua temuan (default: ringkas)')
    args = parser.parse_args(argv)

    addons = args.root
    hard = _validate_allowlists(addons)

    model_files = iter_model_files(addons)
    if not model_files:
        hard.append(f'{_rel(addons)}:0: tidak ada file models/**/*.py yang '
                    'ter-scan (anti-vacuous; guard tidak boleh dilewati)')
    runtime_files, findings, parse_errors = collect_runtime(addons)
    adr002_findings = collect_adr002(addons)
    hard.extend(parse_errors)
    if not runtime_files:
        hard.append(f'{_rel(addons)}:0: tidak ada file **/*.py yang ter-scan '
                    '(anti-vacuous; guard tidak boleh dilewati)')

    # Cek _inherit lama tetap jalan.
    inherit_violations = []
    consumers = set()
    for path in model_files:
        module, _file_rel, label = _split_addons(path, addons)
        inherits, errors = scan(path)
        hard.extend(errors)
        for lineno, model in inherits:
            if module == OWNER_MODULE:
                continue
            consumers.add(module)
            if module in ALLOWLIST:
                continue
            inherit_violations.append(
                f'{label}:{lineno}: _inherit {model!r} di luar {OWNER_MODULE} '
                'dan tidak ada di ALLOWLIST')
    hard.extend(inherit_violations)
    hard = list(dict.fromkeys(hard))  # syntax error pada models/ terhitung sekali

    # Baseline: tulis dulu bila diminta, lalu pakai untuk suppress.
    if args.write_baseline:
        baseline_findings = [f for f in findings
                             if f['kind'] in ('read', 'write')
                             and f['module'] != OWNER_MODULE
                             and not _runtime_write_allowed(f, addons)]
        write_baseline(args.baseline, baseline_findings, args.enforce_runtime)
        baseline = load_baseline(args.baseline)
        if baseline is None:
            hard.append(f'{_rel(args.baseline)}:0: gagal membaca baseline '
                        'yang baru ditulis')
    elif os.path.exists(args.baseline):
        baseline = load_baseline(args.baseline)
        if baseline is None:
            hard.append(f'{_rel(args.baseline)}:0: baseline tidak valid '
                        '(JSON dengan field "findings" wajib ada)')
    else:
        baseline = None

    approved = set()
    if baseline:
        approved = {_finding_key(f) for f in baseline['findings']
                    if isinstance(f, dict) and f.get('file')}

    violations = []
    warnings = []
    allowed = 0
    current_keys = {_finding_key(f) for f in findings
                    if f['kind'] in ('read', 'write')}
    for finding in findings:
        key = _finding_key(finding)
        if key in approved:
            allowed += 1
            continue
        kind = finding['kind']
        if kind == 'svc':
            continue
        text = _format(finding)
        if kind == 'force_fold':
            if finding['module'] != OWNER_MODULE:
                violations.append(text + ' (namlah_force_fold dilarang; '
                                  'pakai namlah_set_stage(force=True, reason=...))')
            continue
        if finding['module'] == OWNER_MODULE:
            continue
        if kind == 'write':
            if args.enforce_runtime == 'none':
                warnings.append(text)
                continue
            reason = _runtime_write_allowed(finding, addons)
            if reason:
                allowed += 1
                continue
            violations.append(text + ' (mutasi inti harus lewat Service API; '
                              'daftarkan field+alasan di RUNTIME_WRITE_ALLOWLIST '
                              'atau baseline)')
        elif kind == 'read':
            if args.enforce_runtime == 'read':
                violations.append(text + ' (read di-enforce oleh '
                                  '--enforce-runtime=read)')
            else:
                warnings.append(text)

    if args.enforce_adr002:
        violations.extend(adr002_findings)

    # Baseline usang wajib di-regenerate (tidak boleh diamankan diam-diam).
    if baseline:
        for entry in baseline['findings']:
            if not isinstance(entry, dict):
                hard.append(f'{_rel(args.baseline)}:0: entri baseline bukan objek')
                continue
            key = (entry.get('file'), entry.get('kind'), entry.get('model'),
                   entry.get('method'), tuple(entry.get('fields') or ()))
            if key not in current_keys:
                hard.append(f'{_rel(args.baseline)}:{entry.get("line", 0)}: '
                            f'entri baseline sudah tidak cocok: {entry.get("file")} '
                            f'{entry.get("kind")} (regenerate dengan --write-baseline)')

    counts = {kind: sum(1 for f in findings if f['kind'] == kind)
              for kind in ('svc', 'read', 'write', 'force_fold')}
    summary = (f'project-owner: {len(violations)} violation(s), '
               f'{len(warnings)} warn, {allowed} allowed; '
               f'{len(model_files)} file _inherit, {len(runtime_files)} file runtime; '
               f'svc={counts["svc"]} read={counts["read"]} '
               f'write={counts["write"]} force_fold={counts["force_fold"]} '
               f'({len(consumers)} konsumen _inherit terdaftar)')
    print(summary)
    if adr002_findings and not args.enforce_adr002:
        print(f'  adr002: {len(adr002_findings)} warn (--enforce-adr002 untuk enforce)',
              file=sys.stderr)

    enforcing = bool(args.enforce or args.enforce_adr002)
    all_items = hard + violations + warnings
    if all_items:
        mode = ('ENFORCE (exit 1)' if enforcing and (violations or hard)
                else 'ENFORCE (clean)' if enforcing else 'WARN (exit 0)')
        print('  mode: ' + mode + (' + hard failures' if hard else ''),
              file=sys.stderr)
        shown = all_items if args.verbose else all_items[:20]
        for item in shown:
            stream = sys.stderr if item in hard + violations else sys.stdout
            print('  ' + item, file=stream)
        if not args.verbose and len(all_items) > len(shown):
            print(f'  ... dan {len(all_items) - len(shown)} temuan lain '
                  '(--verbose untuk semua)', file=sys.stderr)

    if hard:
        print('\nHard failure (anti-vacuous / allowlist / baseline / syntax): '
              'guard gagal walau dalam mode warn.', file=sys.stderr)
        return 1
    if violations:
        print('\nSolusi: pindahkan mutasi ke Service API namlah_project, '
              'atau tambahkan field+alasan ke RUNTIME_WRITE_ALLOWLIST / '
              'baseline (--write-baseline).', file=sys.stderr)
        if enforcing:
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
