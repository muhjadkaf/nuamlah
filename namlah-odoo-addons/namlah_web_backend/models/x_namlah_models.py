"""company_id menjadi stored computed yang diturunkan dari kode koloni.

Mengapa: record yang dibuat API gateway (`service_env()` = user 2, `su=True`)
mewarisi `env.company` = root Namlah Institute. Tanpa penurunan otomatis,
semua data baru akan terbaca sebagai milik Institute dan Ratu koloni tidak
melihat apa pun di /web. Dengan computed stored:

* membership/submission/image/review/review_image/chat/comment -> `x_koloni_code`
* koloni.link -> `x_from_koloni_code` (sisi pengusul = pemilik record)
* mega.catalog.pick -> `x_source_koloni_code`
* event -> selalu milik root Namlah Institute (global)

Record tanpa kode -> milik root Namlah Institute -> hanya user yang company_ids-nya
memuat root (Administrator Namlah Institute) yang melihatnya.

Tidak ada record `company_id = NULL` di scope ini.
"""
from odoo import api, fields, models

from .koloni_scope import koloni_company_map, institute_company_id


def _make_koloni_compute(code_field):
    @api.depends(code_field)
    def _compute_company_id(self):
        cmap = koloni_company_map(self.env)
        institute = institute_company_id(self.env)
        for rec in self:
            code = (getattr(rec, code_field) or '').strip()
            rec.company_id = cmap.get(code) or institute or False
    return _compute_company_id


def _koloni_company_field():
    return fields.Many2one(
        'res.company', string='Company',
        compute='_compute_company_id', store=True, index=True,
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

    # Event tidak punya kode koloni -> milik root Institute.
    company_id = fields.Many2one(
        'res.company', string='Company',
        compute='_compute_company_id', store=True, index=True,
    )

    @api.depends()
    def _compute_company_id(self):
        institute = institute_company_id(self.env)
        for rec in self:
            rec.company_id = institute or False
