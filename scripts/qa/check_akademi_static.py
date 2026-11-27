#!/usr/bin/env python3
"""Gate statis offline (stdlib) untuk paket Namlah Akademi.

Menjalankan pemeriksaan tanpa Odoo, tanpa Node, dan tanpa jaringan:

* manifest kedua modul parseable lewat ``ast.literal_eval`` dan versinya tepat;
* semua file .py di kedua modul bisa di-``compile()``;
* semua file .xml di kedua modul bisa di-``xml.etree.ElementTree.parse()``;
* tidak ada identifier field XP lokal (pencocokan identifier, bukan prosa);
* ``answer_key_json`` dideklarasikan dengan ``groups=`` yang memuat
  ``akademi.group_teacher`` atau ``base.group_system``;
* ICP ``namlah.akademi.publish_enabled`` default ``False`` di data XML;
* tidak ada ``cors='*'`` di source bridge;
* ``content/curriculum.json`` (bila ada) memuat angka kanonik soal 17-20;
* tidak ada karakter CJK di tiga file yang dimiliki agen qa.

Status per check: PASS / FAIL / SKIP. SKIP hanya dipakai bila artefak yang
memang belum dibuat belum tersedia (agen lain masih bekerja); bila file sudah
ada tetapi isinya melanggar, check berstatus FAIL. Exit code 1 bila ada FAIL.

Jalankan: python3 scripts/qa/check_akademi_static.py
"""
from __future__ import annotations

import ast
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ADDONS = ROOT / 'namlah-odoo-addons'
CONTENT_JSON = ADDONS / 'akademi_core' / 'content' / 'curriculum.json'

MODULES = (
    ('akademi_core', '20.0.1.0.0'),
    ('semut_academy_bridge', '20.0.2.0.0'),
)
BANNED_FIELDS = frozenset({
    'xp', 'xp_local', 'xpLocal', 'local_xp', 'score_local',
})
ALLOWED_GROUPS = frozenset({
    'akademi.group_teacher', 'base.group_system',
})
PUBLISH_KEY = 'namlah.akademi.publish_enabled'
CJK_RE = re.compile('[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]')
CORS_WILDCARD_RE = re.compile(r'\bcors\s*=\s*(["\'])\*(["\'])')

OWNED_FILES = (
    'scripts/qa/check_akademi_static.py',
    'namlah-odoo-addons/verify_semut_academy_bridge.cjs',
    'Docs/akademi/IMPLEMENTASI.md',
)

# (label, daftar pola yang diterima). Komma dan titik desimal keduanya sah.
CANONICAL_VALUES = (
    ('2,513x10^-3 (L, soal 17)', (
        r'2[.,]513\s*[x*\u00d7]\s*10\s*[\^\-\u2212\u207b]*\s*3',
        r'2[.,]513\s*[eE]\s*\-?3',
        r'0[.,]002513',
        r'2[.,]513\s*mH',
    )),
    ('50,3 mV (epsilon, soal 17)', (
        r'50[.,]3\s*mV',
        r'5[.,]03\s*[x*\u00d7]\s*10\s*[\^\-\u2212\u207b]*\s*2\s*V',
        r'0[.,]0503\s*V',
    )),
    ('0,50 A (I_Q, soal 19)', (r'0[.,]5(?:0)?\s*A\b',)),
    ('550 V (V_s, soal 20)', (r'550\s*V\b',)),
    ('440 W (daya, soal 20)', (r'440\s*W\b',)),
    ('0,80 W (audit BI lv, soal 18)', (r'0[.,]8(?:0)?\s*W\b',)),
)


def rel(path: Path) -> str:
    """Path relatif terhadap root repo dengan separator '/'."""
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


