# CS LokalMart — AI Customer Service khusus LokalMart

Tujuan: bot Telegram (`lokalmartbot`) di `namlah_telegram` menjawab sebagai **CS LokalMart**
untuk 3 segmen: **Customer/Member**, **UMKM**, **Agen LokalMart (Kasir/POS)** — dari pendaftaran sampai aktif.

| Level | Isi | Status |
|-------|-----|--------|
| 1 — Modelfile | `Modelfile` → model `cs-lokalmart` (qwen2.5:3b + system prompt + few-shot + parameter) | ✅ dibuat & diuji |
| 2 — RAG/FAQ | `faq_seed.csv` (40 entri), `cs_context.md`, `load_faq.py` | ✅ dibuat (import = owner, butuh kredensial Odoo) |
| 3 — Fine-tune | `dataset_cs_lokalmart.jsonl` (49 contoh), `finetune/train_lora.py` (Unsloth, GPU cloud) | ✅ disiapkan (training butuh GPU) |

## Aktivasi (owner)

### Level 1 — pakai model cs-lokalmart
```powershell
ollama create cs-lokalmart -f Modelfile   # sudah dijalankan 2026-11-16
```
Lalu di Odoo: **Settings → CS AI — Otak Bot (Ollama) → Ollama Model** = `cs-lokalmart`
(atau set `ir.config_parameter` `namlah_telegram.ollama_model` = `cs-lokalmart`).
Restart Odoo tidak wajib untuk ganti parameter; request berikutnya langsung pakai model baru.

Uji cepat:
```powershell
ollama run cs-lokalmart "Saya mau jadi agen di warung saya, gimana caranya?"
```

### Level 2 — isi FAQ & konteks toko
```powershell
python load_faq.py            # dry-run
$env:ODOO_PASSWORD="..."; python load_faq.py --apply
```
Dan salin isi `cs_context.md` ke parameter `namlah_telegram.cs_context` (Settings → CS AI).

### Level 3 — fine-tune sungguhan
Lihat `finetune/README.md`. Ringkas: Colab/Kaggle GPU → `train_lora.py` → export GGUF →
`ollama create cs-lokalmart-ft` → uji → ganti `namlah_telegram.ollama_model`.

## Alur pendaftaran (2026-11-16)
CS **bisa membuat member langsung dari chat** — tool `register_member` menggantikan
`create_customer`: partner + akun portal (login = nomor WA ternormalisasi 628xx) +
membership + PIN 6 digit dikirim LANGSUNG ke chat Telegram. Tidak ada arahan "buka aplikasi"
untuk pendaftaran (aplikasi hanya untuk pengajuan role UMKM/Agen/Kurir setelah member aktif).
Guard anti-halusinasi tetap aktif: tool hanya dieksekusi bila Nama/HP(/email) benar-benar
muncul di pesan pengguna; jika tidak, bot meminta data dulu.
File yang diubah: Modelfile, faq_seed.csv (termuat), cs_context.md (termuat),
dataset_cs_lokalmart.jsonl, `namlah_telegram/services/cs_ai.py` (perlu `-u namlah_telegram`).

## Catatan modul Odoo (2026-11-16)
`namlah_telegram/services/cs_ai.py` ditambah **guard anti-halusinasi tool**:
`register_member` hanya dieksekusi bila name/phone(/email) yang dikirim model benar-benar
muncul di pesan pengguna sepanjang histori; bila tidak, tool ditolak dan model diminta
meminta data dulu. Setelah deploy: `python odoo-bin -u namlah_telegram -d <db>` + restart Odoo.

## Pertanyaan uji regresi (setiap ganti model/FAQ)
1. Cara daftar member? → WA + PIN Telegram
2. Lupa PIN? → `/pin` di bot lokalmartbot
3. Cara jadi Agen/Kasir? → daftar member → ajukan role Kasir → Onboarding Wajib Kasir → setup outlet
4. Tahapan onboarding UMKM? → Baru Daftar → Lengkapi Profil → Data Produk → Validasi Survey → Siap Jual → Aktif
5. Boleh naikkan harga jual agen? → Ya, harga pembeli = harga agen bila diset
6. Stok/katalog tidak muncul? → produk harus aktif + sale_ok + lolos validasi
7. PIN disimpan bagaimana? → hash saja; isi PIN tidak pernah di-log

## Batasan
- Model ini menjawab dari pengetahuan + konteks yang disuntikkan `cs_ai.py` (katalog Odoo,
  FAQ, `cs_context`). Fine-tune **tidak** menggantikan RAG.
- Jangan isi dataset dengan PIN/password/data pribadi asli.
