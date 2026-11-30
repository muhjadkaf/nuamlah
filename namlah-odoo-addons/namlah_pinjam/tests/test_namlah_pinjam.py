import base64
import uuid
from datetime import date

from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestNamlahPinjam(TransactionCase):

    def _partner(self, name, code, semut=None, role=None):
        return self.env['res.partner'].create({
            'name': name,
            'x_namlah_koloni_code': code,
            'x_namlah_semut_id': semut or '',
            'x_namlah_role_code': role or 'member',
        })

    def _department(self, code):
        """ADR-002 D2/D5: satu department = satu unit koloni kanonik."""
        if not hasattr(self, '_departments'):
            self._departments = {}
        if code not in self._departments:
            self._departments[code] = self.env['hr.department'].create({
                'name': f'Koloni {code} (Test Pinjam)',
                'x_namlah_koloni_code': code,
                'x_namlah_status': 'active',
                'active': True,
                'company_id': self.env.company.id,
            })
        return self._departments[code]

    def _canonical_member(self, partner, code, role='member', semut=None):
        """ADR-002 D2/D3: membership aktif + employee/department untuk partner.

        Field mirror di ``res.partner`` hanyalah turunan employee; eligibility
        pinjam membaca membership/employee ini, bukan mirror partner.
        """
        semut = semut if semut is not None else (partner.x_namlah_semut_id or '')
        department = self._department(code)
        membership = self.env['x_namlah.membership'].create({
            'x_partner_id': partner.id,
            'x_koloni_partner_id': self.koloni.id if code == self.code else False,
            'x_koloni_code': code,
            'x_semut_id': semut,
            'x_role_code': role,
            'x_status': 'active',
            'x_active': True,
            'x_renewal_state': 'valid',
            'x_department_id': department.id,
        })
        employee = self.env['hr.employee'].create({
            'name': partner.name,
            'partner_id': partner.id,
            'department_id': department.id,
            'company_id': self.env.company.id,
            'x_namlah_semut_id': semut,
            'x_namlah_koloni_code': code,
            'x_namlah_role_code': role,
            'x_membership_id': membership.id,
        })
        membership.write({'x_employee_id': employee.id})
        return membership, employee

    def setUp(self):
        self.code = 'koloni_pinjam_' + uuid.uuid4().hex[:6]
        self.koloni = self.env['res.partner'].create({
            'name': 'Koloni ' + self.code,
            'x_namlah_koloni_code': self.code,
            'x_namlah_partner_kind': 'koloni',
            'x_namlah_is_koloni': True,
        })
        self.operator = self._partner('Kasir ' + self.code, self.code, 'OP-' + self.code, 'kasir')
        self.borrower = self._partner('Peminjam', self.code, 'SMT-PINJAM-1')
        # Role/koloni pada partner hanya mirror; sumber kanoniknya di sini.
        self._canonical_member(self.operator, self.code, role='kasir')
        self._canonical_member(self.borrower, self.code, semut='SMT-PINJAM-1')
        self.product = self.env['product.product'].create({
            'name': 'Mainan Mobil Uji',
        })
        self.submission = self._submission('pinjam', 20000)
        self.photo = base64.b64encode(b'foto-uji').decode('ascii')

    def _submission(self, tawaran, deposit, due_date=None):
        """Barang bekas terbit dengan koin gratis/pinjam (pintu masuk katalog)."""
        return self.env['x_namlah.product.submission'].create({
            'x_name': 'Mainan Mobil Uji — ' + tawaran,
            'x_sku': 'PINJAM-' + uuid.uuid4().hex[:8],
            'x_kind': 'usedgoods',
            'x_status': 'published',
            'x_tawaran': tawaran,
            'x_pinjam_deposit': deposit,
            'x_pinjam_due_date': due_date,
            'x_koloni_code': self.code,
            'x_product_id': self.product.id,
        })

    def _new_loan(self, **extra):
        vals = {
            'x_borrower_partner_id': self.borrower.id,
            'x_owner_koloni_code': self.code,
            'x_submission_id': self.submission.id,
            'x_product_id': self.product.id,
            'x_deposit': 20000,
        }
        vals.update(extra)
        return self.env['x_namlah.pinjam'].create(vals)

    def test_create_makes_project_task_and_activity(self):
        loan = self._new_loan()
        self.assertTrue(loan.x_ref.startswith('PJ-'))
        self.assertEqual(loan.x_state, 'draft')
        self.assertTrue(loan.x_task_id)
        self.assertTrue(loan.x_project_id.x_namlah_is_pinjam)
        self.assertEqual(loan.x_project_id.x_namlah_koloni_code, self.code)
        self.assertEqual(loan.x_task_id.stage_id.name, 'Diajukan')
        self.assertEqual(loan.x_task_id.x_namlah_proof_status, 'required')
        self.assertEqual(loan.x_task_id.x_namlah_pinjam_id, loan)
        self.assertEqual(loan.x_submission_id, self.submission)
        self.assertEqual(loan.x_submission_id.x_tawaran, 'pinjam')
        self.assertTrue(loan.x_due_date)
        activities = self.env['mail.activity'].sudo().search([
            ('res_model', '=', 'project.task'), ('res_id', '=', loan.x_task_id.id),
        ])
        self.assertTrue(activities, 'Activity wajib foto belum dibuat')

    def test_submission_due_date_is_used(self):
        due = date(2030, 12, 31)
        submission = self._submission('pinjam', 0, due)
        loan = self._new_loan(x_submission_id=submission.id, x_deposit=0)
        self.assertEqual(str(loan.x_due_date)[:10], due.isoformat())
        self.assertEqual(str(loan.x_task_id.date_deadline)[:10], due.isoformat())
        self.assertEqual(loan.x_deposit, 0.0, 'Jaminan 0 berarti pinjam tanpa biaya')

    def test_confirm_requires_photo_then_records_loan(self):
        loan = self._new_loan()
        with self.assertRaises(UserError):
            loan.action_confirm()
        loan._namlah_write_photo('out', self.photo)
        loan.action_confirm()
        loan.invalidate_recordset()
        self.assertEqual(loan.x_state, 'dipinjam')
        self.assertEqual(loan.x_deposit_state, 'held')
        self.assertEqual(loan.x_task_id.stage_id.name, 'Dipinjam')
        self.assertTrue(loan.x_location_src_id)
        self.assertEqual(loan.x_location_src_id.name, f'Pinjaman — {self.code}')

    def test_return_and_verify_refund_deposit(self):
        loan = self._new_loan()
        loan._namlah_write_photo('out', self.photo)
        loan.action_confirm()
        with self.assertRaises(UserError):
            loan.action_return()
        loan._namlah_write_photo('in', self.photo)
        loan.action_return()
        loan.invalidate_recordset()
        self.assertEqual(loan.x_state, 'kembali')
        self.assertEqual(loan.x_deposit_state, 'refunded')
        self.assertEqual(loan.x_task_id.stage_id.name, 'Menunggu Kembali')
        loan.action_verify_return()
        self.assertEqual(loan.x_task_id.stage_id.name, 'Selesai')

    def test_qr_ledger_records_both_directions(self):
        batch = self.env['x_namlah.qr.batch'].create({
            'x_code': 'BATCH-' + uuid.uuid4().hex[:8],
            'x_factory_code': 'UJI',
            'x_status': 'active',
        })
        unit = self.env['x_namlah.qr.unit'].create({
            'x_serial': 'NAM-UJI-2611-' + uuid.uuid4().hex[:5],
            'batch_id': batch.id,
            'x_owner_kind': 'koloni',
            'x_owner_company_id': self.env.company.id,
        })
        loan = self._new_loan(x_unit_id=unit.id, x_serial=unit.x_serial)
        loan._namlah_write_photo('out', self.photo)
        loan.action_confirm()
        self.assertTrue(loan.x_ledger_out_id)
        self.assertEqual(unit.x_status, 'dipinjam')
        loan._namlah_write_photo('in', self.photo)
        loan.action_return()
        self.assertTrue(loan.x_ledger_in_id)
        self.assertEqual(unit.x_status, 'in_stock')

    def test_need_alliance_for_other_colony(self):
        other = 'koloni_lain_' + uuid.uuid4().hex[:6]
        borrower = self._partner('Anggota Koloni Lain', other, 'SMT-LAIN-1')
        self._canonical_member(borrower, other, semut='SMT-LAIN-1')
        with self.assertRaises(ValidationError):
            self._new_loan(x_borrower_partner_id=borrower.id)
        self.env['x_namlah.koloni.link'].create({
            'x_from_koloni_code': self.code,
            'x_to_koloni_code': other,
            'x_status': 'approved',
        })
        loan = self._new_loan(x_borrower_partner_id=borrower.id)
        self.assertEqual(loan.x_alias_link_id.x_to_koloni_code, other)

    def test_need_semut_id(self):
        borrower = self._partner('Tanpa Semut', self.code, None)
        # Tetap anggota koloni kanonik; yang hilang hanya Semut-ID.
        self._canonical_member(borrower, self.code)
        with self.assertRaises(ValidationError):
            self._new_loan(x_borrower_partner_id=borrower.id)

    def test_gratis_flow_has_no_return(self):
        gratis_submission = self._submission('gratis', 0)
        loan = self._new_loan(x_mode='gratis', x_deposit=0, x_submission_id=gratis_submission.id)
        loan._namlah_write_photo('out', self.photo)
        loan.action_confirm()
        loan.invalidate_recordset()
        self.assertEqual(loan.x_state, 'gratis')
        self.assertEqual(loan.x_task_id.stage_id.name, 'Selesai')
        with self.assertRaises(UserError):
            loan.action_return()

    def test_quota_limits_active_loans(self):
        self.env['ir.config_parameter'].sudo().set_int('namlah.pinjam.max_active', 1)
        first = self._new_loan()
        with self.assertRaises(ValidationError):
            self._new_loan()
        self.assertTrue(first)
