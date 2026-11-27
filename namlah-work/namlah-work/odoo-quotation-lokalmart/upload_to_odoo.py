import xmlrpc.client, pathlib, re, sys

ROOT = pathlib.Path(r"C:\Users\semua\Desktop\Lokalmart\namlah-superapp")
ENV_PATH = ROOT / ".env.local"

def load_env():
    env={}
    if not ENV_PATH.exists():
        return env
    for line in ENV_PATH.read_text(errors="ignore").splitlines():
        m=re.match(r"^\s*([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$", line)
        if m:
            v=m.group(2).strip()
            if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                v=v[1:-1]
            env[m.group(1)]=v
    return env

env = load_env()
url = env.get("ODOO_URL","").rstrip("/")
db = env.get("ODOO_DB","")
user = env.get("ODOO_USERNAME","")
pwd = env.get("ODOO_PASSWORD","")
print(f"Target {url} db={db} user={user} has_pwd={bool(pwd)}")

# --- TEMPLATES ARCH ---
# Dokumen tabel: pakai pola primary container + document
doc_tabel_arch = r'''<t t-name="lokalmart_quotation.report_saleorder_document_lokalmart">
    <t t-call="web.external_layout">
        <t t-set="doc" t-value="doc.with_context(lang=doc.partner_id.lang)"/>
        <t t-set="company" t-value="doc.company_id"/>
        <div class="page" style="font-family:'DejaVu Sans', Helvetica, Arial, sans-serif; color:#222;">
            <div style="background:#0E7A3E; color:#fff; padding:10px 12px; border-radius:8px; margin-top:4px; margin-bottom:10px;">
                <div style="font-size:18px; font-weight:800;">LOKALMART — PENAWARAN HARGA</div>
                <div style="font-size:10px;">Daftar harga khusus member — untuk dibagikan &amp; jadi Status WhatsApp</div>
            </div>
            <div class="row" style="font-size:10px; margin-bottom:10px;">
                <div class="col-7" style="background:#F2F7F3; padding:8px; border-radius:8px;">
                    <b style="color:#0E7A3E;">KEPADA</b><br/>
                    <span style="font-size:13px; font-weight:800;"><t t-esc="doc.partner_id.name"/></span><br/>
                    <span style="color:#555;"><t t-esc="doc.partner_id.street or ''"/>, <t t-esc="doc.partner_id.city or ''"/></span>
                </div>
                <div class="col-5" style="padding-left:10px;">
                    No: <b style="color:#0E7A3E;"><t t-esc="doc.name"/></b><br/>
                    Tanggal: <t t-esc="doc.date_order.strftime('%d %B %Y') if doc.date_order else ''"/><br/>
                    Berlaku s.d.: <b><t t-esc="doc.validity_date.strftime('%d %B %Y') if doc.validity_date else ''"/></b><br/>
                    Sales: <t t-esc="doc.user_id.name or ''"/>
                </div>
            </div>
            <t t-if="doc.note">
                <div style="background:#FFF7ED; border-left:4px solid #F59E0B; padding:6px 8px; font-size:10px; margin-bottom:10px;">
                    <b>Catatan:</b> <span t-esc="doc.note"/>
                </div>
            </t>
            <table class="table table-sm" style="width:100%; font-size:10px;">
                <thead>
                    <tr style="background:#0E7A3E; color:#fff;">
                        <th style="padding:6px; width:5%;">No</th>
                        <th style="padding:6px; width:14%;">Foto</th>
                        <th style="padding:6px; width:33%;">Produk</th>
                        <th style="padding:6px; width:9%;">Qty</th>
                        <th style="padding:6px; width:15%;">Harga</th>
                        <th style="padding:6px; width:9%;">Diskon</th>
                        <th style="padding:6px; width:15%;">Subtotal</th>
                    </tr>
                </thead>
                <tbody>
                    <t t-set="counter" t-value="1"/>
                    <tr t-foreach="doc.order_line" t-as="line" style="border-bottom:1px solid #E5E7EB;">
                        <td style="padding:6px; text-align:center;"><t t-esc="counter"/><t t-set="counter" t-value="counter+1"/></td>
                        <td style="padding:4px; text-align:center;">
                            <img t-if="line.product_id.image_1920" t-att-src="image_data_uri(line.product_id.image_1920)" style="width:52px; height:52px; object-fit:cover; border-radius:6px;"/>
                            <span t-else="" style="font-size:8px; color:#9CA3AF; font-weight:700;">FOTO</span>
                        </td>
                        <td style="padding:6px;">
                            <b><t t-esc="line.product_id.name or line.name"/></b><br/>
                            <span style="font-size:9px; color:#666;"><t t-esc="line.name"/> — <t t-esc="line.product_uom.name"/></span>
                            <t t-if="line.discount &gt; 0">
                                <div style="font-size:9px; color:#B45309; font-weight:700;">Hemat Rp <t t-esc="('%0.0f' % ((line.price_unit * line.discount / 100) * line.product_uom_qty))"/></div>
                            </t>
                        </td>
                        <td style="padding:6px; text-align:center;"><t t-esc="('%g' % line.product_uom_qty)"/></td>
                        <td style="padding:6px; text-align:right;"><b><t t-esc="line.price_unit" t-options='{"widget": "monetary", "display_currency": doc.currency_id}'/></b></td>
                        <td style="padding:6px; text-align:center;"><t t-if="line.discount &gt; 0"><span style="background:#FEF3C7; padding:2px 6px; border-radius:10px;"><t t-esc="('%g' % line.discount)"/>%</span></t><t t-else="">-</t></td>
                        <td style="padding:6px; text-align:right;"><b><t t-esc="line.price_subtotal" t-options='{"widget": "monetary", "display_currency": doc.currency_id}'/></b></td>
                    </tr>
                </tbody>
            </table>
            <div class="row" style="margin-top:10px;">
                <div class="col-7" style="font-size:10px;">
                    <b style="color:#0E7A3E;">Syarat:</b> Harga berlaku s.d. <t t-esc="doc.validity_date.strftime('%d %B %Y') if doc.validity_date else '-'"/>. Stok terbatas. Harga dapat berubah sewaktu-waktu.<br/>
                    <span t-if="doc.payment_term_id">Pembayaran: <b><t t-esc="doc.payment_term_id.name"/></b></span><br/>
                    Screenshot katalog ini → share ke Status WA kamu!
                </div>
                <div class="col-5">
                    <table style="width:100%; font-size:11px;">
                        <tr><td>Subtotal</td><td style="text-align:right;"><t t-esc="doc.amount_untaxed" t-options='{"widget": "monetary", "display_currency": doc.currency_id}'/></td></tr>
                        <tr><td>Pajak</td><td style="text-align:right;"><t t-esc="doc.amount_tax" t-options='{"widget": "monetary", "display_currency": doc.currency_id}'/></td></tr>
                        <tr><td style="background:#0E7A3E; color:#fff; padding:6px;"><b>TOTAL</b></td><td style="background:#0E7A3E; color:#fff; text-align:right; padding:6px;"><b><t t-esc="doc.amount_total" t-options='{"widget": "monetary", "display_currency": doc.currency_id}'/></b></td></tr>
                    </table>
                </div>
            </div>
            <div class="row" style="margin-top:18px; font-size:10px; text-align:center;">
                <div class="col-4">Hormat kami,<br/><br/><br/><b><t t-esc="doc.user_id.name or 'Sales Lokalmart'"/></b></div>
                <div class="col-4"/>
                <div class="col-4">Disetujui,<br/><br/><br/><b><t t-esc="doc.partner_id.name"/></b></div>
            </div>
        </div>
    </t>
</t>'''

