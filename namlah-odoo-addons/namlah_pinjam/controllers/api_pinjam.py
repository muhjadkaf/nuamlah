"""API JSON Namlah Pinjam — pola /api/* dari namlah_api (actor dari session)."""
import logging

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from odoo.addons.namlah_api.controllers.helpers import (
    get_actor, is_ratu_or_admin, json_error, json_ok, read_json_body, service_env,
)

_logger = logging.getLogger(__name__)
OPERATOR_ROLES = ('kasir', 'agen', 'ratu', 'admin')


def _as_int(value, default=0):
    try:
        return int(value or default)
    except (TypeError, ValueError):
        return default


def _allowed_koloni(env, actor):
    """Koloni sendiri + semua koloni yang beraliansi approved."""
    codes = set()
    own = (actor or {}).get('koloniCode') or ''
    if own:
        codes.add(own)
    if is_ratu_or_admin(actor) and (actor or {}).get('roleCode') == 'admin':
        links = env['x_namlah.koloni.link'].sudo().search([('x_status', '=', 'approved')])
    else:
        links = env['x_namlah.koloni.link'].sudo().search([
            ('x_status', '=', 'approved'),
            '|', ('x_from_koloni_code', '=', own), ('x_to_koloni_code', '=', own),
        ])
    for link in links:
        if link.x_from_koloni_code:
            codes.add(link.x_from_koloni_code)
        if link.x_to_koloni_code:
            codes.add(link.x_to_koloni_code)
    return codes


def _loan_row(loan):
    task = loan.x_task_id
    return {
        'id': loan.id,
        'ref': loan.x_ref,
        'mode': loan.x_mode,
        'state': loan.x_state,
        'productId': loan.x_product_id.id,
        'productName': loan.x_product_id.display_name or '',
        'submissionId': loan.x_submission_id.id if loan.x_submission_id else None,
        'serial': loan.x_serial or '',
        'ownerKoloniCode': loan.x_owner_koloni_code or '',
        'borrowerKoloniCode': loan.x_borrower_koloni_code or '',
        'semutId': loan.x_semut_id or '',
        'deposit': loan.x_deposit or 0.0,
        'depositState': loan.x_deposit_state or '',
        'datePinjam': loan.x_date_pinjam.strftime('%Y-%m-%d %H:%M:%S') if loan.x_date_pinjam else None,
        'dueDate': loan.x_due_date.strftime('%Y-%m-%d') if loan.x_due_date else None,
        'dateKembali': loan.x_date_kembali.strftime('%Y-%m-%d %H:%M:%S') if loan.x_date_kembali else None,
        'conditionOut': loan.x_condition_out or '',
        'conditionIn': loan.x_condition_in or '',
        'hasPhotoOut': bool(loan.x_photo_out),
        'hasPhotoIn': bool(loan.x_photo_in),
        'taskId': task.id if task else None,
        'taskStage': task.stage_id.name if task and task.stage_id else '',
        'proofStatus': task.x_namlah_proof_status if task else '',
        'notes': loan.x_notes or '',
    }


