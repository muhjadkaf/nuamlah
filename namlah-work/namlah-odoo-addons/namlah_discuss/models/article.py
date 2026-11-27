from markupsafe import Markup

from odoo import _, api, fields, models


class XNamlahArticle(models.Model):
    """
    Artikel Komunitas Namlah — artikel internal yang ditulis member internal
    dan bisa di-post ke channel Discuss sebagai "post" berformat panjang.

    * Semua internal user boleh membaca & menulis artikel (moderasi menyusul).
    * Komentar memakai infrastruktur mail.thread (mail.message), jadi bisa
      ditampilkan & dibalas persis seperti komentar di Discuss.
    * Like memakai model x_namlah.article.like (1 like per partner per artikel).
    """

    _name = 'x_namlah.article'
    _description = 'Artikel Komunitas Namlah — artikel internal, bisa diposting ke channel Discuss'
    _inherit = ['mail.thread']
    _order = 'id desc'

    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_title = fields.Char(string='Judul', required=True)
    x_body = fields.Html(string='Isi Artikel', required=True)
    x_channel_id = fields.Many2one(
        'discuss.channel',
        string='Channel',
        index=True,
        ondelete='set null',
        help='Jika diisi, artikel diposting sebagai pengumuman di channel tersebut.',
    )
    x_author_id = fields.Many2one(
        'res.partner',
        string='Penulis',
        index=True,
        required=True,
        default=lambda self: self.env.user.partner_id,
        ondelete='cascade',
    )
    x_like_ids = fields.One2many('x_namlah.article.like', 'x_article_id', string='Like')
    x_like_count = fields.Integer(string='Jumlah Like', compute='_compute_like_count')
    x_comment_count = fields.Integer(string='Jumlah Komentar', compute='_compute_comment_count')

    @api.depends('x_like_ids')
    def _compute_like_count(self):
        for article in self:
            article.x_like_count = len(article.x_like_ids)

    @api.depends('message_ids', 'message_ids.message_type')
    def _compute_comment_count(self):
        for article in self:
            article.x_comment_count = len(article.message_ids.filtered(lambda m: m.message_type == 'comment'))

    @api.model_create_multi
    def create(self, vals_list):
        articles = super().create(vals_list)
        for article in articles:
            if article.x_channel_id:
                teaser = Markup('📝 <b>Artikel baru di channel ini:</b> %s') % article.x_title
                article.x_channel_id.message_post(
                    body=teaser,
                    message_type='comment',
                    subtype_xmlid='mail.mt_comment',
                    author_id=article.x_author_id.id,
                )
        return articles


class XNamlahArticleLike(models.Model):
    _name = 'x_namlah.article.like'
    _description = 'Like Artikel Komunitas Namlah'
    _order = 'id'

    company_id = fields.Many2one('res.company', string='Company', index=True, default=lambda self: self.env.company)

    x_article_id = fields.Many2one('x_namlah.article', string='Artikel', required=True, index=True, ondelete='cascade')
    x_partner_id = fields.Many2one('res.partner', string='Partner', required=True, index=True, ondelete='cascade')

    _unique_article_partner = models.UniqueIndex('(x_article_id, x_partner_id)', 'Satu like per partner per artikel.')
