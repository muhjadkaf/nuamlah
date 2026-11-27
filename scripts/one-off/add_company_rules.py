import csv
path = r'namlah-odoo-addons/lokalmart_company/security/ir.access.csv'
rows = list(csv.reader(open(path, encoding='utf-8')))
header, data = rows[0], rows[1:]
models = [
    'x_namlah.membership',
    'x_namlah.product.submission',
    'x_namlah.product.image',
    'x_namlah.product.review',
    'x_namlah.product.review.image',
    'x_namlah.chat.message',
    'x_namlah.article.comment',
]
for m in models:
    short = m.split('.')[1].replace('.', '_')
    data.append([
        f'lokalmart_{short}_company_rule',
        f'{m} - multi-company',
        m,
        '',
        'crud',
        "['|', ('company_id', '=', False), ('company_id', 'in', company_ids)]",
    ])
with open(path, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, lineterminator='\n')
    w.writerow(header)
    w.writerows(data)
print('rows:', len(data))
