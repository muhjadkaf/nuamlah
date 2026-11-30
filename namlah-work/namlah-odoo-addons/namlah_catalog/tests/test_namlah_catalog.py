import uuid

from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestNamlahCatalog(TransactionCase):

    def _make_koloni(self, code, name):
        return self.env['res.partner'].create({
            'name': name,
            'x_namlah_koloni_code': code,
            'x_namlah_partner_kind': 'koloni',
            'x_namlah_is_koloni': True,
        })

    def _make_ratu_user(self, code):
        ratu = self.env['res.partner'].create({
            'name': f'Ratu {code}',
            'x_namlah_koloni_code': code,
            'x_namlah_partner_kind': 'ratu',
        })
        group_ratu = self.env.ref('namlah_security.group_namlah_ratu')
        user = self.env['res.users'].create({
            'name': f'Ratu {code}',
            'login': f'ratu.{code}.{uuid.uuid4().hex[:8]}@namlah.local',
            'partner_id': ratu.id,
            'group_ids': [(6, 0, [group_ratu.id])],
        })
        return user

    def setUp(self):
        # Kode unik per test: _namlah_find_kurator_users() membatasi hasil ke 5
        # user pertama per kode. Kode statis membuat user Ratu dari test lain
        # mengisi kuota tersebut dan assignee test ini tidak pernah masuk.
        self.code = 'koloni_test_a_' + uuid.uuid4().hex[:8]
        self.code_b = self.code + '_b'
        self.koloni = self._make_koloni(self.code, 'Koloni Test A')
        self.ratu = self._make_ratu_user(self.code)

    def test_submission_creates_kurasi_task_and_project(self):
        sub = self.env['x_namlah.product.submission'].create({
            'x_name': 'Keripik Uji',
            'x_kind': 'koloni',
            'x_koloni_code': self.code,
            'x_price': 12000,
        })
        self.assertTrue(sub.x_task_id, 'Task kurasi tidak dibuat')
        task = sub.x_task_id
        self.assertTrue(task.project_id.x_namlah_is_kurasi)
        self.assertEqual(task.project_id.x_namlah_koloni_code, self.code)
        self.assertEqual(task.stage_id.name, 'Diusulkan')
        self.assertIn(self.ratu, task.user_ids)
        self.assertEqual(sub.x_status, 'pending')

    def test_terbitkan_master_creates_product(self):
        sub = self.env['x_namlah.product.submission'].create({
            'x_name': 'Kopi Uji',
            'x_kind': 'umkm',
            'x_koloni_code': self.code,
            'x_price': 15000,
            'x_sku': 'TEST-KOPI-1',
        })
        task = sub.x_task_id
        task.action_terbitkan_master()
        sub.invalidate_recordset()
        self.assertEqual(sub.x_status, 'published')
        self.assertTrue(sub.x_product_id)
        self.assertEqual(sub.x_product_id.default_code, 'TEST-KOPI-1')
        self.assertEqual(sub.x_product_id.list_price, 15000)
        self.assertEqual(task.stage_id.name, 'Terbit')

    def test_terbitkan_reuses_linked_product(self):
        product = self.env['product.product'].create({'name': 'Produk Lama', 'list_price': 5000})
        sub = self.env['x_namlah.product.submission'].create({
            'x_name': 'Produk Lama Edit',
            'x_kind': 'koloni',
            'x_koloni_code': self.code,
            'x_price': 9999,
        })
        sub.write({'x_product_id': product.id})
        sub.x_task_id.action_terbitkan_master()
        self.assertEqual(sub.x_product_id, product)
        self.assertEqual(product.list_price, 9999)

    def test_tolak_submission_sets_rejected(self):
        sub = self.env['x_namlah.product.submission'].create({
            'x_name': 'Jelek Uji',
            'x_kind': 'survey',
            'x_koloni_code': self.code,
        })
        sub.write({'x_rejection_reason': 'Bukan produk koloni'})
        sub.x_task_id.action_tolak_submission()
        sub.invalidate_recordset()
        self.assertEqual(sub.x_status, 'rejected')
        self.assertEqual(sub.x_task_id.stage_id.name, 'Ditolak')

    def test_stage_terbit_syncs_submission_and_creates_product(self):
        sub = self.env['x_namlah.product.submission'].create({
            'x_name': 'Keripik Stage',
            'x_kind': 'koloni',
            'x_koloni_code': self.code,
            'x_price': 17000,
            'x_sku': 'TEST-STAGE-1',
        })
        task = sub.x_task_id
        terbit = task.project_id._namlah_kurasi_stage('Terbit')
        task.stage_id = terbit
        sub.invalidate_recordset()
        self.assertEqual(sub.x_status, 'published')
        self.assertTrue(sub.x_product_id)
        self.assertEqual(sub.x_product_id.default_code, 'TEST-STAGE-1')

    def test_stage_ditolak_syncs_submission(self):
        sub = self.env['x_namlah.product.submission'].create({
            'x_name': 'Usulan Ditolak via Stage',
            'x_kind': 'survey',
            'x_koloni_code': self.code,
        })
        task = sub.x_task_id
        ditolak = task.project_id._namlah_kurasi_stage('Ditolak')
        task.stage_id = ditolak
        sub.invalidate_recordset()
        self.assertEqual(sub.x_status, 'rejected')

    def test_stage_kembali_ke_diusulkan_reopen_rejected(self):
        sub = self.env['x_namlah.product.submission'].create({
            'x_name': 'Usulan Dikembalikan',
            'x_kind': 'survey',
            'x_koloni_code': self.code,
        })
        task = sub.x_task_id
        task.stage_id = task.project_id._namlah_kurasi_stage('Ditolak')
        sub.invalidate_recordset()
        self.assertEqual(sub.x_status, 'rejected')
        task.stage_id = task.project_id._namlah_kurasi_stage('Diusulkan')
        sub.invalidate_recordset()
        self.assertEqual(sub.x_status, 'pending')
        self.assertFalse(sub.x_rejection_reason)

    def test_published_tidak_diundur_saat_stage_kembali(self):
        sub = self.env['x_namlah.product.submission'].create({
            'x_name': 'Produk Final',
            'x_kind': 'koloni',
            'x_koloni_code': self.code,
        })
        task = sub.x_task_id
        task.stage_id = task.project_id._namlah_kurasi_stage('Terbit')
        sub.invalidate_recordset()
        self.assertEqual(sub.x_status, 'published')
        task.stage_id = task.project_id._namlah_kurasi_stage('Diusulkan')
        sub.invalidate_recordset()
        self.assertEqual(sub.x_status, 'published')

    def test_separate_projects_per_koloni(self):
        self._make_koloni(self.code_b, 'Koloni Test B')
        sub_a = self.env['x_namlah.product.submission'].create({
            'x_name': 'A', 'x_kind': 'koloni', 'x_koloni_code': self.code,
        })
        sub_b = self.env['x_namlah.product.submission'].create({
            'x_name': 'B', 'x_kind': 'koloni', 'x_koloni_code': self.code_b,
        })
        self.assertNotEqual(sub_a.x_task_id.project_id, sub_b.x_task_id.project_id)

    def test_revoke_aliansi_both_directions(self):
        a = self.env['x_namlah.koloni.link'].create({
            'x_from_koloni_code': self.code, 'x_to_koloni_code': self.code_b,
            'x_status': 'approved',
        })
        b = self.env['x_namlah.koloni.link'].create({
            'x_from_koloni_code': self.code_b, 'x_to_koloni_code': self.code,
            'x_status': 'approved',
        })
        a.action_revoke_link()
        self.assertEqual(a.x_status, 'revoked')
        self.assertEqual(b.x_status, 'revoked')

    def test_consignment_locations_created_idempotently(self):
        partner = self.env['res.partner'].create({
            'name': 'Kontrakan Titipan Uji',
            'x_namlah_koloni_code': self.code,
            'x_namlah_partner_kind': 'umkm',
        })
        partner.action_create_consignment_locations()
        partner.action_create_consignment_locations()  # tidak boleh duplikat
        Location = self.env['stock.location']
        koloni_view = Location.search([('name', '=', f'Virtual — {self.code}')], limit=1)
        self.assertTrue(koloni_view)
        titip = Location.search([
            ('name', '=', 'Titipan — Kontrakan Titipan Uji'),
            ('location_id', '=', koloni_view.id),
        ])
        self.assertEqual(len(titip), 1)
        transit = Location.search([
            ('name', '=', f'Dalam Kurir — {self.code}'),
            ('usage', '=', 'transit'),
        ])
        self.assertEqual(len(transit), 1)

    def test_category_moderation_flow(self):
        categ = self.env['product.category'].create({
            'name': 'Kategori Usulan Uji',
            'x_namlah_status': 'pending',
            'x_namlah_koloni_code': self.code,
        })
        self.assertEqual(categ.x_namlah_status, 'pending')
        categ.action_approve_category()
        self.assertEqual(categ.x_namlah_status, 'approved')

    def test_jasa_templates_loaded(self):
        templates = self.env['product.template'].search([
            ('categ_id.name', '=', 'Jasa Koloni'),
            ('type', '=', 'service'),
        ])
        self.assertGreaterEqual(len(templates), 6)
