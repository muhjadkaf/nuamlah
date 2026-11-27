from odoo import api, fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    x_lokalmart_pic_role = fields.Char(
        string='LokalMart PIC Role',
        compute='_compute_x_lokalmart_pic_role',
        store=True,
        help='Label peran PIC LokalMart yang tampil di undangan email.',
    )

    @api.depends('group_ids')
    def _compute_x_lokalmart_pic_role(self):
        nasional = self.env.ref('lokalmart_company.group_lokalmart_pic_nasional', raise_if_not_found=False)
        koloni = self.env.ref('lokalmart_company.group_lokalmart_pic', raise_if_not_found=False)
        wilayah = self.env.ref('lokalmart_company.group_lokalmart_pic_wilayah', raise_if_not_found=False)
        kasir = self.env.ref('lokalmart_company.group_lokalmart_kasir', raise_if_not_found=False)
        kurir = self.env.ref('lokalmart_company.group_lokalmart_kurir', raise_if_not_found=False)
        umkm = self.env.ref('lokalmart_company.group_lokalmart_umkm', raise_if_not_found=False)
        surveyor = self.env.ref('lokalmart_company.group_lokalmart_surveyor', raise_if_not_found=False)
        koperasi = self.env.ref('lokalmart_company.group_lokalmart_koperasi', raise_if_not_found=False)
        for user in self:
            role = 'PIC LokalMart'
            if nasional and nasional in user.group_ids:
                role = 'PIC LokalMart Nasional'
            elif koloni and koloni in user.group_ids:
                role = 'PIC LokalMart Koloni'
            elif wilayah and wilayah in user.group_ids:
                role = 'PIC LokalMart Wilayah (Kab/Kota/Kecamatan)'
            elif koperasi and koperasi in user.group_ids:
                role = 'PIC LokalMart Koperasi'
            elif umkm and umkm in user.group_ids:
                role = 'PIC LokalMart UMKM'
            elif kasir and kasir in user.group_ids:
                role = 'PIC LokalMart Kasir'
            elif kurir and kurir in user.group_ids:
                role = 'PIC LokalMart Kurir'
            elif surveyor and surveyor in user.group_ids:
                role = 'PIC LokalMart Surveyor'
            user.x_lokalmart_pic_role = role
