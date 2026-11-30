"""ADR-002 §7.5 transitional: `company_id` di sini HANYA mirror ledger.

Koloni tidak lagi dipetakan ke `res.company` (D1/§11.1). Pembeda koloni aktif
adalah `hr.department.x_namlah_koloni_code` + membership aktif (D2/D3/D6);
ACL/record rule memakai kode department, bukan `company_ids`.

Field ``company_id`` dipertahankan supaya restriction/record lama Odoo tidak
putus, dan selalu diisi **satu** company pembukuan (Yayasan) — bukan company
per koloni. Bukan discriminator utama. Sunset: 2026-12-31.

Kode koloni pada tiap model (`x_koloni_code`, `x_from_koloni_code`,
`x_source_koloni_code`) tetap dipertahankan sebagai data kanonik untuk ACL.
"""
from odoo import api, fields, models

from .koloni_scope import ledger_company_id


def _make_koloni_compute(code_field):
    """Compute mirror ledger; `code_field` hanya trigger recompute lama.

    ADR-002 §7.5 transitional — nilai company TIDAK lagi bergantung pada kode
    koloni (sunset 2026-12-31). Kode tetap dipakai ACL berbasis department.
    """
    @api.depends(code_field)
    def _compute_company_id(self):
        cid = ledger_company_id(self.env)
        for rec in self:
            rec.company_id = cid
    return _compute_company_id


def _koloni_company_field():
    return fields.Many2one(
        'res.company', string='Company',
        compute='_compute_company_id', store=True, index=True,
        help='ADR-002 §7.5 transitional: mirror satu company pembukuan; '
             'bukan pembeda koloni. Sunset: 2026-12-31.',
    )


class XNamlahMembership(models.Model):
    _inherit = 'x_namlah.membership'

    company_id = _koloni_company_field()
    _compute_company_id = _make_koloni_compute('x_koloni_code')


class XNamlahProductSubmission(models.Model):
    _inherit = 'x_namlah.product.submission'

    company_id = _koloni_company_field()
    _compute_company_id = _make_koloni_compute('x_koloni_code')


class XNamlahProductImage(models.Model):
    _inherit = 'x_namlah.product.image'

    company_id = _koloni_company_field()
    _compute_company_id = _make_koloni_compute('x_koloni_code')


class XNamlahProductReview(models.Model):
    _inherit = 'x_namlah.product.review'

    company_id = _koloni_company_field()
    _compute_company_id = _make_koloni_compute('x_koloni_code')


class XNamlahProductReviewImage(models.Model):
    _inherit = 'x_namlah.product.review.image'

    company_id = _koloni_company_field()
    _compute_company_id = _make_koloni_compute('x_koloni_code')


class XNamlahChatMessage(models.Model):
    _inherit = 'x_namlah.chat.message'

    company_id = _koloni_company_field()
    _compute_company_id = _make_koloni_compute('x_koloni_code')


class XNamlahArticleComment(models.Model):
    _inherit = 'x_namlah.article.comment'

    company_id = _koloni_company_field()
    _compute_company_id = _make_koloni_compute('x_koloni_code')


class XNamlahKoloniLink(models.Model):
    _inherit = 'x_namlah.koloni.link'

    company_id = _koloni_company_field()
    _compute_company_id = _make_koloni_compute('x_from_koloni_code')


class XNamlahMegaCatalogPick(models.Model):
    _inherit = 'x_namlah.mega.catalog.pick'

    company_id = _koloni_company_field()
    _compute_company_id = _make_koloni_compute('x_source_koloni_code')


class XNamlahEvent(models.Model):
    _inherit = 'x_namlah.event'

    # Event global: tetap satu company pembukuan (ADR-002 §7.5 transitional).
    company_id = fields.Many2one(
        'res.company', string='Company',
        compute='_compute_company_id', store=True, index=True,
        help='ADR-002 §7.5 transitional: mirror satu company pembukuan; '
             'bukan pembeda koloni. Sunset: 2026-12-31.',
    )

    @api.depends()
    def _compute_company_id(self):
        cid = ledger_company_id(self.env)
        for rec in self:
            rec.company_id = cid
