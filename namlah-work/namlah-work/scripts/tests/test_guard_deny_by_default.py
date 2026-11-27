#!/usr/bin/env python3
"""Selftest guard deny-by-default (stdlib unittest).

Tujuan utama: membuktikan guard TIDAK vacuous. Fixture dengan route /api/...
tanpa peran harus menghasilkan pelanggaran; mode --enforce harus gagal;
direktori tanpa route juga harus gagal; fixture baik tetap lolos.

Fixtures dibaca dari scripts/tests/fixtures/. Guard disalin ke direktori
temporary bersama fixture agar CLI bisa dijalankan terhadap fixture tanpa
menulis apa pun di luar temp dir / ownership Agen B.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parents[1]
SCRIPTS_DIR = REPO_ROOT / 'scripts'
GUARD_PATH = SCRIPTS_DIR / 'check_deny_by_default.py'
FIXTURES_DIR = TESTS_DIR / 'fixtures'


def _load_guard():
    spec = importlib.util.spec_from_file_location('nml_guard_under_test', GUARD_PATH)
    if spec is None or spec.loader is None:
        raise AssertionError(f'tidak dapat memuat guard: {GUARD_PATH}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module, 'scan', None)):
        raise AssertionError('check_deny_by_default.py harus mengekspos scan(path) -> list[str]')
    return module


class GuardDenyByDefaultTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.guard = _load_guard()

    @staticmethod
    def _output(proc):
        return f'{proc.stdout}\n{proc.stderr}'

    def _env(self):
        env = os.environ.copy()
        entries = [str(SCRIPTS_DIR)]
        if env.get('PYTHONPATH'):
            entries.append(env['PYTHONPATH'])
        env['PYTHONPATH'] = os.pathsep.join(entries)
        return env

    def _run_cli(self, root, *args):
        """Jalankan salinan guard dengan root sumber = root (bukan repo asli)."""
        script = root / 'scripts' / GUARD_PATH.name
        return subprocess.run(
            [sys.executable, str(script), *args],
            cwd=str(root), env=self._env(), capture_output=True, text=True,
        )

    def _fixture_root(self, fixture_names=(), use_empty_dir=False):
        tmp = tempfile.TemporaryDirectory(prefix='nml-guard-')
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / 'scripts').mkdir(parents=True)
        shutil.copy2(GUARD_PATH, root / 'scripts' / GUARD_PATH.name)
        addons = root / 'namlah-odoo-addons'
        addons.mkdir()
        if use_empty_dir:
            shutil.rmtree(addons)
            shutil.copytree(FIXTURES_DIR / 'empty_dir', addons)
        for name in fixture_names:
            dst = addons / f'selftest_{Path(name).stem}' / 'controllers' / 'api.py'
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(FIXTURES_DIR / name, dst)
        return root

    def _assert_violation(self, violations, fixture_name, rule):
        self.assertTrue(violations, f'guard lolos vacuous untuk {fixture_name}')
        rendered = '\n'.join(str(v) for v in violations)
        self.assertIn(rule, rendered)
        self.assertIn(fixture_name, rendered)
        self.assertRegex(rendered, r':\d+:', 'pesan harus memuat nomor baris')

    def test_bad_api_no_role_scan_reports_violation(self):
        violations = self.guard.scan(str(FIXTURES_DIR / 'bad_api_no_role.py'))
        self._assert_violation(violations, 'bad_api_no_role.py', '/api/selftest/bad')

    def test_bad_api_plain_route_scan_reports_violation(self):
        violations = self.guard.scan(str(FIXTURES_DIR / 'bad_api_plain_route.py'))
        self._assert_violation(violations, 'bad_api_plain_route.py', '/api/selftest/bad3')

    def test_bad_api_public_without_justification_is_rejected(self):
        violations = self.guard.scan(
            str(FIXTURES_DIR / 'bad_api_public_no_justification.py'))
        self._assert_violation(
            violations, 'bad_api_public_no_justification.py', 'tanpa justification')

    def test_wildcard_cors_is_rejected_even_outside_api_prefix(self):
        violations = self.guard.scan(
            str(FIXTURES_DIR / 'bad_non_api_wildcard_cors.py'))
        self._assert_violation(
            violations, 'bad_non_api_wildcard_cors.py', "cors='*'")

    def test_good_api_with_role_scan_is_clean(self):
        violations = self.guard.scan(str(FIXTURES_DIR / 'good_api_with_role.py'))
        self.assertEqual(list(violations), [], f'fixture baik ditolak: {violations}')

    def test_cli_warn_is_zero_but_enforce_fails_on_bad_fixture(self):
        root = self._fixture_root(['bad_api_no_role.py'])
        warned = self._run_cli(root)
        self.assertEqual(warned.returncode, 0, self._output(warned))
        self.assertIn('/api/selftest/bad', self._output(warned), 'mode warn tetap harus melaporkan pelanggaran')

        enforced = self._run_cli(root, '--enforce')
        self.assertEqual(enforced.returncode, 1, self._output(enforced))
        output = self._output(enforced)
        self.assertIn('/api/selftest/bad', output)
        self.assertRegex(output, r'api\.py:\d+:')

    def test_cli_enforce_passes_good_fixture(self):
        root = self._fixture_root(['good_api_with_role.py'])
        enforced = self._run_cli(root, '--enforce')
        self.assertEqual(enforced.returncode, 0, self._output(enforced))

    def test_cli_fails_on_empty_directory(self):
        root = self._fixture_root(use_empty_dir=True)
        proc = self._run_cli(root)
        self.assertEqual(proc.returncode, 1, self._output(proc))

    def test_cli_on_repo_source_is_warn_only(self):
        proc = subprocess.run(
            [sys.executable, str(GUARD_PATH)],
            cwd=str(REPO_ROOT), env=self._env(), capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, self._output(proc))


if __name__ == '__main__':
    unittest.main(verbosity=2)
