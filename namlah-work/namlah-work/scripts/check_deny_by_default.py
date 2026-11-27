#!/usr/bin/env python
"""Guard deny-by-default untuk SELURUH route /api/... di addons Odoo.

Rule yang diperiksa (AST, bukan regex) untuk setiap dekorator
``@http.route`` / ``@namlah_route`` dengan rule ``/api/...``:

* harus memakai ``@namlah_route`` (bukan ``@http.route`` biasa);
* harus menyebut ``peran=[...]`` tidak kosong;
* harus menyebut ``scope=...`` tidak kosong;
* tidak boleh ``cors='*'`` (wildcard origin).

CLI:

* default = **warn**: violation dicetak, exit 0;
* ``--enforce``: exit 1 bila ada violation;
* anti-vacuous: bila tidak ada file controller / tidak ada route /api/...
  yang ter-scan, exit 1 juga dalam mode warn;
* ``--write-inventory`` menulis baseline route ke
  ``scripts/api_route_inventory.json``;
* ``--check-inventory`` membandingkan source dengan baseline tersebut.

Fungsi publik untuk pemanggil lain (mis. test / CI lain):

* ``scan(path)`` -> list string violation ``path:line: pesan`` (path boleh file
  atau directory; directory di-scan anti-vacuous);
* ``collect(root)`` -> ``(files, routes, violations)``;
* ``build_inventory(root)`` / ``write_inventory(out, root)``.
"""
import argparse
import ast
import glob
import json
import os
import sys
from urllib.parse import urlsplit

API_PREFIX = '/api/'
V0_PREFIX = '/v0/'
ROUTE_NAMES = {'route', 'namlah_route'}

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(_SCRIPT_DIR)
DEFAULT_ROOT = os.path.join(_REPO_ROOT, 'namlah-odoo-addons')
INVENTORY_PATH = os.path.join(_SCRIPT_DIR, 'api_route_inventory.json')


# ---------------------------------------------------------------- helpers

def _rel(path, root=None):
    """Path dengan separator '/' (stabil di CI Linux/macOS/Windows)."""
    text = os.fspath(path)
    base = root or _REPO_ROOT
    try:
        rel = os.path.relpath(os.path.abspath(text), os.path.abspath(base))
        if not rel.startswith('..' + os.sep) and rel != '..':
            return rel.replace(os.sep, '/')
    except (ValueError, OSError):
        pass
    return text.replace(os.sep, '/')


def iter_controller_files(root):
    """Semua ``namlah-odoo-addons/**/controllers/*.py`` di bawah root."""
    pattern = os.path.join(root, '**', 'controllers', '*.py')
    return sorted(glob.glob(pattern, recursive=True))


