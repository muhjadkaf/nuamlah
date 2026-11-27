from odoo.tests import TransactionCase, tagged

from odoo.addons.namlah_whatsapp.services.whatsapp_client import normalize_wa_phone


@tagged('post_install', '-at_install')
class TestNamlahWhatsapp(TransactionCase):
    """Semua uji berjalan di mode dry-run bawaan (network tidak pernah dipanggil)."""

    def setUp(self):
        self.partner = self.env['res.partner'].create({
            'name': 'Buyer WA Test',
            'phone': '0812-3456-7890',
            'x_namlah_wa_opt_in': True,
        })
        self.product = self.env['product.product'].create({
            'name': 'Gula Pasir 1kg WA Test',
            'list_price': 15000,
        })
        self.order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'product_uom_qty': 2,
                'price_unit': 15000,
                'discount': 10.0,
            })],
        })

    def test_normalize_wa_phone(self):
        self.assertEqual(normalize_wa_phone('0812-3456-7890'), '6281234567890')
        self.assertEqual(normalize_wa_phone('+62 812 3456 7890'), '6281234567890')
        self.assertEqual(normalize_wa_phone('006281234567890'), '6281234567890')
        self.assertEqual(normalize_wa_phone('81234567890'), '6281234567890')
        self.assertEqual(normalize_wa_phone(''), '')

    def test_manual_button_logs_dry_run(self):
        self.order.action_send_whatsapp()
        log = self.env['x_namlah.whatsapp.message'].search([
            ('res_model', '=', 'sale.order'),
            ('res_id', '=', self.order.id),
        ], limit=1)
        self.assertTrue(log, 'Pesan WA tidak tercatat di log')
        self.assertEqual(log.state, 'skipped')
        self.assertEqual(log.error, 'dry_run')
        self.assertEqual(log.phone, '6281234567890')
        self.assertIn(self.order.name, log.body)
        self.assertIn('diskon 10%', log.body)

    def test_confirm_hook_notifies_customer(self):
        self.order.action_confirm()
        log = self.env['x_namlah.whatsapp.message'].search([
            ('res_model', '=', 'sale.order'),
            ('res_id', '=', self.order.id),
        ], limit=1)
        self.assertTrue(log, 'Konfirmasi pesanan tidak memicu log WA')
        self.assertEqual(log.error, 'dry_run')
        self.assertIn('dikonfirmasi', log.body)

    def test_skipped_when_partner_has_no_phone(self):
        self.partner.phone = False
        self.order.action_send_whatsapp()
        log = self.env['x_namlah.whatsapp.message'].search([
            ('res_model', '=', 'sale.order'),
            ('res_id', '=', self.order.id),
        ], limit=1)
        self.assertEqual(log.error, 'no_phone')

    def test_task_assignment_notifies_assignee(self):
        user = self.env['res.users'].create({
            'name': 'Semut WA Test',
            'login': 'semut_wa_test@namlah.local',
            'group_ids': [(6, 0, [self.env.ref('base.group_user').id])],
        })
        user.partner_id.write({'phone': '081298765432', 'x_namlah_wa_opt_in': True})
        project = self.env['project.project'].create({'name': 'WA Test Koloni'})
        task = self.env['project.task'].create({
            'name': 'Cek stok gula WA',
            'project_id': project.id,
            # write() hanya memicu misi.diambil untuk task berkode koloni.
            'x_namlah_koloni_code': 'koloni_wa_selftest',
        })
        task.write({'user_ids': [(6, 0, [user.id])]})
        log = self.env['x_namlah.whatsapp.message'].search([
            ('res_model', '=', 'project.task'),
            ('res_id', '=', task.id),
        ], limit=1)
        self.assertTrue(log, 'Penugasan task tidak memicu log WA')
        self.assertEqual(log.error, 'dry_run')
        self.assertEqual(log.phone, '6281298765432')
