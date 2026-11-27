"""sale.order — penanda & snapshot jastip (Toko Eksternal)."""
from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    x_is_jastip = fields.Boolean(
        string='Pesanan Jastip', default=False, index=True, copy=False,
    )
    x_jastip_store_id = fields.Many2one(
        'res.partner', string='Toko Pengambilan (Jastip)', ondelete='set null', copy=False,
    )
    x_jastip_fee_jastip = fields.Float(
        string='Fee Jasa Titip', digits='Product Price', readonly=True, copy=False,
        help='Snapshot fee jasa titip saat order dibuat.',
    )
    x_jastip_fee_antar = fields.Float(
        string='Fee Antar (fare kurir)', digits='Product Price', readonly=True, copy=False,
        help='Snapshot fee antar saat order dibuat (penghasilan kurir).',
    )
    x_jastip_price_model = fields.Char(
        string='Model Harga', default='struk', readonly=True, copy=False,
        help='struk = harga barang mengikuti struk toko (estimasi di SO); bukan harga jual Namlah.',
    )
    x_jastip_prepaid = fields.Boolean(
        string='Jastip Prepaid (QRIS/Xendit)', readonly=True, copy=False,
        help='True bila order jastip dibayar di muka via Xendit; kurir tidak boleh menandai selesai sebelum transaksi lunas.',
    )
