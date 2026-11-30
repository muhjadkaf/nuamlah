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

        ADR-002 D6: setiap lokasi membawa department + kode koloni. Department
        dicari dari ``hr.department.x_namlah_koloni_code``. Selama transisi ACL,
        ``company_id`` juga ditulis ke company pembukuan tunggal (D1/D7 §7.5).
        Proses provisioning memakai sudo supaya tidak terhalang restriction ACL
        saat menyiapkan struktur; pemanggilan tetap idempoten.
        """
        Location = self.env['stock.location'].sudo()
        Department = self.env['hr.department'].sudo()
        ledger = self.env.company or self.env['res.company'].sudo().search([], limit=1)
        ledger_vals = ({'company_id': ledger.id}
                       if ledger and 'company_id' in Location._fields else {})
        for partner in self:
            code = (partner.x_namlah_koloni_code or '').strip() or False
            department = Department.search([('x_namlah_koloni_code', '=', code)], limit=1) if code else Department.browse()
            koloni_vals = {
                'x_namlah_department_id': department.id or False,
                'x_namlah_koloni_code': code,
                **ledger_vals,
            }

            def ensure(name, usage, parent, vals, only_when_empty=False):
                location = Location.search([
                    ('name', '=', name), ('usage', '=', usage), ('location_id', '=', parent.id),
                ], limit=1)
                if not location:
                    location = Location.create({
                        'name': name, 'usage': usage, 'location_id': parent.id,
                        **vals,
                    })
                elif only_when_empty:
                    # Root 'Namlah Virtual' dipakai bersama; isi sekali saja.
                    if not location.x_namlah_koloni_code and not location.x_namlah_department_id:
                        location.write(vals)
                elif any(location[field] != vals[field] for field in vals):
                    location.write(vals)
                return location

            # Root virtual location (top-level under Physical Locations)
            root = Location.search([('name', '=', 'Namlah Virtual'), ('usage', '=', 'view'), ('location_id', '=', False)], limit=1)
            if not root:
                root = Location.create({
                    'name': 'Namlah Virtual', 'usage': 'view',
                    'x_namlah_department_id': koloni_vals['x_namlah_department_id'],
                    'x_namlah_koloni_code': koloni_vals['x_namlah_koloni_code'],
                    **ledger_vals,
                })
            elif not root.x_namlah_koloni_code and not root.x_namlah_department_id:
                root.write(koloni_vals)

            koloni_view_name = f'Virtual — {code or "Umum"}'
            koloni_view = ensure(koloni_view_name, 'view', root, koloni_vals)

            # Dalam Kurir (satu per koloni)
            ensure(f'Dalam Kurir — {code or "Umum"}', 'transit', koloni_view, koloni_vals)

            # Titipan per rekanan (idempotent)
            ensure(f'Titipan — {partner.name}', 'inventory', koloni_view, koloni_vals)

            partner.message_post(body=_('Lokasi titipan dibuat di bawah %s.') % koloni_view_name)
        return True
