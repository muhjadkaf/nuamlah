from odoo import _, api, fields, models
from odoo.exceptions import UserError

from ..models.classification_data import CLASSIFICATION, tag_xmlid


class ClassifyPerfumeWizard(models.TransientModel):
    """Terapkan tag klasifikasi parfum ke product.template secara idempoten.

    Sumber klasifikasi ada di models/classification_data.py (hasil klasifikasi
    multi-agent yang sudah divalidasi). Wizard hanya menulis tag yang dikelola
    modul ini; tag buatan user lain tidak dihapus.
    """

    _name = 'alkaff.catalog.classify.wizard'
    _description = 'Wizard Klasifikasi Tag Parfum Alkaff'

    state = fields.Selection(
        [('draft', 'Draft'), ('done', 'Selesai')],
        string='Status',
        default='draft',
        readonly=True,
    )
    result_text = fields.Text(string='Hasil Klasifikasi', readonly=True)
    log_id = fields.Many2one(
        'alkaff.catalog.import.log',
        string='Log Klasifikasi',
        readonly=True,
    )

    def action_classify(self):
        self.ensure_one()
        Product = self.env['product.template'].sudo()
        Tag = self.env['product.tag'].sudo()

        # Semua tag yang dikelola modul ini dipakai untuk menjaga tag manual
        # milik user tetap utuh saat klasifikasi dijalankan ulang.
        managed = set()
        missing_tags = []
        tag_cache = {}

        def get_tag(group, value):
            key = (group, value)
            if key in tag_cache:
                return tag_cache[key]
            xmlid = tag_xmlid(group, value)
            tag = self.env.ref(xmlid, raise_if_not_found=False)
            if not tag:
                missing_tags.append(xmlid)
                tag_cache[key] = None
                return None
            tag_cache[key] = tag
            managed.add(tag.id)
            return tag

        # Panen semua tag modul agar known-managed lengkap sebelum penulisan.
        for values in CLASSIFICATION.values():
            for group in ('master', 'family', 'gender', 'concentration',
                          'seasons', 'times', 'layers', 'materials'):
                datum = values[group]
                if isinstance(datum, list):
                    for value in datum:
                        if group == 'master':
                            get_tag('cat', value)
                        elif group == 'family':
                            get_tag('fam', value)
                        elif group == 'gender':
                            get_tag('gen', value)
                        elif group == 'concentration':
                            get_tag('conc', value)
                        elif group == 'seasons':
                            get_tag('season', value)
                        elif group == 'times':
                            get_tag('time', value)
                        elif group == 'layers':
                            get_tag('note', value)
                        elif group == 'materials':
                            get_tag('mat', value)
                elif datum:
                    if group == 'concentration':
                        get_tag('conc', datum)
                    elif group == 'family':
                        get_tag('fam', datum)
                    elif group == 'gender':
                        get_tag('gen', datum)

        if missing_tags:
            raise UserError(
                _('Tag belum terpasang. Upgrade modul Alkaff Catalog dulu. '
                  'Tag hilang: %s') % ', '.join(sorted(set(missing_tags))[:10])
            )

        updated = skipped = 0
        low_confidence = []
        notes = []

        for ref, datum in CLASSIFICATION.items():
            product = Product.with_context(active_test=False).search(
                [('default_code', '=', ref)], limit=1
            )
            if not product:
                skipped += 1
                notes.append(_('%s: produk tidak ditemukan di database.') % ref)
                continue

            tag_ids = set()
            for value in datum['master']:
                tag_ids.add(get_tag('cat', value).id)
            tag_ids.add(get_tag('fam', datum['family']).id)
            tag_ids.add(get_tag('gen', datum['gender']).id)
            if datum['concentration']:
                tag_ids.add(get_tag('conc', datum['concentration']).id)
            for value in datum['seasons']:
                tag_ids.add(get_tag('season', value).id)
            for value in datum['times']:
                tag_ids.add(get_tag('time', value).id)
            for value in datum['layers']:
                tag_ids.add(get_tag('note', value).id)
            for value in datum['materials']:
                tag_ids.add(get_tag('mat', value).id)

            existing = set(product.product_tag_ids.ids)
            final_ids = sorted((existing - managed) | tag_ids)
            product.write({
                'product_tag_ids': [(6, 0, final_ids)],
                'family_utama': datum['family'],
            })
            updated += 1
            if datum['confidence'] == 'low':
                low_confidence.append(ref)

        log = self.env['alkaff.catalog.import.log'].sudo().create({
            'name': _('Klasifikasi Tag Parfum Alkaff'),
            'filename': 'klasifikasi-parfum.json',
            'rows_total': len(CLASSIFICATION),
            'rows_created': 0,
            'rows_updated': updated,
            'rows_skipped': skipped,
            'notes': '\n'.join(
                notes + [
                    _('Confidence rendah (perlu tinjauan admin): %s')
                    % ', '.join(low_confidence) if low_confidence else '',
                ]
            ),
        })
        summary = _(
            'Selesai: %(updated)s produk diberi tag, %(skipped)s dilewati. '
            'Log: #%(log)s'
        ) % {'updated': updated, 'skipped': skipped, 'log': log.id}
        self.write({
            'state': 'done',
            'result_text': summary + '\n\n' + '\n'.join(notes),
            'log_id': log.id,
        })
        return self._reopen_action()

    @api.model
    def preview_count(self):
        """Jumlah produk yang akan diproses (dipakai di form wizard)."""
        return len(CLASSIFICATION)

    def _reopen_action(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Hasil Klasifikasi Tag Parfum Alkaff'),
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'new',
        }
