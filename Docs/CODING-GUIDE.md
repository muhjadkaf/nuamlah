# Coding Guide — Lokalmart / Namlah

> **Catatan path (26 Nov 2026):** path absolut mesin tertentu sudah diganti placeholder relatif (`<workspace>`, `<config_path>`, `<backup_dir>`, dll.). Prosedur instalasi/backup aktif: [`DEPLOY-LINUX-SELFHOST.md`](DEPLOY-LINUX-SELFHOST.md).


Catatan praktis untuk menulis & memperbaiki kode (Odoo backend, tema, skrip) di repo ini.
Diperbarui 2026-11-14 dari insiden perbaikan field form produk & website tanpa style.

## 1. JANGAN menjalankan Odoo secara manual — selalu lewat service `NamlahOdoo`

Instansi Odoo di mesin ini berjalan sebagai **Windows Service `NamlahOdoo`** (LocalSystem),
dengan `data_dir` default Windows `%LOCALAPPDATA%\OpenERP S.A.\Odoo` — untuk LocalSystem itu
berarti `<service_filestore_dir>`.

Jika Anda menjalankan `odoo -c odoo.conf -u <modul>` / `-i <modul>` **manual sebagai user
`semua`**, maka filestore default mengarah ke `<filestore_dir>`
— **filestore yang berbeda**. Akibatnya semua `ir.attachment` yang dibuat pada sesi itu tidak
terbaca oleh service; Odoo menyajikannya sebagai **0 byte dengan HTTP 200** (bukan 404/500).
Gejalanya: CSS frontend/backend kosong, gambar/logo/badge hilang di semua user, dan sulit
didiagnosis karena tidak ada error di response.

**Aturan:**

- Update/install modul HANYA lewat service (restart service atau via service helper).
- Setelah edit kode Python (controllers/models) cukup **restart service**; `-u <modul>` hanya
  untuk perubahan XML/CSV/aset.
- Sebelum mengubah user-context service (ubah `obj=` di `sc.exe`, migrasi data_dir, restore dump),
  **audit & merge filestore dulu** dan verifikasi `ir.attachment` servable.

## 2. Mendiagnosis attachment 0-byte / filestore terbelah

1. Cek log: `<log_path>` — cari `ir_attachment: _file_read reading <path>`
   diikuti `FileNotFoundError`/`OSError`. Itulah filestore yang dipakai proses yang sedang jalan.
2. Bandingkan dengan filestore user lain (mis. `<filestore_dir>\filestore\<db>`)
   — attachment dibuat di salah satu konteks biasanya hilang di konteks lain.
3. Periksa DB: `select id, name, url, store_fname, file_size, res_model, create_uid, public
   from ir_attachment where store_fname is not null;` — `file_size` di DB valid tidak menjamin
   file ada di filestore service.
4. **Fix murah:** attachment *aset* (bundle CSS/JS, `res_model = 'ir.ui.view'`) aman dihapus dari
   DB setelah dibackup (lihat `<backup_dir>/backup_asset_attachments.json` sebagai contoh)
   — Odoo meregenerasi otomatis pada request berikutnya (checksum = hash file set, jadi URL
   tidak berubah). Jangan pernah `DELETE` massal tanpa backup.
5. **Fix lengkap untuk non-aset:** tulis ulang byte file yang sama via XML-RPC
   (`ir.attachment.write({'raw': ...})` dengan `context={'image_no_postprocess': True}`) — sha1
   sama → `store_fname` tetap valid, file tersimpan di filestore yang sedang dipakai service.
   Lihat `<scripts_dir>/repair_preservice_attachments.py` (manifest:
   `pre_service_attachments_manifest.json`).
6. Jangan mengubah `data_dir` setelah service jalan dengan satu filestore tetap — attachment
   yang tersimpan di filestore lain akan ikut lenyap.

## 3. Menulis CSS untuk tema Odoo (`namlah_theme`)

- Selector **tidak boleh** bare class `.o_input` (cocok ke semua elemen: `span`, `div`, `input`).
  Di Odoo 20 ada elemen internal `.o_input` yang HARUS transparan:
  - Monetary: `span.o_input` = overlay berisi simbol mata uang + ghost value; kalau diberi
    `background`/`border`, angka harga di `<input>` di bawahnya tertutup total.
  - many2many_tags (SALES TAXES): `div.o_tags_input.o_input` = container tag, input di
    dalamnya harus borderless (sesuai SCSS bawaan Odoo), bukan kotak sendiri.
- Gunakan selector spesifik: `input.o_input`, `.o_form_view input.o_input`,
  `input.o_datetimepicker_input` — dan netralizer spesifik untuk elemen internal Odoo.
- Selalu verifikasi **CSS yang benar-benar disajikan**, bukan hanya file di disk:
  `curl -s <asset-url> | Select-String "<aturan-anda>"`. Karena bundle dimoderasi dan dimitifikasi,
  komentar hilang — cari deklarasi (mis. `\.o_field_monetary span\.o_input\{`), bukan komentar.
- Mengubah isi file sumber **tidak** mengubah checksum bundle (di non-debug, `last_modified`
  file statis = -1; yang di-hash adalah set path). Jadi perubahan CSS tema saja tidak
  otomatis me-bust cache — regenerate token dengan menghapus attachment bundle (lihat §2.4)
  atau `-u <modul>` lewat service.
- Aset disajikan dengan `Cache-Control: public, max-age=31536000, immutable` — setelah perbaikan
  CSS, semua user (terutama HP) wajib **hard refresh / clear cache sekali** agar tidak memakai
  bundle kosong yang terlanjur tercache.

## 4. Verifikasi hasil perbaikan di browser

- Cek response yang benar-benar diterima browser (DevTools / `tools.browser.network.list`),
  bukan asumsi. `curl -I` menunjukkan `content-length` aktual.
- Hitung style yang terkomputasi (`getComputedStyle`) pada elemen kunci — mis. body font harus
  menunjukkan font Namlah jika tema termuat.
- Untuk form Odoo: hard refresh (`Ctrl+Shift+R`) karena bundle immutable 1 tahun.

## 5. Keamanan dasar (WAJIB)

- Instance lokal bisa terekspos publik lewat tunnel (ngrok/Cloudflare). **Jangan** pakai kredensial
  bawaan pabrik. Ganti kata sandi admin di Preferences → Change Password; nilainya berasal dari secret store.
- Jangan tempel password di file/commit (skrip mengambil dari env `ODOO_PASSWORD`, bukan hardcode).
- Password service/DB juga disimpan di file lokal — perlakukan sebagai rahasia.

## 6. Checklist saat merilis/mengubah modul tema atau view

- [ ] CSS: selector scoped, bukan bare `.o_input`/`.o_tags_input`.
- [ ] Jalankan update modul **hanya lewat service**, bukan manual.
- [ ] Verifikasi bundle CSS ≥ ukuran wajar (bukan 0 byte), ada aturan baru di dalamnya.
- [ ] Hard refresh 1× dan cek form kunci (harga, taxes) + homepage website.
- [ ] Untuk perubahan besar: audit `ir.attachment` vs filestore service (file hilang → re-upload
      atau regenerasi).
