"""Regresi T18: step-up ≤5 menit untuk setup/enable/disable/activate 2FA."""
import time
from types import SimpleNamespace
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged

from ..controllers import authenticator


def _env(flag='1'):
    class Params:
        @staticmethod
        def sudo():
            return Params()

        @staticmethod
        def get_str(_key, default=''):
            return flag if flag is not None else default

    return {'ir.config_parameter': Params()}


@tagged('post_install', '-at_install')
class TestSecurityTotpStepup(TransactionCase):

    def _check(self, last, flag='1'):
        req = SimpleNamespace(session={
            'namlah_last_auth_at': last if last is None else time.time() - last,
        })
        with patch.object(authenticator, 'request', req):
            return authenticator._stepup_ok(_env(flag))

    def test_missing_reauth_is_rejected(self):
        self.assertFalse(self._check(None))

    def test_recent_reauth_is_allowed(self):
        self.assertTrue(self._check(10))

    def test_stale_reauth_is_rejected(self):
        self.assertFalse(self._check(authenticator.STEPUP_WINDOW + 1))

    def test_future_timestamp_is_rejected(self):
        with patch.object(authenticator.time, 'time', return_value=1000):
            req = SimpleNamespace(session={'namlah_last_auth_at': 2000})
            with patch.object(authenticator, 'request', req):
                self.assertFalse(authenticator._stepup_ok(_env()))

    def test_flag_off_is_break_glass(self):
        self.assertTrue(self._check(None, flag='false'))
