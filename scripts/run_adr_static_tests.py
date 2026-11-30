#!/usr/bin/env python3
"""Jalankan seluruh uji statis ADR-001/ADR-002 tanpa Odoo live / DB.

Runner ini sengaja memakai ``unittest discover`` per berkas, bukan discovery
seluruh folder ``tests``: beberapa berkas lain di folder yang sama mengimpor
``odoo`` dan hanya bisa dijalankan oleh ``odoo --test-enable`` di staging
(ADR-002 Y12).

Seluruh daftar ``CASES`` di bawah dijalankan per berkas; runner juga memakai
3 guard AST/source-based:

* ``x_status`` — dilarang menulis langsung `active`/`rejected` di jalur
  pendaftaran/role API (harus lewat `request_membership`/`decide_membership`);
* ``template`` — kode template kanonik harus AKT-SEMUT-BARU-01 /
  AKT-KOLONI-BARU-01;
* ``company` — pemetaan/domain company→koloni wajib beranotasi ADR-002 §7.5
  (company_id/company_ids bukan pembeda koloni aktif).

Jalankan dari root repo::

    python3 scripts/run_adr_static_tests.py
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADDONS = ROOT / 'namlah-odoo-addons'
API = ADDONS / 'namlah_api'
CONTROLLERS = API / 'controllers'
HELPERS_PATH = CONTROLLERS / 'helpers.py'
TEMPLATES_PATH = ADDONS / 'namlah_project' / 'data' / 'work_templates.xml'

# (modul, nama berkas uji) — semua berkas di sini harus murni Python / AST.
CASES = (
    ('namlah_core', 'test_membership_schema.py'),
    ('namlah_hr', 'test_hr_schema.py'),
    ('namlah_membership', 'test_membership_activation.py'),
    ('namlah_api', 'test_koloni_create.py'),
    ('namlah_api', 'test_api_membership_gate_static.py'),
    ('namlah_api', 'test_role_revoke_gate_static.py'),
    ('namlah_catalog', 'test_warehouse_acl.py'),
    ('namlah_project', 'test_work_template_schema.py'),
    ('namlah_qr', 'test_role_identity.py'),
    ('namlah_api', 'test_tenant_helper_static.py'),
    ('namlah_api', 'test_role_mirror_gate_static.py'),
    ('namlah_api', 'test_transport_role_gate_static.py'),
    ('namlah_jastip', 'test_koloni_scope_failclosed_static.py'),
    ('namlah_pinjam', 'test_koloni_scope_failclosed_static.py'),
    ('namlah_portal_kasir', 'test_role_mirror_gate_static.py'),
    ('namlah_telegram', 'test_register_member_gate.py'),
)

EXPECTED_TEMPLATES = {
    'TEMPLATE_SEMUT': 'AKT-SEMUT-BARU-01',
    'TEMPLATE_KOLONI': 'AKT-KOLONI-BARU-01',
}
ANNOTATION_RE = re.compile(r'ADR-002\s*(?:§\s*)?7\.5', re.IGNORECASE)
# Route pendaftaran/role; policy agar guard tidak bergantung pada gaya
# penulisan dekorator (boleh @namlah_route / @http.route / string variabel).
REGISTRATION_ROUTE_RE = re.compile(
    r"""['"]/api/(?:semut/register|koloni/create|roles|colonies"""
    r"""|koloni/members|umkm/store/create)(?:[/<'"])"""
)
FORBIDDEN_STATUS = frozenset({'active', 'rejected'})
MEMBERSHIP_MODEL = 'x_namlah.membership'
COMPANY_FIELDS = frozenset({'company_id', 'company_ids'})
KOLONI_FIELDS = frozenset({
    'x_namlah_koloni_code', 'x_koloni_code', 'x_namlah_department_id',
    'x_namlah_is_koloni',
})
SCOPE_FUNCTION_RE = re.compile(r'koloni.*(company|scope)|(company|scope).*koloni',
                               re.IGNORECASE)


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:  # pragma: no cover - path selalu di bawah ROOT
        return str(path)


def _read(path: Path) -> str | None:
    """Baca sumber; None bila file belum ada (guard tetap bisa jalan)."""
    try:
        return path.read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        return None


def _constant_assignments(tree: ast.Module) -> dict[str, object]:
    values = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, TypeError):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name):
                values[target.id] = value
    return values