container_tabel_arch = r'''<t t-name="lokalmart_quotation.report_saleorder_lokalmart">
    <t t-call="web.html_container">
        <t t-foreach="docs" t-as="doc">
            <t t-call="lokalmart_quotation.report_saleorder_document_lokalmart" t-lang="doc.partner_id.lang"/>
        </t>
    </t>
</t>'''

doc_katalog_arch = r'''<t t-name="lokalmart_quotation.report_saleorder_catalog_document_lokalmart">
    <t t-call="web.external_layout">
        <t t-set="doc" t-value="doc.with_context(lang=doc.partner_id.lang)"/>
        <t t-set="company" t-value="doc.company_id"/>
        <div class="page" style="font-family:'DejaVu Sans', Helvetica, Arial, sans-serif;">
            <div style="background:linear-gradient(135deg, #0E7A3E, #16A34A 60%, #F59E0B); color:#fff; padding:12px; border-radius:10px; margin-top:4px; margin-bottom:12px;">
                <div style="font-size:17px; font-weight:800;">PROMO MINGGU INI — <t t-esc="doc.name"/></div>
                <div style="font-size:10px;">Berlaku s.d. <t t-esc="doc.validity_date.strftime('%d %B %Y') if doc.validity_date else '-'"/> • Khusus member koloni • Screenshot &amp; share ke Status WhatsApp</div>
            </div>
            <div>
                <div t-foreach="doc.order_line" t-as="line" style="width:31%; display:inline-block; vertical-align:top; border:1px solid #E5E7EB; border-radius:10px; margin:0 1% 12px 0; overflow:hidden;">
                    <div style="background:#F3F4F6; height:110px; overflow:hidden;">
                        <img t-if="line.product_id.image_1920" t-att-src="image_data_uri(line.product_id.image_1920)" style="width:100%; height:110px; object-fit:cover;"/>
                        <div t-else="" style="padding-top:42px; text-align:center; color:#9CA3AF; font-size:11px; font-weight:800;">FOTO PRODUK</div>
                    </div>
                    <div style="padding:8px;">
                        <span t-if="line.discount &gt; 0" style="background:#F59E0B; color:#fff; font-size:8px; font-weight:800; padding:2px 6px; border-radius:10px;">DISKON <t t-esc="('%g' % line.discount)"/>%</span>
                        <div style="font-size:11px; font-weight:800; margin-top:5px; min-height:28px;"><t t-esc="line.product_id.name"/></div>
                        <div style="font-size:9px; color:#666;"><t t-esc="line.product_uom.name"/></div>
                        <div style="font-size:13px; font-weight:800; color:#0E7A3E; margin-top:5px;"><t t-esc="line.price_unit" t-options='{"widget": "monetary", "display_currency": doc.currency_id}'/></div>
                        <div t-if="line.discount &gt; 0" style="font-size:9px; color:#999;"><s><t t-esc="((100/(100-line.discount))*line.price_unit) if (100-line.discount) != 0 else line.price_unit" t-options='{"widget": "monetary", "display_currency": doc.currency_id}'/></s></div>
                    </div>
                </div>
            </div>
            <div style="background:#0E7A3E; color:#fff; border-radius:10px; padding:12px; text-align:center;">
                <div style="font-weight:800;">MAU ORDER? LANGSUNG WA SAJA!</div>
                <div style="font-size:10px;">Sebutkan nama produk + jumlah • Kirim screenshot ini</div>
                <div style="background:#fff; color:#0E7A3E; display:inline-block; padding:5px 12px; border-radius:16px; font-weight:800; margin-top:6px;">WA <t t-esc="company.phone or '0812-3456-7890'"/></div>
                <div style="font-size:9px; margin-top:6px;"><t t-esc="company.street or ''"/>, <t t-esc="company.city or ''"/> • <t t-esc="doc.name"/> • Berlaku s.d. <t t-esc="doc.validity_date.strftime('%d %B %Y') if doc.validity_date else '-'"/></div>
            </div>
        </div>
    </t>
</t>'''