class Results:
    """Kumpulan hasil check dengan pencetakan ringkas."""

    def __init__(self):
        self.items = []

    def add(self, name: str, status: str, detail: str) -> None:
        self.items.append((name, status))
        print(f'[{status:4}] {name}: {detail}')

    def skip(self, name: str, detail: str) -> None:
        self.add(name, 'SKIP', 'belum tersedia - ' + detail)

    def fail(self, name: str, detail: str) -> None:
        self.add(name, 'FAIL', detail)

    def ok(self, name: str, detail: str) -> None:
        self.add(name, 'PASS', detail)

    @property
    def failed(self) -> int:
        return sum(1 for _name, status in self.items if status == 'FAIL')

    def summary(self) -> None:
        counts = {status: sum(1 for _n, s in self.items if s == status)
                  for status in ('PASS', 'FAIL', 'SKIP')}
        print()
        print('=== ringkasan: {} PASS, {} FAIL, {} SKIP (dari {} check) ==='.format(
            counts['PASS'], counts['FAIL'], counts['SKIP'], len(self.items)))
        print('HASIL: ' + ('FAIL' if counts['FAIL'] else 'PASS'))


def module_dir(name: str) -> Path:
    return ADDONS / name


def source_files(module: str, suffixes: tuple[str, ...]) -> list[Path]:
    base = module_dir(module)
    if not base.is_dir():
        return []
    return sorted(
        p for p in base.rglob('*')
        if p.is_file() and p.suffix in suffixes and '__pycache__' not in p.parts
    )


def read_text(path: Path) -> str:
    return path.read_text(encoding='utf-8', errors='replace')


# ---------------------------------------------------------------- manifest

def check_manifests(results: Results) -> None:
    for module, expected in MODULES:
        name = f'MANIFEST-{module}'
        path = module_dir(module) / '__manifest__.py'
        if not path.is_file():
            results.skip(name, f'{rel(path)}')
            continue
        try:
            data = ast.literal_eval(read_text(path))
        except (SyntaxError, ValueError, OSError) as exc:
            results.fail(name, f'{rel(path)} tidak parseable: {exc}')
            continue
        if not isinstance(data, dict):
            results.fail(name, f'{rel(path)} bukan dict literal')
            continue
        version = data.get('version')
        if version != expected:
            results.fail(name, f'{rel(path)} versi {version!r}, diharapkan {expected!r}')
        else:
            results.ok(name, f'parseable, versi {version}')


# ------------------------------------------------------------ py / xml valid

def check_python_compile(results: Results) -> None:
    for module, _version in MODULES:
        name = f'COMPILE-PY-{module}'
        files = source_files(module, ('.py',))
        if not files:
            results.skip(name, f'tidak ada file .py di {module}')
            continue
        bad = []
        for path in files:
            try:
                compile(read_text(path), str(path), 'exec')
            except (SyntaxError, ValueError, OSError) as exc:
                bad.append(f'{rel(path)}: {exc}')
        if bad:
            results.fail(name, '; '.join(bad))
        else:
            results.ok(name, f'{len(files)} file .py berhasil di-compile')


def check_xml_parse(results: Results) -> None:
    for module, _version in MODULES:
        name = f'PARSE-XML-{module}'
        files = source_files(module, ('.xml',))
        if not files:
            results.skip(name, f'tidak ada file .xml di {module}')
            continue
        bad = []
        for path in files:
            try:
                ET.parse(path)
            except (ET.ParseError, OSError) as exc:
                bad.append(f'{rel(path)}: {exc}')
        if bad:
            results.fail(name, '; '.join(bad))
        else:
            results.ok(name, f'{len(files)} file .xml berhasil di-parse')


# ---------------------------------------------------------- identifier XP

