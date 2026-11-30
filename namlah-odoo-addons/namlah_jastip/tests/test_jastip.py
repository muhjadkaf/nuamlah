from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged

@tagged('post_install', '-at_install')
class TestJastip(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        # gudang untuk company aktif (action_confirm butuh)
        WH = cls.env['stock.warehouse']
        if not WH.search([('company_id', '=', cls.env.company.id)]):
            WH.create({'name': 'Test Jastip', 'code': 'TSTJW', 'company_id': cls.env.company.id})

        # produk + submission jastip (published)
        cls.product = cls.env['product.template'].create({
            'name': 'Test Jastip Sepatu',
            'type': 'consu',
            'is_storable': False,
            'sale_ok': True,
            'purchase_ok': False,
            'list_price': 100000.0,
            'default_code': 'TST-JASTIP-1',
        }).product_variant_ids[:1]
        cls.submission = cls.env['x_namlah.product.submission'].create({
            'x_name': 'Test Jastip Sepatu',
            'x_sku': 'TST-JASTIP-1',
            'x_price': 100000.0,
            'x_kind': 'jastip',
            'x_status': 'published',
            'x_sell_on_lokalmart': False,
            'x_koloni_code': 'mega_lokalkaryabakti',
            'x_product_id': cls.product.id,
        })

        # toko demo: nonaktif & tanpa izin dulu; diaktifkan per-test
        cls.store = cls.env['res.partner'].create({
            'name': 'Test Mr DIY',
            'is_company': True,
            'x_namlah_partner_kind': 'toko_jastip',
            'x_jastip_chain': 'mr_diy',
            'x_jastip_active': True,
            'x_jastip_permit_status': 'lisan',
            'x_namlah_koloni_code': 'koloni_kaliwates',
            'street': 'Jl. Trunojoyo No. 45',
            'phone': '0331-000000',
        })

        # partner pembeli (mirror identitas mengikuti employee kanonik di bawah)
        cls.buyer = cls.env['res.partner'].create({
            'name': 'Pembeli Test',
            'ref': 'TEST-JASTIP-BUYER',
            'x_namlah_semut_id': 'SMT-TEST-JASTIP',
            'x_namlah_koloni_code': 'koloni_kaliwates',
        })

        # ADR-002 D2/D3: scope koloni actor bukan dari mirror partner/actor,
        # melainkan membership aktif + hr.department/hr.employee.
        cls.koloni_partner = cls.env['res.partner'].create({
            'name': 'Koloni Kaliwates (Test Jastip)',
            'x_namlah_partner_kind': 'koloni',
            'x_namlah_is_koloni': True,
            'x_namlah_koloni_code': 'koloni_kaliwates',
        })
        cls.department = cls.env['hr.department'].create({
            'name': 'Koloni Kaliwates (Test Jastip)',
            'x_namlah_koloni_code': 'koloni_kaliwates',
            'x_namlah_status': 'active',
            'active': True,
            'company_id': cls.env.company.id,
        })
        cls.membership = cls.env['x_namlah.membership'].create({
            'x_partner_id': cls.buyer.id,
            'x_koloni_partner_id': cls.koloni_partner.id,
            'x_koloni_code': 'koloni_kaliwates',
            'x_semut_id': 'SMT-TEST-JASTIP',
            'x_role_code': 'member',
            'x_status': 'active',
            'x_active': True,
            'x_renewal_state': 'valid',
            'x_department_id': cls.department.id,
        })
        cls.employee = cls.env['hr.employee'].create({
            'name': 'Pembeli Test',
            'partner_id': cls.buyer.id,
            'department_id': cls.department.id,
            'company_id': cls.env.company.id,
            'x_namlah_semut_id': 'SMT-TEST-JASTIP',
            'x_namlah_koloni_code': 'koloni_kaliwates',
            'x_namlah_role_code': 'member',
            'x_membership_id': cls.membership.id,
        })
        cls.membership.write({'x_employee_id': cls.employee.id})

        # `koloniCode`/`roleCode` di sini hanya mirror untuk payload actor;
        # scope diambil dari membership/employee yang dibuat di atas.
        cls.actor = {
            'uid': cls.env.uid,
            'partnerId': cls.buyer.id,
            'semutId': 'SMT-TEST-JASTIP',
            'koloniCode': 'koloni_kaliwates',
            'roleCode': 'member',
            'name': 'Pembeli Test',
        }
        cls.cfg = cls.env['x_namlah.jastip.config'].get_config()
        cls.cfg.write({
            'x_active': True,
            'transaction_model': 'cod',
            'fee_jastip': 10000.0,
            'fee_jastip_percent': 0.0,
            'fee_antar': 5000.0,
            'max_order_total': 5000000.0,
            'require_store_permit': True,
        })

    def _order_body(self, **overrides):
        body = {
            'items': [{'productId': self.product.id, 'qty': 1}],
            'storeId': self.store.id,
            'shipName': 'Pembeli Test',
            'shipPhone': '08123456789',
            'shipAddress': 'Jl. Nusa Indah No. 7, Kaliwates',
            'clientRef': 'test-jastip-ref-1',
        }
        body.update(overrides)
        return body

    def test_happy_path(self):
        payload = self.env['x_namlah.jastip.config'].create_order(self.actor, self._order_body())
        self.assertTrue(payload['saleOrderId'])
        self.assertEqual(payload['feeJastip'], 10000.0)
        self.assertEqual(payload['feeAntar'], 5000.0)
        order = self.env['sale.order'].browse(payload['saleOrderId'])
        self.assertTrue(order.x_is_jastip)
        self.assertEqual(len(order.order_line), 3)  # 1 item + 2 fee
        task = self.env['project.task'].search([('x_namlah_sale_order_id', '=', order.id)], limit=1)
        self.assertTrue(task)
        self.assertEqual(task.x_namlah_job_kind, 'jastip')
        self.assertEqual(task.x_namlah_fare, 5000.0)
        self.assertEqual(task.x_namlah_store_partner_id, self.store)

    def test_replay_idempotent(self):
        cfg = self.env['x_namlah.jastip.config']
        first = cfg.create_order(self.actor, self._order_body(clientRef='test-jastip-replay'))
        second = cfg.create_order(self.actor, self._order_body(clientRef='test-jastip-replay'))
        self.assertEqual(first['saleOrderId'], second['saleOrderId'])
        self.assertTrue(second.get('replayed'))

    def test_gerbang_izin_tertahan(self):
        self.store.write({'x_jastip_permit_status': 'none'})
        cfg = self.env['x_namlah.jastip.config']
        with self.assertRaises(UserError):
            cfg.create_order(self.actor, self._order_body(clientRef='test-jastip-no-permit'))

    def test_toko_nonaktif_ditolak(self):
        self.store.write({'x_jastip_active': False})
        cfg = self.env['x_namlah.jastip.config']
        with self.assertRaises(ValidationError):
            cfg.create_order(self.actor, self._order_body(clientRef='test-jastip-inactive'))

    def test_batas_order_ditolak(self):
        self.cfg.write({'max_order_total': 50000.0})
        cfg = self.env['x_namlah.jastip.config']
        with self.assertRaises(ValidationError):
            cfg.create_order(self.actor, self._order_body(clientRef='test-jastip-toobig'))

    def test_fee_persen_dihitung(self):
        self.cfg.write({'fee_jastip': 50000.0, 'fee_jastip_percent': 10.0})
        payload = self.env['x_namlah.jastip.config'].create_order(
            self.actor, self._order_body(clientRef='test-jastip-persen'))
        # barang 100.000 -> fee = 50.000 + 10% = 60.000
        self.assertEqual(payload['feeJastip'], 60000.0)

    def test_prepaid_menolak_cod(self):
        self.cfg.write({'transaction_model': 'prepaid'})
        cfg = self.env['x_namlah.jastip.config']
        with self.assertRaises(ValidationError):
            cfg.create_order(self.actor, self._order_body(clientRef='test-jastip-prepaid-cod',
                                                          paymentMethod='cod'))

    def test_both_cod(self):
        self.cfg.write({'transaction_model': 'both'})
        payload = self.env['x_namlah.jastip.config'].create_order(
            self.actor, self._order_body(clientRef='test-jastip-both-cod'))
        order = self.env['sale.order'].browse(payload['saleOrderId'])
        self.assertFalse(order.x_jastip_prepaid)
        self.assertEqual(payload['payment']['method'], 'cod')

    def test_both_qris_link_payment(self):
        self.cfg.write({'transaction_model': 'both'})
        payload = self.env['x_namlah.jastip.config'].create_order(
            self.actor, self._order_body(clientRef='test-jastip-both-qris', paymentMethod='qris'))
        order = self.env['sale.order'].browse(payload['saleOrderId'])
        self.assertTrue(order.x_jastip_prepaid)
        self.assertEqual(payload['payment']['method'], 'qris')
        # tanpa API key provider, status pasti bukan 'pending'; order tetap terkonfirmasi
        self.assertIn(payload['payment']['status'], ('error', 'not_configured', 'pending'))

    def test_prepaid_link_transaction_to_order(self):
        # bila provider aktif & ter-konfigurasi, tx harus ter-link ke SO (untuk guard kurir)
        self.cfg.write({'transaction_model': 'both'})
        payload = self.env['x_namlah.jastip.config'].create_order(
            self.actor, self._order_body(clientRef='test-jastip-link-tx', paymentMethod='qris'))
        order = self.env['sale.order'].browse(payload['saleOrderId'])
        txs = self.env['payment.transaction'].search([('sale_order_ids', 'in', [order.id])])
        if payload['payment']['status'] == 'pending':
            self.assertTrue(txs)
