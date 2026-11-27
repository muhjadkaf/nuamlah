from odoo.tests import TransactionCase, tagged

from odoo.addons.namlah_telegram.services.telegram_sender import send_pin_telegram


@tagged('post_install', '-at_install')
class TestNamlahTelegram(TransactionCase):
    """Semua uji berjalan di mode dry-run bawaan (network tidak pernah dipanggil)."""

    def setUp(self):
        # Paksa dry-run untuk pengujian: tidak pernah memanggil jaringan.
        # Odoo 20: ir.config_parameter memakai set_str/get_str (set_param dihapus).
        self.env['ir.config_parameter'].sudo().set_str('namlah_telegram.dry_run', 'True')
        self.partner = self.env['res.partner'].create({
            'name': 'Buyer TG Test',
            'phone': '0812-3456-7890',
            'x_namlah_telegram_chat_id': '123456789',
        })
        self.product = self.env['product.product'].create({
            'name': 'Kopi Gula Batu 250g TG Test',
            'list_price': 20000,
        })
        self.order = self.env['sale.order'].create({
            'partner_id': self.partner.id,
            'order_line': [(0, 0, {
                'product_id': self.product.id,
                'product_uom_qty': 3,
                'price_unit': 20000,
                'discount': 10.0,
            })],
        })

    def test_manual_button_logs_dry_run(self):
        self.order.action_send_telegram()
        log = self.env['x_namlah.telegram.message'].search([
            ('res_model', '=', 'sale.order'),
            ('res_id', '=', self.order.id),
        ], limit=1)
        self.assertTrue(log, 'Pesan Telegram tidak tercatat di log')
        self.assertEqual(log.state, 'skipped')
        self.assertEqual(log.error, 'dry_run')
        self.assertEqual(log.chat_id, '123456789')
        self.assertEqual(log.purpose, 'notification')
        self.assertIn(self.order.name, log.body)
        self.assertIn('diskon 10%', log.body)

    def test_confirm_hook_notifies_customer(self):
        self.order.action_confirm()
        log = self.env['x_namlah.telegram.message'].search([
            ('res_model', '=', 'sale.order'),
            ('res_id', '=', self.order.id),
        ], limit=1)
        self.assertTrue(log, 'Konfirmasi pesanan tidak memicu log Telegram')
        self.assertEqual(log.error, 'dry_run')
        self.assertIn('dikonfirmasi', log.body)

    def test_skipped_when_partner_has_no_chat_id(self):
        self.partner.x_namlah_telegram_chat_id = False
        self.order.action_send_telegram()
        log = self.env['x_namlah.telegram.message'].search([
            ('res_model', '=', 'sale.order'),
            ('res_id', '=', self.order.id),
        ], limit=1)
        self.assertEqual(log.error, 'belum_terhubung')

    def test_task_assignment_notifies_assignee(self):
        user = self.env['res.users'].create({
            'name': 'Semut TG Test',
            'login': 'semut_tg_test@namlah.local',
            'group_ids': [(6, 0, [self.env.ref('base.group_user').id])],
        })
        user.partner_id.write({'x_namlah_telegram_chat_id': '987654321'})
        project = self.env['project.project'].create({'name': 'TG Test Koloni'})
        task = self.env['project.task'].create({
            'name': 'Cek stok kopi TG',
            'project_id': project.id,
            # write() hanya memicu misi.diambil untuk task berkode koloni.
            'x_namlah_koloni_code': 'koloni_tg_selftest',
        })
        task.write({'user_ids': [(6, 0, [user.id])]})
        log = self.env['x_namlah.telegram.message'].search([
            ('res_model', '=', 'project.task'),
            ('res_id', '=', task.id),
        ], limit=1)
        self.assertTrue(log, 'Penugasan task tidak memicu log Telegram')
        self.assertEqual(log.error, 'dry_run')
        self.assertEqual(log.chat_id, '987654321')
        self.assertIn(task.name, log.body)

    def test_send_pin_telegram_without_link_returns_false_and_logs(self):
        self.partner.x_namlah_telegram_chat_id = False
        ok, info = send_pin_telegram(self.env, self.partner, '123456')
        self.assertFalse(ok)
        self.assertEqual(info, 'Telegram belum terhubung')
        log = self.env['x_namlah.telegram.message'].search([
            ('purpose', '=', 'otp'),
            ('partner_id', '=', self.partner.id),
        ], limit=1)
        self.assertTrue(log, 'Pengiriman PIN tanpa link tidak masuk log OTP')
        self.assertEqual(log.state, 'skipped')
        self.assertEqual(log.error, 'belum_terhubung')
        self.assertNotIn('123456', log.body, 'Isi PIN tidak boleh tersimpan di log')

    def test_send_pin_telegram_dry_run_keeps_pin_out_of_log(self):
        ok, info = send_pin_telegram(self.env, self.partner, '123456')
        self.assertFalse(ok)  # dry_run → state 'skipped', bukan sent
        self.assertEqual(info, 'dry_run')
        log = self.env['x_namlah.telegram.message'].search([
            ('purpose', '=', 'otp'),
            ('partner_id', '=', self.partner.id),
        ], limit=1)
        self.assertTrue(log)
        self.assertNotIn('123456', log.body, 'Isi PIN tidak boleh tersimpan di log')