def strip_js_comments(text: str) -> str:
    """Hapus komentar JS/CJS tanpa mengubah isi string literal."""
    out: list[str] = []
    i = 0
    state = 'code'
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ''
        if state == 'code':
            if ch == '/' and nxt == '/':
                state = 'line'
                out.append(' ')
                i += 2
                continue
            if ch == '/' and nxt == '*':
                state = 'block'
                out.append(' ')
                i += 2
                continue
            if ch in ("'", '"', '`'):
                state = {'\'': 'single', '"': 'double', '`': 'template'}[ch]
            out.append(ch)
            i += 1
        elif state == 'line':
            if ch == '\n':
                state = 'code'
                out.append('\n')
            else:
                out.append(' ')
            i += 1
        elif state == 'block':
            if ch == '*' and nxt == '/':
                state = 'code'
                out.append(' ')
                i += 2
            else:
                out.append('\n' if ch == '\n' else ' ')
                i += 1
        else:
            out.append(ch)
            if ch == '\\' and i + 1 < len(text):
                out.append(text[i + 1])
                i += 2
                continue
            closes = {'single': "'", 'double': '"', 'template': '`'}
            if ch == closes[state]:
                state = 'code'
            i += 1
    return ''.join(out)


def banned_in_python(path: Path, allow_wire_xp: bool = False) -> list[str]:
    """Temukan identifier terlarang via AST, bukan lewat prosa komentar.

    ``allow_wire_xp`` hanya untuk bridge: kunci JSON ``xp`` adalah kontrak
    payload lama dan wajib tetap bisa dibaca.
    """
    tree = ast.parse(read_text(path), filename=str(path))
    hits: list[str] = []

    def record(node: ast.AST, value: str) -> None:
        hits.append(f'{rel(path)}:{getattr(node, "lineno", 1)}: {value}')

    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in BANNED_FIELDS:
            record(node, node.id)
        elif isinstance(node, ast.Attribute) and node.attr in BANNED_FIELDS:
            record(node, node.attr)
        elif isinstance(node, ast.arg) and node.arg in BANNED_FIELDS:
            record(node, node.arg)
        elif isinstance(node, ast.keyword) and node.arg in BANNED_FIELDS:
            record(node, node.arg)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) \
                and node.name in BANNED_FIELDS:
            record(node, node.name)
        elif isinstance(node, ast.Dict):
            for key in node.keys:
                if (isinstance(key, ast.Constant) and key.value in BANNED_FIELDS
                        and not (allow_wire_xp and key.value == 'xp')):
                    record(key, str(key.value))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr in ('get', 'pop', 'setdefault'):
            for arg in node.args:
                if (isinstance(arg, ast.Constant) and arg.value in BANNED_FIELDS
                        and not (allow_wire_xp and arg.value == 'xp')):
                    record(arg, str(arg.value))
    return hits


def banned_in_xml(path: Path) -> list[str]:
    root = ET.parse(path).getroot()
    hits: list[str] = []
    for element in root.iter():
        if element.tag in BANNED_FIELDS:
            hits.append(f'{rel(path)}:tag: {element.tag}')
        for key, value in element.attrib.items():
            if key in BANNED_FIELDS:
                hits.append(f'{rel(path)}:attr {key}')
            if value in BANNED_FIELDS:
                hits.append(f'{rel(path)}:attr nilai {value}')
    return hits


def banned_in_js(path: Path) -> list[str]:
    text = strip_js_comments(read_text(path))
    pattern = re.compile(r'\b(?:' + '|'.join(sorted(BANNED_FIELDS)) + r')\b')
    return [f'{rel(path)}:{text.count(chr(10), 0, m.start()) + 1}: {m.group(0)}'
            for m in pattern.finditer(text)]


