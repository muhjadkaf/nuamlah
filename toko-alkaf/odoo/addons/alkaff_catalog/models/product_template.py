from odoo import fields, models

from .classification_data import FAMILIES


class ProductTemplate(models.Model):
    """Field tambahan untuk katalog parfum Alkaff.

    Nama field di bawah sengaja tidak memakai prefiks ``x_`` karena tidak ada
    field bawaan Odoo 17/20 dengan nama yang sama; ini menjaga mapping CSV
    tetap mudah dibaca. Field ``description_ecommerce`` (bila tersedia di
    versi Odoo yang dipakai) tetap memakai field bawaan — wizard menyalin
    HTML ke field itu dan ke ``x_description_ecommerce`` sebagai cadangan.
    """

    _inherit = 'product.template'

    supplier_info_text = fields.Text(
        string='Info Supplier (Teks)',
        help=(
            'Catatan supplier berupa teks bebas. Tidak diisi otomatis oleh '
            'import CSV; sumber data supplier tetap sheet Supplier_Lokal.'
        ),
    )
    aroma_family = fields.Char(
        string='Keluarga Aroma',
        help='Keluarga wewangian, mis. Floral Bouquet / Spicy Woody (dari deskripsi CSV).',
    )
    family_utama = fields.Selection(
        [(family, family) for family in FAMILIES],
        string='Keluarga Utama',
        help=(
            'Satu keluarga kanonik untuk grouping kanban. Berbeda dengan tag '
            'product_tag_ids yang many2many: group-by field ini menjaga satu '
            'produk tetap menjadi satu kartu.'
        ),
    )
    notes_top = fields.Char(string='Top Notes')
    notes_heart = fields.Char(string='Heart Notes')
    notes_base = fields.Char(string='Base Notes')
    # Botol theater: 50 product.template nyata dipakai bersama oleh theater
    # dan bottle editor. Field ini menjaga render tidak mengarang SKU.
    bottle_shape_number = fields.Integer(string='Nomor Shape Botol')
    bottle_shape_base = fields.Char(string='Base Botol')
    bottle_silhouette = fields.Selection(
        [
            ('diamond', 'Diamond'),
            ('squircle', 'Squircle'),
            ('cylinder', 'Cylinder'),
            ('bevelRect', 'Bevel Rect'),
        ],
        string='Siluet Botol',
    )
    bottle_finish = fields.Selection(
        [('clear', 'Bening'), ('matte', 'Matte')],
        string='Finish Botol',
    )
    bottle_cap_finish = fields.Selection(
        [('black', 'Hitam'), ('silver', 'Silver'), ('silverRing', 'Silver + cincin')],
        string='Finish Tutup',
    )
    bottle_cap_type = fields.Selection(
        [
            ('screw', 'Ulir'), ('crown', 'Mahkota'), ('cork', 'Gabus'),
            ('pump', 'Pompa'), ('dropper', 'Pipet'), ('magnetic', 'Magnet'),
            ('ball', 'Bola'), ('flip', 'Flip-top'),
        ],
        string='Jenis Tutup',
    )
    bottle_dye = fields.Char(string='Pewarna Botol')
    x_description_ecommerce = fields.Html(
        string='Deskripsi E-commerce (Alkaff)',
        help='Salinan HTML kolom "Description for E-commerce" dari CSV katalog.',
    )
