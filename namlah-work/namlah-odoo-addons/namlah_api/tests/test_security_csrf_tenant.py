"""Regresi: Origin/Referer guard, header klien, dan flag migrasi tenant."""
from types import SimpleNamespace
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged

from ..controllers import _decorators, helpers


@tagged('post_install', '-at_install')
class TestSecurityOrigin(TransactionCase):

    @staticmethod
    def _fake_request(headers=None, host='https://namlah.lokal.or.id'):
        http_request = SimpleNamespace(headers=headers or {}, host_url=host + '/')
        return SimpleNamespace(httprequest=http_request, env={})

    def test_foreign_origin_is_rejected(self):
        req = self._fake_request({'Origin': 'https://evil.example'})
        with patch.object(helpers, 'request', req):
            self.assertFalse(helpers.origin_allowed(req))

    def test_allowlisted_and_same_origin_are_accepted(self):
        class Params:
            @staticmethod
            def sudo():
                return Params()

            @staticmethod
            def get_str(_key, default=''):
                return 'https://miniapp.example'

        req = self._fake_request(
            {'Origin': 'https://miniapp.example'}, host='https://namlah.lokal.or.id')
        req.env = {'ir.config_parameter': SimpleNamespace(sudo=Params.sudo)}
        with patch.object(helpers, 'request', req):
            self.assertTrue(helpers.origin_allowed(req))
        req2 = self._fake_request(
            {'Referer': 'https://namlah.lokal.or.id/app/'})
        with patch.object(helpers, 'request', req2):
            self.assertTrue(helpers.origin_allowed(req2))

    def test_missing_headers_are_allowed_for_native_clients(self):
        req = self._fake_request({})
        with patch.object(helpers, 'request', req):
            self.assertTrue(helpers.origin_allowed(req))

    def test_csrf_guard_only_touches_mutations(self):
        with patch.object(_decorators, 'json_error', side_effect=lambda *a, **kw: 'BLOCK'), \
                patch.object(_decorators, '_flag', return_value=True), \
                patch.object(_decorators, 'origin_allowed', return_value=False):
            self.assertEqual(_decorators._csrf_guard(['GET']), None)
            self.assertEqual(_decorators._csrf_guard(['POST']), 'BLOCK')
            self.assertEqual(_decorators._csrf_guard(['DELETE']), 'BLOCK')

    def test_csrf_guard_respects_flag_off_and_client_header(self):
        with patch.object(_decorators, 'json_error', side_effect=lambda *a, **kw: 'BLOCK'), \
                patch.object(_decorators, '_flag', side_effect=[False, False]), \
                patch.object(_decorators, 'origin_allowed', return_value=False):
            self.assertEqual(_decorators._csrf_guard(['POST']), None)
        with patch.object(_decorators, 'json_error', side_effect=lambda *a, **kw: 'BLOCK'), \
                patch.object(_decorators, '_flag', side_effect=[False, True]), \
                patch.object(_decorators, '_header', return_value=''), \
                patch.object(_decorators, 'origin_allowed', return_value=True):
            self.assertEqual(_decorators._csrf_guard(['POST']), 'BLOCK')


@tagged('post_install', '-at_install')
class TestSecurityTenantFlags(TransactionCase):

    def test_service_env_default_keeps_system_env(self):
        actor = {'uid': 10, 'koloniCode': 'koloni_a'}
        with patch.object(helpers, 'get_actor', return_value=actor), \
                patch.object(helpers, '_security_flag', return_value=False), \
                patch.object(helpers, 'system_env', return_value='SYSTEM') as system, \
                patch.object(helpers, 'tenant_env', return_value='TENANT'):
            self.assertEqual(helpers.service_env(), 'SYSTEM')
            system.assert_called_once_with()

    def test_service_env_enforce_uses_tenant_env(self):
        actor = {'uid': 10, 'koloniCode': 'koloni_a'}
        with patch.object(helpers, 'get_actor', return_value=actor), \
                patch.object(helpers, '_security_flag',
                             side_effect=lambda name, default=False: name.endswith('enforce')), \
                patch.object(helpers, 'system_env', return_value='SYSTEM'), \
                patch.object(helpers, 'tenant_env', return_value='TENANT') as tenant:
            self.assertEqual(helpers.service_env(), 'TENANT')
            tenant.assert_called_once_with(actor)

    def test_service_env_shadow_does_not_change_behavior(self):
        actor = {'uid': 10, 'koloniCode': 'koloni_a'}
        helpers._SHADOW_REPORTED.clear()
        with patch.object(helpers, 'get_actor', return_value=actor), \
                patch.object(helpers, '_security_flag',
                             side_effect=lambda name, default=False: name.endswith('shadow')), \
                patch.object(helpers, 'system_env', return_value='SYSTEM'), \
                patch.object(helpers, 'tenant_env', return_value='TENANT'), \
                patch.object(helpers._logger, 'info') as log:
            self.assertEqual(helpers.service_env(), 'SYSTEM')
            self.assertTrue(log.called)
        helpers._SHADOW_REPORTED.clear()
