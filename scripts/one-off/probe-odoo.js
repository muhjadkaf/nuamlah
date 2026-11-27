const xmlrpc = require("xmlrpc");
const fs = require("fs");
const env = fs.readFileSync(".env.local", "utf8").split("\n").reduce((a, l) => { const m = l.match(/^([A-Z_]+)=(.*)$/); if (m) a[m[1]] = m[2].trim(); return a; }, {});
const url = env.ODOO_URL.replace(/\/+$/, ""), db = env.ODOO_DB, user = env.ODOO_USERNAME, pass = env.ODOO_PASSWORD;
const common = xmlrpc.createSecureClient({ url: url + "/xmlrpc/2/common", cookies: true, encoding: "utf-8" });
const object = xmlrpc.createSecureClient({ url: url + "/xmlrpc/2/object", cookies: true, encoding: "utf-8" });
const call = (client, method, params) => new Promise((res, rej) => client.methodCall(method, params, (e, v) => e ? rej(e) : res(v)));
(async () => {
  const uid = await call(common, "authenticate", [db, user, pass, {}]);
  console.log("AUTH OK uid=", uid);
  const tryKw = async (label, model, method, args) => {
    for (let attempt = 1; attempt <= 4; attempt++) {
      try { const v = await call(object, "execute_kw", [db, uid, pass, model, method, args]); console.log(label, "=>", JSON.stringify(v)); return; }
      catch (e) { console.log(label, "attempt", attempt, "FAIL:", e.message); await new Promise(r => setTimeout(r, 1500)); }
    }
  };
  await tryKw("partner search_read (limit 1)", "res.partner", "search_read", [[["is_company","=",false]],["id","name"]], { limit: 1 });
  await tryKw("company check_access_rights create", "sale.order", "check_access_rights", ["create", false]);
  await tryKw("produk LM-*", "product.product", "search_read", [[["default_code","ilike","LM-"]],["id","name","default_code","list_price"]], { limit: 10 });
  process.exit(0);
})().catch(e => { console.log("FATAL", e.message); process.exit(1); });
