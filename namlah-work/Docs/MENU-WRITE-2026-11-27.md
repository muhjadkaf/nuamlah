# Smoke Test Alur Write per Role — Namlah

> Tanggal: 2026-11-27. Baseline: `http://127.0.0.1:8071`. Akun uji dibuat 2026-11-27 di DB `nml`.
> Kredensial tidak dicatat. Label `teruji sebagian` tetap dipakai:
> hasil ini membuktikan alur write untuk akun uji tertentu, bukan seluruh alur produksi.

## uji_ratu

Hasil: **4/4 OK**.

| Uji | Method | Path | HTTP | Status | Keterangan |
| --- | --- | --- | ---: | --- | --- |
| Login | `POST` | `/api/auth/login` | 200 | OK | ok=true |
| Identitas | `GET` | `/api/auth/identity` | 200 | OK | ok=true |
| Submit produk (ratu) | `POST` | `/api/products/submissions` | 200 | OK | ok=true |
| Kurasi Mega gate (negatif) | `GET` | `/api/koloni/mega-picks` | 403 | OK | error=Kurasi Mega hanya untuk Ratu koloni mega_lokalkaryabakti / admin. |

## uji_kasir

Hasil: **4/4 OK**.

| Uji | Method | Path | HTTP | Status | Keterangan |
| --- | --- | --- | ---: | --- | --- |
| Login | `POST` | `/api/auth/login` | 200 | OK | ok=true |
| Identitas | `GET` | `/api/auth/identity` | 200 | OK | ok=true |
| Buat kontak pembeli | `POST` | `/api/cashier/contacts` | 200 | OK | ok=true |
| Ubah kontak pembeli | `PUT` | `/api/cashier/contacts/698` | 200 | OK | ok=true |

## uji_surveyor

Hasil: **3/3 OK**.

| Uji | Method | Path | HTTP | Status | Keterangan |
| --- | --- | --- | ---: | --- | --- |
| Login | `POST` | `/api/auth/login` | 200 | OK | ok=true |
| Identitas | `GET` | `/api/auth/identity` | 200 | OK | ok=true |
| Submit produk (surveyor) | `POST` | `/api/products/submissions` | 200 | OK | ok=true |

## uji_driver

Hasil: **5/5 OK**.

| Uji | Method | Path | HTTP | Status | Keterangan |
| --- | --- | --- | ---: | --- | --- |
| Login | `POST` | `/api/auth/login` | 200 | OK | ok=true |
| Identitas | `GET` | `/api/auth/identity` | 200 | OK | ok=true |
| Simpan profil driver | `POST` | `/api/transport/profile` | 200 | OK | ok=true |
| Peta trip | `GET` | `/api/transport/map` | 200 | OK | ok=true |
| GPS nonaktif | `POST` | `/api/transport/gps` | 200 | OK | ok=true |

## Ringkasan

**16/16 langkah OK.**

- Data uji diberi prefix `[UJI 2026-11-27]` agar mudah dibersihkan.
- Gate Kurasi Mega diuji secara negatif: Ratu koloni `koloni_kaliwates` ditolak 403.
- Tidak ada pemesanan tiket, pembayaran, atau notifikasi WhatsApp yang dikirim.
- Status Produk yang dibuat tetap `pending` dan perlu Kurasi bila ingin dipakai.