container_katalog_arch = r'''<t t-name="lokalmart_quotation.report_saleorder_catalog_lokalmart">
    <t t-call="web.html_container">
        <t t-foreach="docs" t-as="doc">
            <t t-call="lokalmart_quotation.report_saleorder_catalog_document_lokalmart" t-lang="doc.partner_id.lang"/>
        </t>
    </t>
</t>'''

def main():
    common = xmlrpc.client.ServerProxy(url+"/xmlrpc/2/common", allow_none=True, encoding="utf-8")
    uid = common.authenticate(db, user, pwd, {})
    print("uid", uid)
    if not uid:
        print("auth gagal")
        return
    obj = xmlrpc.client.ServerProxy(url+"/xmlrpc/2/object", allow_none=True, encoding="utf-8")
    def kw(m, meth, a=None, k=None):
        return obj.execute_kw(db, uid, pwd, m, meth, a or [], k or {})

    # 1. paperformat
    pf = kw("report.paperformat", "search_read", [[["name","=","Lokalmart A4 Margin 12mm"]]], {"fields":["id","name"], "limit":1})
    if pf:
        pf_id = pf[0]["id"]
        print("paperformat exists", pf_id)
    else:
        pf_id = kw("report.paperformat", "create", [{
            "name": "Lokalmart A4 Margin 12mm",
            "format": "A4",
            "orientation": "Portrait",
            "margin_top": 18,
            "margin_bottom": 18,
            "margin_left": 12,
            "margin_right": 12,
            "header_line": False,
            "header_spacing": 6,
            "disable_shrinking": True,
        }])
        print("paperformat created", pf_id)

    # 2. views (primary)
    views = [
        ("lokalmart_quotation.report_saleorder_document_lokalmart", "Quotation Lokalmart Doc (Tabel)", doc_tabel_arch),
        ("lokalmart_quotation.report_saleorder_lokalmart", "Quotation Lokalmart (Tabel)", container_tabel_arch),
        ("lokalmart_quotation.report_saleorder_catalog_document_lokalmart", "Katalog Promo Doc (Grid)", doc_katalog_arch),
        ("lokalmart_quotation.report_saleorder_catalog_lokalmart", "Katalog Promo Lokalmart (Grid Foto)", container_katalog_arch),
    ]
    view_ids = {}
    for key_, name_, arch_ in views:
        found = kw("ir.ui.view", "search_read", [[["key","=",key_]]], {"fields":["id","name","key"], "limit":1})
        # search_read with domain [key] -> need [[ [... ] ]]
        # above already correct? kw args: [domain] -> domain = [["key","=",key_]]? Let's handle below if empty try alternative
        if not found:
            found2 = kw("ir.ui.view", "search_read", [[[ "key","=",key_ ]]], {"fields":["id","name","key"], "limit":1})
            found = found2
        if found:
            vid = found[0]["id"]
            print(f"view {key_} exists #{vid} -> update arch")
            kw("ir.ui.view", "write", [[vid], {"arch": arch_, "name": name_, "active": True}])
            view_ids[key_] = vid
        else:
            vid = kw("ir.ui.view", "create", [{
                "name": name_,
                "key": key_,
                "type": "qweb",
                "mode": "primary",
                "active": True,
                "priority": 16,
                "arch": arch_,
            }])
            print(f"view {key_} created #{vid}")
            view_ids[key_] = vid

    # 3. report actions
    actions = [
        ("Quotation Lokalmart (Tabel)", "lokalmart_quotation.report_saleorder_lokalmart", pf_id, "'LOKALMART-' + object.name + '.pdf'"),
        ("Katalog Promo Lokalmart (Grid Foto)", "lokalmart_quotation.report_saleorder_catalog_lokalmart", pf_id, "'LOKALMART-KATALOG-' + object.name + '.pdf'"),
    ]
    for aname, rname, pf_id_, prn in actions:
        found = kw("ir.actions.report", "search_read", [[[ "name","=",aname ]]], {"fields":["id","name","report_name"], "limit":1})
        if not found:
            found = kw("ir.actions.report", "search_read", [[["name","=",aname]]], {"fields":["id","name","report_name"], "limit":1})
        if found:
            aid = found[0]["id"]
            print(f"action {aname} exists #{aid} -> update")
            kw("ir.actions.report", "write", [[aid], {"report_name": rname, "report_file": rname, "paperformat_id": pf_id_, "print_report_name": prn, "model": "sale.order", "report_type": "qweb-pdf"}])
        else:
            aid = kw("ir.actions.report", "create", [{
                "name": aname,
                "model": "sale.order",
                "report_type": "qweb-pdf",
                "report_name": rname,
                "report_file": rname,
                "paperformat_id": pf_id_,
                "print_report_name": prn,
            }])
            print(f"action {aname} created #{aid} -> {rname}")

    print("DONE. Test di Odoo: Sales > Quotations > Print > Quotation Lokalmart / Katalog Promo")

if __name__ == "__main__":
    main()