def _static_strings(node):
    """String literal dari argumen Constant / List / Tuple of Constant."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, (ast.List, ast.Tuple)):
        return [e.value for e in node.elts
                if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    return []


def _kwargs(call):
    return {kw.arg: kw.value for kw in call.keywords if kw.arg}


def _is_route_call(call):
    if not isinstance(call, ast.Call):
        return False
    func = call.func
    if isinstance(func, ast.Attribute):
        return func.attr in ROUTE_NAMES
    if isinstance(func, ast.Name):
        return func.id in ROUTE_NAMES
    return False


def _decorator_name(call):
    func = call.func
    if isinstance(func, ast.Attribute):
        return f'{getattr(func.value, "id", "http")}.{func.attr}'
    return getattr(func, 'id', 'route')


def _method_values(call, name):
    """Daftar method dari kwarg ``methods`` (atau argumen ke-2 namlah_route)."""
    kwargs = _kwargs(call)
    node = kwargs.get('methods')
    if node is None and name == 'namlah_route' and len(call.args) >= 2:
        node = call.args[1]
    methods = _static_strings(node)
    if not methods:
        # Odoo default untuk http.route adalah GET; tandai bila dinamis.
        return ['GET'] if node is None else []
    return methods


# ---------------------------------------------------------------- inti scan

def inspect_file(path, root=None):
    """Return ``(routes, violations)`` untuk satu file Python."""
    routes = []
    violations = []
    label = _rel(path, root)
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
            source = fh.read()
    except OSError as exc:
        return [], [f'{label}:0: gagal membaca file: {exc}']
    try:
        tree = ast.parse(source, filename=label)
    except SyntaxError as exc:
        return [], [f'{label}:{exc.lineno or 1}: gagal parse syntax: {exc.msg}']

    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if not _is_route_call(decorator):
                continue
            name = _decorator_name(decorator)
            short_name = decorator.func.attr if isinstance(decorator.func, ast.Attribute) \
                else decorator.func.id
            if not decorator.args:
                continue
            paths = _static_strings(decorator.args[0])
            kwargs = _kwargs(decorator)
            # Wildcard CORS dilarang pada SEMUA route, termasuk webhook/publik
            # di luar prefix /api/ (mini app Telegram & inbound email yang
            # dipanggil same-origin / server-side tidak membutuhkannya).
            cors = kwargs.get('cors')
            if isinstance(cors, ast.Constant) and cors.value == '*':
                for path_value in (paths or ['(path dinamis)']):
                    violations.append(
                        f'{label}:{decorator.lineno}: route "{path_value}" '
                        "memakai cors='*' (wildcard origin dilarang)")
            api_paths = [p for p in paths if p.startswith(API_PREFIX)]
            if not api_paths:
                continue
            methods = _method_values(decorator, short_name)
            for rule_value in api_paths:
                routes.append({
                    'path': rule_value,
                    'method': methods,
                    'file': label,
                    'line': decorator.lineno,
                    'decorator': name,
                    'handler': node.name,
                })

                def violation(msg, rule=rule_value):
                    return f'{label}:{decorator.lineno}: route "{rule}" {msg}'

                if short_name != 'namlah_route':
                    violations.append(violation('memakai @http.route biasa (wajib @namlah_route; deny-by-default)'))
                # namlah_route(rule, methods, peran, scope, ...) juga boleh
                # memakai argumen posisi; http.route selalu memakai kwarg.
                peran = kwargs.get('peran')
                if peran is None and short_name == 'namlah_route' and len(decorator.args) >= 3:
                    peran = decorator.args[2]
                if peran is None:
                    violations.append(violation('tanpa peran=[...] (deny-by-default)'))
                elif isinstance(peran, (ast.List, ast.Tuple, ast.Set)) and not peran.elts:
                    violations.append(violation('peran=[] (deny-by-default)'))
                scope = kwargs.get('scope')
                if scope is None and short_name == 'namlah_route' and len(decorator.args) >= 4:
                    scope = decorator.args[3]
                if scope is None:
                    violations.append(violation('tanpa scope=... (deny-by-default)'))
                elif isinstance(scope, (ast.List, ast.Tuple, ast.Set)) and not scope.elts:
                    violations.append(violation('scope=[] (deny-by-default)'))
                scopes_value = _static_strings(scope) if scope is not None else []
                if 'public' in scopes_value:
                    justification = kwargs.get('justification')
                    if justification is None or not str(
                            getattr(justification, 'value', '') or '').strip():
                        violations.append(violation(
                            "memakai scope='public' tanpa justification (deny-by-default)"))
    return routes, violations


def collect(root=DEFAULT_ROOT):
    """Scan seluruh controller di bawah root; return (files, routes, violations)."""
    files = iter_controller_files(root)
    routes = []
    violations = []
    for path in files:
        # Label relatif ke root repo (bukan root addons) agar inventory & violation
        # menunjukkan path yang sama seperti di CI / git.
        found, problems = inspect_file(path)
        routes.extend(found)
        violations.extend(problems)
    return files, routes, violations


def scan(path):
    """List violation ``path:line: pesan`` untuk satu file / directory.

    Dipakai Agen B / test: ``scan('.../controllers/foo.py')``. Untuk directory,
    file controller dicari rekursif dan kondisi "tidak ada route ter-scan"
    ikut dilaporkan sebagai violation anti-vacuous.
    """
    if os.path.isdir(path):
        files = iter_controller_files(path)
        routes = []
        violations = []
        for filename in files:
            found, problems = inspect_file(filename, path)
            routes.extend(found)
            violations.extend(problems)
        if not files:
            violations.append(f'{_rel(path)}:0: tidak ada file controllers/*.py yang ter-scan (anti-vacuous)')
        elif not routes:
            violations.append(f'{_rel(path)}:0: tidak ada route {API_PREFIX}... yang ter-scan (anti-vacuous)')
        return violations
    return inspect_file(path)[1]


# ---------------------------------------------------------------- inventory

def build_inventory(root=DEFAULT_ROOT):
    """Baseline route: path, method, file, line ( Plus decorator/handler)."""
    _files, routes, _violations = collect(root)
    routes = sorted(routes, key=lambda r: (r['file'], r['line'], r['path'], tuple(r['method'])))
    return {
        'version': 1,
        'root': _rel(root),
        'route_count': len(routes),
        'routes': routes,
    }


def write_inventory(out=INVENTORY_PATH, root=DEFAULT_ROOT):
    data = build_inventory(root)
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=False)
        fh.write('\n')
    return data


def load_inventory(path=INVENTORY_PATH):
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _route_key(route):
    return (route.get('path'), tuple(route.get('method') or ()),
            route.get('file'), route.get('line'))


def inventory_drift(current, baseline):
    """Violation untuk route baru / hilang dibanding baseline."""
    if not isinstance(baseline, dict):
        return []
    now = {_route_key(r) for r in current}
    before = {_route_key(r) for r in baseline.get('routes', [])}
    out = []
    for key in sorted(now - before, key=lambda k: (str(k[2]), k[3] or 0, str(k[0]))):
        out.append(f'{key[2]}:{key[3]}: route baru "{key[0]}" belum ada di baseline inventory')
    for key in sorted(before - now, key=lambda k: (str(k[2]), k[3] or 0, str(k[0]))):
        out.append(f'{key[2]}:{key[3]}: route "{key[0]}" hilang dari source')
    return out


# ---------------------------------------------------------------- CLI

def main(argv=None):
    parser = argparse.ArgumentParser(description='deny-by-default check untuk route /api/...')
    parser.add_argument('--enforce', action='store_true',
                        help='exit 1 bila ada violation (default: warn, exit 0)')
    parser.add_argument('--root', default=DEFAULT_ROOT, help='root addons yang di-scan')
    parser.add_argument('--inventory', default=INVENTORY_PATH, help='path baseline inventory JSON')
    parser.add_argument('--write-inventory', action='store_true',
                        help='tulis inventory route dari source ke --inventory')
    parser.add_argument('--check-inventory', action='store_true',
                        help='laporkan route baru/hilang dibanding baseline')
    parser.add_argument('--verbose', action='store_true', help='cetak semua violation')
    args = parser.parse_args(argv)

    files, routes, violations = collect(args.root)

    # Anti-vacuous: mode warn TIDAK boleh hijau karena tidak ada yang di-scan.
    if not files:
        print('deny-by-default: GAGAL — tidak ada file controllers/*.py yang ter-scan '
              f'di {_rel(args.root)} (anti-vacuous)', file=sys.stderr)
        return 1
    if not routes:
        print('deny-by-default: GAGAL — tidak ada route /api/... yang ter-scan '
              f'di {_rel(args.root)} (anti-vacuous)', file=sys.stderr)
        return 1

    if args.write_inventory:
        write_inventory(args.inventory, args.root)
    if args.check_inventory:
        baseline = load_inventory(args.inventory)
        if baseline is None:
            violations.append(f'{_rel(args.inventory)}:0: baseline inventory tidak ditemukan/tidak valid')
        else:
            violations.extend(inventory_drift(routes, baseline))
            baseline_count = baseline.get('route_count')
            if isinstance(baseline_count, int) and len(routes) < baseline_count:
                violations.append(
                    f'{_rel(args.inventory)}:0: route ter-scan {len(routes)} '
                    f'lebih sedikit dari baseline {baseline_count} (anti-vacuous)')

    summary = (f'deny-by-default: {len(violations)} violation(s) pada '
               f'{len(routes)} route {API_PREFIX}... dari {len(files)} file')
    print(summary)
    if violations:
        print('  mode: ' + ('ENFORCE (exit 1)' if args.enforce else 'WARN (exit 0)'))
        shown = violations if args.verbose else violations[:20]
        for item in shown:
            print('  ' + item, file=sys.stderr)
        if not args.verbose and len(violations) > len(shown):
            print(f'  ... dan {len(violations) - len(shown)} violation lain (--verbose untuk semua)',
                  file=sys.stderr)
        if args.enforce:
            return 1
    else:
        print('  mode: OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
