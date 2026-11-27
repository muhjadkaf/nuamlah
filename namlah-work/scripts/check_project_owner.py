#!/usr/bin/env python
"""CI guard Fase 4 ADR-001: domain `project.*` hanya dimiliki `namlah_project`.

Aturan: setiap `_inherit` yang memuat `'project.<model>'` di luar
`namlah_project` dianggap pelanggaran, KECUALI modul konsumen yang sudah
terdaftar di `ALLOWLIST` beserta alasannya.

Tujuannya bukan melarang semua ekstensi, melainkan mencegah penyebaran baru:
modul baru yang ingin menyentuh `project.*` harus sadar dan menambahkan dirinya
ke allowlist (satu baris + alasan), sehingga keputusannya terlihat di review.

Exit 0 kalau bersih; exit 1 dengan daftar pelanggaran.
"""
import ast
import glob
import os
import sys

OWNER_MODULE = 'namlah_project'

# Modul konsumen yang sah. Setiap entri WAJIB punya alasan singkat.
ALLOWLIST = {
    'namlah_catalog': 'field usulan produk + sinkronisasi stage task kurasi',
    'namlah_pinjam': 'field transaksi pinjam pada project/task',
    'namlah_accounting': 'field akuntansi (accrual/revenue) pada task',
    'namlah_api': 'mail.activity otomatis saat task dibuat/stage selesai',
    'namlah_web_backend': 'compute company_id project dari pemetaan koloni',
    'namlah_whatsapp': 'hook _namlah_on_mission_event (Fase 2)',
    'namlah_telegram': 'hook _namlah_on_mission_event (Fase 2)',
    'pandu_abi_prokercab': 'field dokumen PROKERCAB (modul terpisah)',
}


def scan(path):
    """Return (temuan, error). Temuan = list (lineno, model)."""
    with open(path, 'r', encoding='utf-8-sig', errors='ignore') as fh:
        content = fh.read()
    try:
        tree = ast.parse(content)
    except SyntaxError as exc:
        return [], [f'{path}:{exc.lineno or 1}: gagal parse syntax: {exc.msg}']

    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == '_inherit' for t in node.targets):
            continue
        values = node.value.elts if isinstance(node.value, (ast.List, ast.Tuple)) else [node.value]
        for value in values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                if value.value.startswith('project.'):
                    found.append((node.lineno, value.value))
    return found, []


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    addons = os.path.join(root, 'namlah-odoo-addons')
    pattern = os.path.join(addons, '*', 'models', '**', '*.py')
    files = sorted(glob.glob(pattern, recursive=True))
    if not files:
        print('tidak ada file models/*.py ditemukan; guard dilewati')
        return 0

    violations = []
    consumers = set()
    for path in files:
        rel = os.path.relpath(path, addons)
        module = rel.split(os.sep, 1)[0]
        inherits, errors = scan(path)
        violations.extend(errors)
        for lineno, model in inherits:
            if module == OWNER_MODULE:
                continue
            consumers.add(module)
            if module in ALLOWLIST:
                continue
            violations.append(
                f'{rel}:{lineno}: _inherit {model!r} di luar {OWNER_MODULE} '
                f'dan tidak ada di ALLOWLIST'
            )

    if violations:
        print('pelanggaran kepemilikan project.*:', file=sys.stderr)
        for violation in violations:
            print('  ', violation, file=sys.stderr)
        print(
            '\nSolusi: pindahkan schema/perilaku ke namlah_project, atau '
            'tambahkan modul ke ALLOWLIST di scripts/check_project_owner.py '
            'beserta alasannya.',
            file=sys.stderr,
        )
        return 1

    print(f'project-owner: OK (owner={OWNER_MODULE}, '
          f'{len(consumers)} konsumen terdaftar)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