def check_no_local_xp(results: Results) -> None:
    for module, _version in MODULES:
        name = f'NO-LOCAL-XP-{module}'
        files = source_files(module, ('.py', '.xml', '.js', '.cjs'))
        if not files:
            results.skip(name, f'tidak ada source di {module}')
            continue
        hits: list[str] = []
        unreadable: list[str] = []
        for path in files:
            try:
                if path.suffix == '.py':
                    hits.extend(banned_in_python(
                        path, allow_wire_xp=(module == 'semut_academy_bridge')))
                elif path.suffix == '.xml':
                    hits.extend(banned_in_xml(path))
                else:
                    hits.extend(banned_in_js(path))
            except SyntaxError:
                # COMPILE-PY sudah melaporkan file ini; jangan duplikasi FAIL.
                continue
            except ET.ParseError:
                # PARSE-XML sudah melaporkan file ini; jangan duplikasi FAIL.
                continue
            except (OSError, ValueError) as exc:
                unreadable.append(f'{rel(path)}: gagal dibaca: {exc}')
        hits.extend(unreadable)
        if hits:
            results.fail(name, '; '.join(sorted(set(hits))))
        else:
            results.ok(name, f'{len(files)} file tanpa identifier XP lokal')


# ---------------------------------------------------------- answer key ACL

