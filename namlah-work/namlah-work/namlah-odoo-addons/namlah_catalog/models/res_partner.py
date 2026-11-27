from odoo import _, fields, models
from odoo.exceptions import UserError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    def action_create_consignment_locations(self):
        """Buat lokasi virtual titipan untuk partner ini, di bawah view lokasi koloni partner.

        Struktur: 'Namlah Virtual' (view, parent = warehouse "My Company" stock? no -> top view)
          └─ 'Virtual — <koloni_code>' (view)
                ├─ 'Titipan — <Partner A>' (inventory)   <- untuk barang bukan milik koloni
                └─ 'Dalam Kurir' (transit)               <- paket dalam perjalanan di jaringan kurir
        """
        Location = self.env['stock.location']
        for partner in self:
            code = (partner.x_namlah_koloni_code or '').strip()
            # Root virtual location (top-level under Physical Locations)
            root = Location.search([('name', '=', 'Namlah Virtual'), ('usage', '=', 'view')], limit=1)
            if not root:
                root = Location.create({'name': 'Namlah Virtual', 'usage': 'view'})
            koloni_view_name = f'Virtual — {code or "Umum"}'
            koloni_view = Location.search([
                ('name', '=', koloni_view_name), ('usage', '=', 'view'), ('location_id', '=', root.id),
            ], limit=1)
            if not koloni_view:
                koloni_view = Location.create({
                    'name': koloni_view_name,
                    'usage': 'view',
                    'location_id': root.id,
                })
            # Dalam Kurir (satu per koloni)
            transit_name = f'Dalam Kurir — {code or "Umum"}'
            if not Location.search([('name', '=', transit_name), ('usage', '=', 'transit')], limit=1):
                Location.create({'name': transit_name, 'usage': 'transit', 'location_id': koloni_view.id})
            # Titipan per rekanan (idempotent)
            titip_name = f'Titipan — {partner.name}'
            if not Location.search([
                ('name', '=', titip_name), ('usage', '=', 'inventory'),
                ('location_id', '=', koloni_view.id),
            ], limit=1):
                Location.create({
                    'name': titip_name,
                    'usage': 'inventory',
                    'location_id': koloni_view.id,
                })
            partner.message_post(body=_('Lokasi titipan dibuat di bawah %s.') % koloni_view_name)
        return True
