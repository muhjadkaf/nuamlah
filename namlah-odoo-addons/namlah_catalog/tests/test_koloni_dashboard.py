import uuid

from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestKoloniDashboard(TransactionCase):

    def _make_koloni(self, code, name):
        return self.env['res.partner'].create({
            'name': name,
            'x_namlah_koloni_code': code,
            'x_namlah_partner_kind': 'koloni',
            'x_namlah_is_koloni': True,
        })

    def _make_koloni_company(self, code):
        partner = self._make_koloni(code, f'Koloni {code}')
        company = self.env['res.company'].create({
            'name': f'Koloni {code}',
            'partner_id': partner.id,
        })
        return partner, company

    def _make_ratu_user(self, name, partner_code, company=None):
        partner = self.env['res.partner'].create({
            'name': name,
            'x_namlah_koloni_code': partner_code,
            'x_namlah_partner_kind': 'ratu',
        })
        # Reproduksi hak akses Ratu di produksi: user internal + project user +
        # product manager. group_namlah_ratu saja tidak menyiratkan group-group
        # ini pada DB yang tidak memasang namlah_web_backend.
        group_ids = [
            self.env.ref('base.group_user').id,
            self.env.ref('project.group_project_user').id,
            self.env.ref('product.group_product_manager').id,
            self.env.ref('namlah_security.group_namlah_ratu').id,
        ]
        vals = {
            'name': name,
            'login': f'ratu.{partner_code}.{uuid.uuid4().hex[:8]}@namlah.local',
            'partner_id': partner.id,
            'group_ids': [(6, 0, group_ids)],
        }
        if company:
            vals['company_ids'] = [(6, 0, [company.id])]
            # Odoo 20 _check_user_company: company_id harus salah satu company_ids.
            vals['company_id'] = company.id
        return self.env['res.users'].create(vals)

    def _make_plain_user(self):
        partner = self.env['res.partner'].create({'name': 'Plain User'})
        return self.env['res.users'].create({
            'name': 'Plain User',
            'login': f'plain.{uuid.uuid4().hex[:8]}@namlah.local',
            'partner_id': partner.id,
        })

    def setUp(self):
        # Nama company unik per transaksi: res.company.name punya constraint uniq,
        # dan fixture lama bentrok setelah transaksi uji sebelumnya di-abort.
        self.code_a = f'koloni_dash_a_{uuid.uuid4().hex[:8]}'
        self.code_b = f'koloni_dash_b_{uuid.uuid4().hex[:8]}'
        self.partner_a, self.company_a = self._make_koloni_company(self.code_a)
        self.partner_b, self.company_b = self._make_koloni_company(self.code_b)
        self.ratu_a = self._make_ratu_user('Ratu A', self.code_a, self.company_a)

    def _sub(self, code, name='Produk Uji', **kw):
        vals = {
            'x_name': name,
            'x_kind': 'koloni',
            'x_koloni_code': code,
            'x_price': 10000,
        }
        vals.update(kw)
        return self.env['x_namlah.product.submission'].create(vals)

    def test_get_data_scopes_to_own_koloni(self):
        self._sub(self.code_a, 'Produk A1')
        self._sub(self.code_a, 'Produk A2')
        self._sub(self.code_b, 'Produk B1')
        data = self.env['x_namlah.koloni.dashboard'].with_user(self.ratu_a).get_data()
        self.assertEqual(data['kpi']['pending'], 2)
        self.assertEqual(len(data['pendingItems']), 2)
        self.assertEqual(data['koloniName'], f'Koloni {self.code_a}')

    def test_ratu_cannot_touch_other_koloni(self):
        sub_b = self._sub(self.code_b, 'Produk B')
        dashboard = self.env['x_namlah.koloni.dashboard'].with_user(self.ratu_a)
        with self.assertRaises(AccessError):
            dashboard.action_publish(sub_b.id)
        with self.assertRaises(AccessError):
            dashboard.toggle_sell(sub_b.id)

    def test_publish_and_toggle_flow(self):
        sub = self._sub(self.code_a, 'Kopi Dash')
        dashboard = self.env['x_namlah.koloni.dashboard'].with_user(self.ratu_a)
        result = dashboard.action_publish(sub.id)
        self.assertTrue(result['ok'])
        sub.invalidate_recordset()
        self.assertEqual(sub.x_status, 'published')
        self.assertTrue(sub.x_product_id)
        data = dashboard.get_data()
        self.assertEqual(data['kpi']['pending'], 0)
        self.assertEqual(data['kpi']['published'], 1)
        self.assertEqual(data['kpi']['forSale'], 1)
        toggled = dashboard.toggle_sell(sub.id)
        self.assertFalse(toggled['sellOnLokalmart'])
        data = dashboard.get_data()
        self.assertEqual(data['kpi']['forSale'], 0)

    def test_reject_flow(self):
        sub = self._sub(self.code_a, 'Jelek Dash')
        dashboard = self.env['x_namlah.koloni.dashboard'].with_user(self.ratu_a)
        dashboard.action_reject(sub.id, 'Foto buram')
        sub.invalidate_recordset()
        self.assertEqual(sub.x_status, 'rejected')
        self.assertEqual(sub.x_rejection_reason, 'Foto buram')

    def test_plain_user_forbidden(self):
        plain = self._make_plain_user()
        with self.assertRaises(AccessError):
            self.env['x_namlah.koloni.dashboard'].with_user(plain).get_data()
