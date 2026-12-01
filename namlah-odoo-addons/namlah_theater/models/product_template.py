from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    theater_component_type = fields.Selection([
        ('bottle', 'Botol'),
        ('cap', 'Tutup'),
        ('liquid', 'Parfum Cair'),
        ('sticker', 'Stiker'),
        ('packaging', 'Packaging'),
        ('custom', 'Custom Parfum'),
    ], string='Tipe Komponen Theater', index=True)
    bottle_shape_number = fields.Integer(string='Nomor Shape Botol', index=True)
    bottle_shape_base = fields.Char(string='Base Botol')
    bottle_silhouette = fields.Selection([
        ('diamond', 'Diamond'),
        ('squircle', 'Squircle'),
        ('cylinder', 'Cylinder'),
        ('bevelRect', 'Bevel Rect'),
        ('frameSquare', 'Frame Kotak'),
        ('frameTall', 'Frame Tinggi'),
        ('facetedTall', 'Facet Tinggi'),
    ], string='Siluet Botol')
    bottle_finish = fields.Selection([('clear', 'Bening'), ('matte', 'Matte')], string='Finish Botol')
    bottle_cap_finish = fields.Selection([
        ('black', 'Hitam'),
        ('silver', 'Silver'),
        ('silverRing', 'Silver + cincin'),
        ('blackRim', 'Hitam tekstur + rim'),
    ], string='Finish Tutup')
    bottle_cap_type = fields.Selection([
        ('screw', 'Ulir'), ('crown', 'Mahkota'), ('cork', 'Gabus'),
        ('pump', 'Pompa'), ('dropper', 'Pipet'), ('magnetic', 'Magnet'),
        ('ball', 'Bola'), ('flip', 'Flip-top'),
    ], string='Jenis Tutup')
    bottle_dye = fields.Char(string='Pewarna/Liquid Color')
    theater_3d_asset_url = fields.Char(string='URL Aset 3D (GLB/Texture)')
    theater_compat_json = fields.Text(string='Kompatibilitas/Metadata JSON')