def string_values(node: ast.AST | None) -> list[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return [e.value for e in node.elts
                if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    return []


def check_answer_key_groups(results: Results) -> None:
    name = 'ANSWER-KEY-GROUPS'
    files = source_files('akademi_core', ('.py', '.xml')) \
        + source_files('semut_academy_bridge', ('.py', '.xml'))
    if not files:
        results.skip(name, 'tidak ada source .py/.xml di kedua modul')
        return

    declarations: list[tuple[str, str, set[str]]] = []
    for path in files:
        if path.suffix == '.py':
            try:
                tree = ast.parse(read_text(path), filename=str(path))
            except (SyntaxError, OSError):
                continue
            for node in ast.walk(tree):
                targets = []
                if isinstance(node, ast.Assign):
                    targets = node.targets
                elif isinstance(node, ast.AnnAssign):
                    targets = [node.target]
                if not isinstance(getattr(node, 'value', None), ast.Call):
                    continue
                if not any(isinstance(t, ast.Name) and t.id == 'answer_key_json'
                           for t in targets):
                    continue
                groups = None
                for keyword in node.value.keywords:
                    if keyword.arg in ('groups', 'group'):
                        groups = [g.strip() for value in string_values(keyword.value)
                                  for g in value.replace(',', ' ').split() if g.strip()]
                declarations.append((
                    f'{rel(path)}:{getattr(node, "lineno", 1)}',
                    ','.join(groups or []),
                    set(groups or []),
                ))
        else:
            try:
                root = ET.parse(path).getroot()
            except (ET.ParseError, OSError):
                continue
            for element in root.iter():
                if element.attrib.get('name') != 'answer_key_json':
                    continue
                if 'groups' not in element.attrib:
                    continue
                groups = [g.strip() for g in element.attrib['groups'].replace(',', ' ').split()]
                declarations.append((rel(path), element.attrib['groups'], set(groups)))

    if not declarations:
        results.fail(name, 'belum ada deklarasi answer_key_json bertanda groups= pada source yang ada')
        return
    bad = [f'{where}: groups={raw or "(kosong)"}'
           for where, raw, groups in declarations if not (groups & ALLOWED_GROUPS)]
    if bad:
        results.fail(name, 'groups tidak memuat group diizinkan - ' + '; '.join(bad))
    else:
        results.ok(name, f'{len(declarations)} deklarasi memuat group diizinkan')


# ------------------------------------------------------------- publish ICP

def check_publish_flag(results: Results) -> None:
    name = 'PUBLISH-ICP-FALSE'
    data_files = sorted((module_dir('akademi_core') / 'data').rglob('*.xml')) \
        if (module_dir('akademi_core') / 'data').is_dir() else []
    if not data_files:
        results.skip(name, 'belum ada akademi_core/data/*.xml')
        return
    found = False
    problems: list[str] = []
    for path in data_files:
        try:
            root = ET.parse(path).getroot()
        except (ET.ParseError, OSError) as exc:
            problems.append(f'{rel(path)}: {exc}')
            continue
        for record in root.iter('record'):
            if record.attrib.get('model') != 'ir.config_parameter':
                continue
            values = {f.attrib.get('name'): (f.text or '').strip()
                      for f in record.findall('field')}
            if values.get('key') != PUBLISH_KEY:
                continue
            found = True
            value = values.get('value')
            if value is None or value.strip().lower() != 'false':
                problems.append(f'{rel(path)}: {PUBLISH_KEY} value={value!r}, diharapkan False')
    if problems:
        results.fail(name, '; '.join(problems))
    elif not found:
        results.fail(name, f'record {PUBLISH_KEY} belum ada di data XML yang tersedia')
    else:
        results.ok(name, f'{PUBLISH_KEY} default False di data XML')


# --------------------------------------------------------------- cors '*'

def check_no_wildcard_cors(results: Results) -> None:
    name = 'NO-WILDCARD-CORS'
    files = source_files('semut_academy_bridge', ('.py', '.js', '.cjs'))
    if not files:
        results.skip(name, 'tidak ada source bridge')
        return
    bad: list[str] = []
    for path in files:
        text = read_text(path)
        if path.suffix == '.py':
            try:
                tree = ast.parse(text, filename=str(path))
            except (SyntaxError, OSError) as exc:
                bad.append(f'{rel(path)}: {exc}')
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                for keyword in node.keywords:
                    if keyword.arg == 'cors' and isinstance(keyword.value, ast.Constant) \
                            and keyword.value.value == '*':
                        bad.append(f'{rel(path)}:{node.lineno}: cors="*"')
        for match in CORS_WILDCARD_RE.finditer(text):
            bad.append(f'{rel(path)}:{text.count(chr(10), 0, match.start()) + 1}: cors="*"')
    if bad:
        results.fail(name, '; '.join(sorted(set(bad))))
    else:
        results.ok(name, f'{len(files)} file bridge tanpa cors="*"')


# ---------------------------------------------------------- angka kanonik

def check_canonical_numbers(results: Results) -> None:
    name = 'CANONICAL-NUMBERS'
    if not CONTENT_JSON.is_file():
        results.skip(name, f'{rel(CONTENT_JSON)}')
        return
    text = read_text(CONTENT_JSON)
    try:
        json.loads(text)
    except ValueError as exc:
        results.fail(name, f'{rel(CONTENT_JSON)} bukan JSON valid: {exc}')
        return
    missing = [label for label, patterns in CANONICAL_VALUES
               if not any(re.search(p, text, re.IGNORECASE) for p in patterns)]
    if missing:
        results.fail(name, f'{rel(CONTENT_JSON)} kehilangan: ' + ', '.join(missing))
    else:
        results.ok(name, f'{rel(CONTENT_JSON)} memuat 6 angka kanonik soal 17-20')


# -------------------------------------------------------------- CJK owned

def check_no_cjk(results: Results) -> None:
    name = 'OWNED-NO-CJK'
    bad: list[str] = []
    checked = 0
    for item in OWNED_FILES:
        path = ROOT / item
        if not path.is_file():
            continue
        checked += 1
        for number, line in enumerate(read_text(path).splitlines(), 1):
            if CJK_RE.search(line):
                bad.append(f'{item}:{number}')
    if bad:
        results.fail(name, 'karakter CJK di ' + ', '.join(bad))
    elif not checked:
        results.skip(name, 'belum ada file milik qa yang diperiksa')
    else:
        results.ok(name, f'{checked} file milik qa bebas CJK')


def main() -> int:
    print('=== gate statis akademi (offline) ===')
    print('root: ' + str(ROOT))
    results = Results()
    check_manifests(results)
    check_python_compile(results)
    check_xml_parse(results)
    check_no_local_xp(results)
    check_answer_key_groups(results)
    check_publish_flag(results)
    check_no_wildcard_cors(results)
    check_canonical_numbers(results)
    check_no_cjk(results)
    results.summary()
    return 1 if results.failed else 0


if __name__ == '__main__':
    sys.exit(main())