def _status_literal(node):
    """Status literal dari nilai x_status (konstan / IfExp / tuple)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value.strip().lower() if node.value.strip().lower() in FORBIDDEN_STATUS else None
    if isinstance(node, ast.IfExp):
        return _status_literal(node.body) or _status_literal(node.orelse)
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        for item in node.elts:
            found = _status_literal(item)
            if found:
                return found
    return None


def _dict_statuses(node):
    """Ambil x_status terlarang dari literal dict / dict(...)."""
    statuses = []
    if isinstance(node, ast.Dict):
        values = [value for key, value in zip(node.keys, node.values)
                  if (isinstance(key, ast.Constant) and key.value == 'x_status')]
    elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
          and node.func.id == 'dict'):
        values = [kw.value for kw in node.keywords if kw.arg == 'x_status']
    else:
        return statuses
    for value in values:
        found = _status_literal(value)
        if found:
            statuses.append(found)
    return statuses


def _string_constants(node):
    """Literal string di kode fungsi tanpa docstring."""
    for child in ast.iter_child_nodes(node):
        if (isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef,
                              ast.ClassDef))
                and isinstance(child, ast.Expr)
                and isinstance(child.value, ast.Constant)
                and isinstance(child.value.value, str)):
            continue
        if isinstance(child, ast.Constant) and isinstance(child.value, str):
            yield child.value
        yield from _string_constants(child)


def _root_name(node):
    """Origin dari rantai atribut/panggilan: `x.sudo().write` → Name('x')."""
    while isinstance(node, (ast.Attribute, ast.Call)):
        node = node.func if isinstance(node, ast.Call) else node.value
    return node


def _membership_names(func):
    """Nama lokal yang terikat ke record/model `x_namlah.membership`."""
    names = set()
    for _ in range(4):
        changed = False
        for node in ast.walk(func):
            if isinstance(node, ast.Assign):
                targets = [t for t in node.targets if isinstance(t, ast.Name)]
                value = node.value
            elif isinstance(node, (ast.For, ast.comprehension)):
                targets = [node.target] if isinstance(node.target, ast.Name) else []
                value = node.iter
            else:
                continue
            if not value:
                continue
            root = _root_name(value)
            binds = (MEMBERSHIP_MODEL in set(_string_constants(value))
                     or (isinstance(root, ast.Name) and root.id in names))
            if binds:
                for target in targets:
                    if target.id not in names:
                        names.add(target.id)
                        changed = True
        if not changed:
            break
    return names


def _assigned_dicts(func):
    """`vals = {...}` di dalam fungsi, untuk write(vals) gaya tidak literal."""
    mapping = {}
    for node in ast.walk(func):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    mapping[target.id] = node.value
    return mapping


def _has_registration_route(source: str, tree: ast.Module) -> bool:
    """File API pendaftaran/role: route di dekorator, bukan string di peta menu."""
    for func in ast.walk(tree):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in func.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            for arg in decorator.args:
                if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                        and REGISTRATION_ROUTE_RE.search(arg.value)):
                    return True
    # Fallback untuk gaya dekorator yang tidak standar.
    return any(line.lstrip().startswith('@') and REGISTRATION_ROUTE_RE.search(line)
               for line in source.splitlines())


def _guard_direct_status() -> list[str]:
    """(a) Pendaftaran/role API dilarang write x_status active/rejected."""
    findings = []
    for path in sorted(CONTROLLERS.glob('*.py')):
        source = _read(path)
        if source is None:
            continue
        try:
            tree = ast.parse(source)
        except SyntaxError as exc:
            findings.append(
                f'{_rel(path)}:{exc.lineno or 1} — gagal di-parse ({exc.msg}); '
                'guard x_status tidak bisa memeriksa file ini'
            )
            continue
        if not _has_registration_route(source, tree):
            continue
        module_assigned = _assigned_dicts(tree)
        for func in ast.walk(tree):
            if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            assigned = dict(module_assigned)
            assigned.update(_assigned_dicts(func))
            member_names = _membership_names(func)
            for call in ast.walk(func):
                if not (isinstance(call, ast.Call)
                        and isinstance(call.func, ast.Attribute)
                        and call.func.attr in ('write', 'create')):
                    continue
                root = _root_name(call.func)
                # Nama variabel `...membership...` diterima juga bila binding
                # tidak bisa diikuti AST (mis. hasil dari helper lain).
                named_member = (isinstance(root, ast.Name)
                                and ('membership' in root.id.lower()
                                     or root.id in member_names))
                is_member = (MEMBERSHIP_MODEL in set(_string_constants(call.func))
                             or named_member)
                if not is_member:
                    continue  # status model lain (produk, link koloni, dll.)
                args = list(call.args) + [kw.value for kw in call.keywords]
                for arg in args:
                    literal = arg if isinstance(arg, (ast.Dict, ast.Call)) else assigned.get(
                        arg.id if isinstance(arg, ast.Name) else None)
                    statuses = _dict_statuses(literal) if literal is not None else []
                    if statuses:
                        findings.append(
                            f'{_rel(path)}:{call.lineno} — {call.func.attr} menulis '
                            f"x_status={statuses[0]!r} pada membership secara langsung "
                            'di jalur pendaftaran/role; pakai '
                            'request_membership()/decide_membership() (ADR-002 D3/D5)'
                        )
                        break
    return findings


def _guard_templates() -> list[str]:
    """(b) Kode template membership kanonik tidak boleh berubah."""
    findings = []
    source = _read(HELPERS_PATH)
    if source is None:
        return [f'{_rel(HELPERS_PATH)} tidak ditemukan']
    try:
        values = _constant_assignments(ast.parse(source))
    except SyntaxError as exc:
        return [f'{_rel(HELPERS_PATH)}:{exc.lineno or 1} — gagal di-parse ({exc.msg})']
    for name, expected in EXPECTED_TEMPLATES.items():
        actual = values.get(name)
        if actual != expected:
            findings.append(
                f'{_rel(HELPERS_PATH)} — {name}={actual!r}, wajib {expected!r} (ADR-002 D4)')
    xml_source = _read(TEMPLATES_PATH)
    if xml_source is None:
        return findings + [f'{_rel(TEMPLATES_PATH)} tidak ditemukan']
    try:
        records = ET.fromstring(xml_source)
    except ET.ParseError as exc:
        return findings + [f'{_rel(TEMPLATES_PATH)} — XML rusak: {exc}']
    codes = {
        (field.text or '').strip()
        for field in records.findall(".//field[@name='x_code']")
    }
    for expected in EXPECTED_TEMPLATES.values():
        if expected not in codes:
            findings.append(
                f'{_rel(TEMPLATES_PATH)} — template {expected} tidak ditemukan (ADR-002 D4)')
    return findings


def _guard_company_scope() -> list[str]:
    """(c) company→koloni tanpa anotasi ADR-002 §7.5 dilarang."""
    findings = []
    for path in sorted(ADDONS.rglob('*.py')):
        relative = path.relative_to(ADDONS).parts
        if ('namlah-work' in relative or 'tests' in relative
                or 'migrations' in relative):
            continue
        source = _read(path)
        if source is None:
            continue
        annotated = bool(ANNOTATION_RE.search(source))
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue  # file sedang diedit tim lain; bukan fokus guard ini
        for func in ast.walk(tree):
            if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if not SCOPE_FUNCTION_RE.search(func.name):
                continue
            constants = set(_string_constants(func))
            mapping = "res.company" in constants or bool(constants & COMPANY_FIELDS)
            if not mapping or not (constants & KOLONI_FIELDS):
                continue
            if not annotated:
                findings.append(
                    f'{_rel(path)}:{func.lineno} — {func.name} memetakan company ke '
                    'koloni tanpa anotasi ADR-002 §7.5; company bukan pembeda koloni aktif'
                )
        # Domain yang menggabungkan company_id/company_ids dengan kode koloni.
        for node in ast.walk(tree):
            if not isinstance(node, (ast.List, ast.Tuple)):
                continue
            fields = [
                item.elts[0].value for item in node.elts
                if (isinstance(item, ast.Tuple) and len(item.elts) >= 3
                    and isinstance(item.elts[0], ast.Constant)
                    and isinstance(item.elts[0].value, str))
            ]
            if (any(field in COMPANY_FIELDS for field in fields)
                    and any(field in KOLONI_FIELDS for field in fields)
                    and not annotated):
                findings.append(
                    f'{_rel(path)}:{node.lineno} — domain menggabungkan company dan '
                    'koloni tanpa anotasi ADR-002 §7.5 (ADR-002 §11.1)'
                )
    return findings


GUARDS = (
    ('x_status', _guard_direct_status),
    ('template', _guard_templates),
    ('company_scope', _guard_company_scope),
)


def main() -> int:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    failed: list[str] = []
    total = 0
    for module, pattern in CASES:
        start = ROOT / 'namlah-odoo-addons' / module / 'tests'
        command = [sys.executable, '-m', 'unittest', 'discover',
                   '-s', str(start), '-p', pattern]
        result = subprocess.run(command, cwd=ROOT, env=env, text=True,
                                capture_output=True, check=False)
        output = result.stderr or result.stdout
        match = re.search(r'Ran (\d+) test', output)
        count = int(match.group(1)) if match else -1
        total += max(count, 0)
        status = 'OK' if result.returncode == 0 else 'GAGAL'
        print(f'{module:20} {pattern:35} {count:3} tes  {status}')
        if result.returncode != 0:
            failed.append(f'{module}/{pattern}')
            print(output.strip())
    print(f'TOTAL {total} tes statis ADR; {len(failed)} berkas gagal.')

    guard_findings = {}
    for name, check in GUARDS:
        findings = check()
        guard_findings[name] = findings
        status = 'OK' if not findings else 'GAGAL'
        print(f'guard {name:14} {"(ast/source)":35} {len(findings):3} temuan  {status}')
        for finding in findings:
            print(f'  - {finding}')
    print(f'GUARD {len(GUARDS)} pemeriksaan; '
          f'{sum(len(items) for items in guard_findings.values())} temuan.')
    return 1 if failed or any(guard_findings.values()) else 0


if __name__ == '__main__':
    raise SystemExit(main())
