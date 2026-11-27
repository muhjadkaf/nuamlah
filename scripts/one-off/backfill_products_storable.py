# Backfill: tandai produk LokalMart terbit sebagai storable (`is_storable=True`).
#
# Latar: Odoo 20 tidak lagi memakai tipe produk `product`; pelacakan stok untuk
# produk `consu` diaktifkan via flag `is_storable` (store_by -> 'quantity').
# Tanpa flag ini, SO terkonfirmasi tidak membuat stock.picking.
#
# Jalankan via (dry-run, hanya laporan):
#   Get-Content scripts\one-off\backfill_products_storable.py -Raw | python "C:\Users\semua\odoo\venv\Scripts\odoo" shell -c "C:\Users\semua\odoo\odoo.conf" -d namlah --no-http
# Lalu dengan APPLY=True (tulis, jalankan ulang aman/idempoten):
#   $env:NAMLAH_APPLY='1'; Get-Content ... (sama) ...
#
# Catatan:
# - TIDAK mengubah type produk, tidak assign route (rute pengiriman diambil dari
#   warehouse company SO secara default "Deliver in 1 step").
# - Retur/reservasi tanpa qty awal => picking menunggu availability (wajar).
# - Hanya produk yang tertaut submission published + x_sell_on_lokalmart.

import os

APPLY = os.environ.get('NAMLAH_APPLY') == '1'
BATCH = 500

subs = env['x_namlah.product.submission'].search([
    ('x_status', '=', 'published'),
    ('x_sell_on_lokalmart', '=', True),
    ('x_product_id', '!=', False),
])
product_ids = subs.mapped('x_product_id').ids
products = env['product.product'].browse(product_ids)
done_templates = env['product.template']
todo = 0
for p in products:
    if p.product_tmpl_id.is_storable:
        continue
    todo += 1
    if APPLY:
        done_templates |= p.product_tmpl_id

print(f'produk terbit LokalMart : {len(products)}')
print(f'belum is_storable       : {todo}')
print(f'mode                    : {"APPLY (tulis)" if APPLY else "DRY-RUN (tidak menulis)"}')

if APPLY and done_templates:
    templates = done_templates.mapped('id')
    for i in range(0, len(templates), BATCH):
        env['product.template'].browse(templates[i:i + BATCH]).write({'is_storable': True})
        print(f'  -> ditulis {min(i + BATCH, len(templates))}/{len(templates)}')
    env.cr.commit()
    print('COMMITTED. Cek picking: buat SO dari app, konfirmasi -> cek Delivery.')