class NamlahPinjamApi(http.Controller):
    # ------------------------------------------------------------- katalog
    @namlah_route('/api/pinjam/items', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def items(self, mode=None):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke Semut-ID.')
        env = service_env()
        mode = (mode or request.httprequest.args.get('mode') or '').strip().lower()
        if mode and mode not in ('pinjam', 'gratis'):
            return json_error(400, 'mode harus pinjam atau gratis.')
        allowed = _allowed_koloni(env, actor)
        # Katalog pinjam/gratis = barang bekas yang sudah terbit, dengan koin
        # x_tawaran gratis/pinjam. Tidak ada master produk "Pinjam Namlah" terpisah.
        domain = [
            ('x_kind', '=', 'usedgoods'),
            ('x_status', '=', 'published'),
            ('x_tawaran', 'in', ['gratis', 'pinjam']),
            ('x_product_id', '!=', False),
        ]
        if mode:
            domain.append(('x_tawaran', '=', mode))
        subs = env['x_namlah.product.submission'].sudo().search(
            domain, limit=500, order='id desc')
        max_days = env['x_namlah.pinjam']._namlah_param_int('namlah.pinjam.max_days', 7)
        out = []
        for sub in subs:
            code = (sub.x_koloni_code or '').strip()
            if code and code not in allowed:
                continue
            product = sub.x_product_id
            serials = env['x_namlah.qr.unit'].sudo().search([
                ('batch_id.x_product_id', '=', product.product_tmpl_id.id),
                ('x_status', 'in', ['in_stock', 'on_display']),
            ], limit=50)
            out.append({
                'submissionId': sub.id,
                'productId': product.id,
                'name': sub.x_name or product.display_name,
                'mode': sub.x_tawaran,
                'tawaran': sub.x_tawaran,
                'koloniCode': code,
                'storePartnerId': sub.x_store_partner_id.id if sub.x_store_partner_id else None,
                'storeName': sub.x_store_partner_id.name if sub.x_store_partner_id else '',
                'price': sub.x_price or 0.0,
                'deposit': (sub.x_pinjam_deposit or 0.0) if sub.x_tawaran == 'pinjam' else 0.0,
                'dueDate': sub.x_pinjam_due_date.strftime('%Y-%m-%d') if sub.x_pinjam_due_date else None,
                'maxDays': max_days,
                'serials': [u.x_serial for u in serials],
            })
        return json_ok({'items': out, 'submissions': out, 'total': len(out), 'koloniCodes': sorted(allowed)})

    # ------------------------------------------------------------- ajukan
    @namlah_route('/api/pinjam/request', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def request_loan(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke Semut-ID.')
        body = read_json_body()
        env = service_env()
        sub_id = _as_int(body.get('submissionId') or body.get('submission_id'))
        product_id = _as_int(body.get('productId') or body.get('product_id'))
        submission = None
        if sub_id > 0:
            submission = env['x_namlah.product.submission'].sudo().browse(sub_id).exists()
            if not submission:
                return json_error(404, 'Barang bekas tidak ditemukan.')
            product_id = product_id or (submission.x_product_id.id if submission.x_product_id else 0)
        if product_id <= 0:
            return json_error(400, 'submissionId atau productId wajib diisi.')
        product = env['product.product'].sudo().browse(product_id).exists()
        if not product:
            return json_error(404, 'Barang tidak ditemukan.')
        if not submission:
            submission = env['x_namlah.product.submission'].sudo().search([
                ('x_product_id', '=', product.id),
                ('x_kind', '=', 'usedgoods'),
                ('x_status', '=', 'published'),
                ('x_tawaran', 'in', ['gratis', 'pinjam']),
            ], limit=1, order='id desc')
        if not submission or submission.x_kind != 'usedgoods' or submission.x_status != 'published' \
                or (submission.x_tawaran or 'jual') not in ('gratis', 'pinjam'):
            return json_error(400, 'Barang ini bukan barang bekas terbit yang gratis/dipinjamkan.')
        mode = (str(body.get('mode') or '').strip().lower() or submission.x_tawaran)
        if mode not in ('pinjam', 'gratis') or mode != submission.x_tawaran:
            return json_error(400, 'Mode harus sesuai koin barang bekas (gratis/pinjam).')
        owner_code = (str(body.get('ownerKoloniCode') or '').strip()
                      or (submission.x_koloni_code or '').strip()
                      or actor['koloniCode'])
        if not owner_code:
            return json_error(400, 'Koloni pemilik barang tidak diketahui.')

        serial = str(body.get('serial') or '').strip()
        unit = None
        if serial:
            unit = env['x_namlah.qr.unit'].sudo().search([('x_serial', '=', serial)], limit=1)
            if not unit:
                return json_error(404, 'Serial QR tidak ditemukan.')
            if unit.x_status not in ('in_stock', 'on_display'):
                return json_error(400, 'Serial QR sedang tidak tersedia.')

        vals = {
            'x_mode': mode,
            'x_borrower_partner_id': actor['partnerId'],
            'x_owner_koloni_code': owner_code,
            'x_submission_id': submission.id,
            'x_product_id': product.id,
            'x_unit_id': unit.id if unit else False,
            'x_serial': unit.x_serial if unit else '',
            'x_deposit': float(body.get('deposit') or submission.x_pinjam_deposit or 0.0),
            'x_due_date': (submission.x_pinjam_due_date if mode == 'pinjam' and submission.x_pinjam_due_date else False),
            'x_notes': str(body.get('notes') or '')[:900],
        }
        try:
            loan = env['x_namlah.pinjam'].sudo().create(vals)
            photo = str(body.get('photoOut') or body.get('photo') or '').strip()
            if photo:
                loan._namlah_write_photo('out', photo)
        except Exception as exc:
            _logger.warning('pinjam request gagal: %s', exc, exc_info=True)
            return json_error(400, str(exc))
        return json_ok({'loan': _loan_row(loan)}, status=201)

    # ------------------------------------------------------------- milik saya
    @namlah_route('/api/pinjam/mine', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def mine(self):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke Semut-ID.')
        env = service_env()
        loans = env['x_namlah.pinjam'].sudo().search([
            ('x_borrower_partner_id', '=', actor['partnerId']),
        ], limit=100)
        return json_ok({'loans': [_loan_row(loan) for loan in loans], 'total': len(loans)})

    # ------------------------------------------------------------- antrean operator
    @namlah_route('/api/pinjam/queue', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def queue(self, state=None):
        actor = get_actor()
        if not actor or (actor.get('roleCode') not in OPERATOR_ROLES and not is_ratu_or_admin(actor)):
            return json_error(403, 'Antrean pinjam khusus kasir/ratu/admin.')
        env = service_env()
        domain = []
        state = (state or request.httprequest.args.get('state') or '').strip().lower()
        if state:
            domain.append(('x_state', '=', state))
        if not is_ratu_or_admin(actor) or actor.get('roleCode') != 'admin':
            domain.append(('x_owner_koloni_code', '=', actor['koloniCode']))
        loans = env['x_namlah.pinjam'].sudo().search(domain, limit=100)
        return json_ok({'loans': [_loan_row(loan) for loan in loans], 'total': len(loans)})

    # ------------------------------------------------------------- foto bukti
    @namlah_route('/api/pinjam/<int:loan_id>/photo', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def upload_photo(self, loan_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke Semut-ID.')
        body = read_json_body()
        kind = (str(body.get('kind') or '').strip().lower())
        photo = str(body.get('photo') or body.get('photoOut' if kind == 'out' else 'photoIn') or '').strip()
        if kind not in ('out', 'in'):
            return json_error(400, 'kind harus out atau in.')
        env = service_env()
        loan = env['x_namlah.pinjam'].sudo().browse(loan_id).exists()
        if not loan:
            return json_error(404, 'Transaksi tidak ditemukan.')
        if loan.x_borrower_partner_id.id != actor['partnerId'] and not is_ratu_or_admin(actor):
            return json_error(403, 'Foto hanya bisa diunggah peminjam atau operator koloni.')
        try:
            loan._namlah_write_photo(kind, photo)
        except Exception as exc:
            return json_error(400, str(exc))
        return json_ok({'loan': _loan_row(loan)})

    # ------------------------------------------------------------- aksi operator
    def _operator_loan(self, loan_id):
        """Return (loan, error_response)."""
        actor = get_actor()
        if not actor:
            return None, json_error(403, 'Sesi tidak aktif.')
        if actor.get('roleCode') not in OPERATOR_ROLES and not is_ratu_or_admin(actor):
            return None, json_error(403, 'Aksi ini khusus kasir/ratu/admin koloni.')
        env = service_env()
        loan = env['x_namlah.pinjam'].sudo().browse(loan_id).exists()
        if not loan:
            return None, json_error(404, 'Transaksi tidak ditemukan.')
        if not is_ratu_or_admin(actor) and loan.x_owner_koloni_code != actor['koloniCode']:
            return None, json_error(403, 'Transaksi bukan milik koloni Anda.')
        return loan, None

    @namlah_route('/api/pinjam/<int:loan_id>/confirm', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def confirm(self, loan_id):
        loan, err = self._operator_loan(loan_id)
        if err:
            return err
        try:
            loan.action_confirm()
        except Exception as exc:
            return json_error(400, str(exc))
        return json_ok({'loan': _loan_row(loan)})

    @namlah_route('/api/pinjam/<int:loan_id>/return', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def return_loan(self, loan_id):
        loan, err = self._operator_loan(loan_id)
        if err:
            return err
        try:
            loan.action_return()
            loan.action_verify_return()
        except Exception as exc:
            return json_error(400, str(exc))
        return json_ok({'loan': _loan_row(loan)})

    @namlah_route('/api/pinjam/<int:loan_id>/lost', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def lost(self, loan_id):
        loan, err = self._operator_loan(loan_id)
        if err:
            return err
        try:
            loan.action_mark_lost()
        except Exception as exc:
            return json_error(400, str(exc))
        return json_ok({'loan': _loan_row(loan)})

    # ------------------------------------------------------------- riwayat QR
    @namlah_route('/api/pinjam/serial/<string:serial>', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def serial_history(self, serial):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Riwayat serial membutuhkan sesi.')
        env = service_env()
        unit = env['x_namlah.qr.unit'].sudo().search([('x_serial', '=', serial.strip())], limit=1)
        if not unit:
            return json_error(404, 'Serial tidak ditemukan.')
        ledgers = env['x_namlah.qr.ledger'].sudo().search([('unit_id', '=', unit.id)], limit=100, order='id desc')
        loans = env['x_namlah.pinjam'].sudo().search([('x_unit_id', '=', unit.id)], limit=100)
        return json_ok({
            'serial': unit.x_serial,
            'status': unit.x_status,
            'location': unit.x_location_name or '',
            'history': [{
                'at': l.x_at.strftime('%Y-%m-%d %H:%M:%S') if l.x_at else None,
                'from': l.x_from_name or '', 'to': l.x_to_name or '',
                'note': l.x_note or '', 'ref': l.x_document_ref or '',
            } for l in ledgers],
            'loans': [_loan_row(l) for l in loans],
        })
