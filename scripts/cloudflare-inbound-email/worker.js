/**
 * LokalMart → Odoo inbound email Worker.
 *
 * Diterima dari Cloudflare Email Routing (catch-all @lokal.or.id → Send to Worker).
 * Meneruskan raw MIME apa adanya ke endpoint Odoo `/namlah/inbound/email`
 * (controller namlah_api) dengan shared secret di header `X-Inbound-Secret`.
 * Odoo yang mem-parse MIME dan posting ke channel Discuss `Inbound LokalMart`.
 *
 * Secret & URL diset sebagai Worker secrets/vars:
 *   npx wrangler secret put INBOUND_SECRET
 *   (ODOO_INBOUND_URL diset di wrangler.toml atau sebagai var)
 */
export default {
  async email(message, env, ctx) {
    try {
      const raw = await new Response(message.raw).arrayBuffer();
      if (raw.byteLength > 20 * 1024 * 1024) {
        message.setReject('550 5.7.1 Email terlalu besar (maks 20 MB)');
        return;
      }
      const res = await fetch(env.ODOO_INBOUND_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'message/rfc822',
          'X-Inbound-Secret': env.INBOUND_SECRET,
        },
        body: raw,
      });
      if (!res.ok) {
        const body = await res.text().catch(() => '');
        console.error('Odoo inbound menolak:', res.status, body);
        message.setReject('550 5.7.1 Email inbound ditolak Odoo (' + res.status + ')');
        return;
      }
      const json = await res.json().catch(() => ({}));
      console.log('terkirim ke Odoo:', JSON.stringify(json));
    } catch (err) {
      console.error('inbound error:', err);
      message.setReject('550 5.7.1 Gagal meneruskan email ke Odoo');
    }
  },
};
