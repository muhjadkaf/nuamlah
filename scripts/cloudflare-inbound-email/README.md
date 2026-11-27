# Cloudflare Worker — LokalMart Inbound Email

Catch-all inbound email untuk `@lokal.or.id` → channel Discuss Odoo (`Inbound LokalMart`).

```
Email ke *@lokal.or.id
  └─ Cloudflare Email Routing (catch-all)
       └─ Worker `lokalmart-inbound-email` (worker.js)
            └─ POST https://namlah.lokal.or.id/namlah/inbound/email
                 (raw MIME + header X-Inbound-Secret)
                 └─ Odoo (namlah_api: controllers/inbound_email.py)
                      └─ Discuss channel "Inbound LokalMart"
```

## Setup

1. Deploy worker (perlu `CLOUDFLARE_API_TOKEN` dgn izin Workers Scripts:Edit):
   ```powershell
   cd scripts/cloudflare-inbound-email
   $env:CLOUDFLARE_API_TOKEN="<token>"
   npx wrangler deploy
   ```
2. Set secret (harus sama dengan `ir.config_parameter` `namlah.inbound_email_secret` —
   auto-generate oleh Odoo pada request pertama, lihat Settings → Technical → Parameters):
   ```powershell
   npx wrangler secret put INBOUND_SECRET
   ```
3. Arahkan catch-all Email Routing ke worker ini:
   Dashboard → Email → Email Routing → Routing rules → Catch-all → Send to Worker.
4. Test: kirim email ke `nama-bebas@lokal.or.id` → muncul di Discuss (menu Discuss →
   channel *Inbound LokalMart*).

## Catatan

* Bounce/auto-reply/noreply otomatis diabaikan Odoo (guard di controller).
* Lampiran disimpan sebagai ir.attachment pada pesan.
* Catch-all = semua mail (termasuk spam) masuk; pertimbangkan rules terpisah
  (support@ → sini, sisanya forward ke Gmail) bila noise mengganggu.
* Secret dibandingkan dengan `hmac.compare_digest` (anti-timing).
