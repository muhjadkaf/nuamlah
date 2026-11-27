# `Komunitas` — Arsitektur & Review

> Status: Gap teridentifikasi
> Review terakhir: 2026-11-27
> Sumber menu: `apps/namlah_app/lib/screens/beranda_screen.dart` → `_allActions()`
> Dokumen induk: [`../MENU-MATRIX.md`](../MENU-MATRIX.md)

## 1. Identitas & akses

| Field | Nilai |
| --- | --- |
| Label launcher | `Komunitas` |
| Kategori | `Komunitas` |
| Role yang melihat | semua |
| `instituteOnly` | tidak |
| Alias | tidak ada |
| File UI utama | `apps/namlah_app/lib/screens/komunitas_screen.dart` |
| Layar turunan | `komunitas_native_screen.dart` (5 tab native), `discuss_channel_list_screen.dart`, `discuss_channel_screen.dart`, `call_screen.dart` (LiveKit), `komunitas_legacy_screen.dart` (fallback lama), `widgets/discuss_embed_{web,mobile,stub}.dart` (jalur embed) |

## 2. Perilaku semestinya

- **Happy path:** Pengguna membuka `Komunitas` → menerima hero banner → memilih salah satu tab native (Kabar/Artikel/Forum/Channel/Pesan) → membaca kirim pesan di channel → opsional memulai panggilan LiveKit. Build dengan `--dart-define=KOMUNITAS_EMBED=true` menampilkan Odoo Discuss melalui `DiscussFrame` sebagai escape hatch.
- **Empty state:** Daftar channel/forum kosong menampilkan pesan “belum ada” dari widget native; jalur embed menampilkan halaman `/discuss` bila cookie sesi berhasil dimuat.
- **Error state:** Klien melempar pesan dari field `error` bila respons `ok != true`; kegagalan memuat cookie embed dicatat via `debugPrint` lalu layar tetap tampil dengan cookie kosong (`komunitas_screen.dart:57-64`). `markDiscussChannelSeen` gagal ditelan dengan aman (`discuss_keranjang_transport.dart:40-42`).
- **Batas kewenangan:** Semua route Discuss memakai `peran=['member'], scope=['koloni']` dan guard akses koloni di `namlah_discuss/controllers/api.py:48-108`; pengguna tidak dapat membaca/menulis channel koloni lain. Token LiveKit hanya diterbitkan server setelah identitas sesi & keanggotaan channel/task diverifikasi.

## 3. Arsitektur (alur data)

```text
UI widget (KomunitasNativeScreen / DiscussFrame)
  → ApiClient.fetchDiscussChannels / fetchDiscussMessages / postDiscussMessage / markDiscussChannelSeen
  → GET  /api/discuss/channels
  → GET  /api/discuss/channel/<id>/messages
  → POST /api/discuss/channel/<id>/message
  → POST /api/discuss/channel/<id>/seen
  → namlah_discuss/controllers/api.py
  → discuss.channel, mail.message, discuss.channel.member, x_namlah.koloni.link
  → (opsional) ApiClient.fetchLivekitToken → POST /api/livekit/token → LiveKit

Jalur embed (KOMUNITAS_EMBED=true):
  → ApiClient.cookiesFor(baseUrl) → DiscussFrame(url: baseUrl + '/discuss') → OWL Discuss
```

| Komponen | Lokasi | Catatan |
| --- | --- | --- |
| UI | `apps/namlah_app/lib/screens/komunitas_screen.dart:25,86-107` | default native; `KOMUNITAS_EMBED=true` → embed |
| UI native | `apps/namlah_app/lib/screens/komunitas_native_screen.dart:56,193-197,228,267-272,790,946,967,983` | 5 tab + pemanggilan API |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:7-43,49-76` | method Discuss + token LiveKit |
| Route | `GET /api/discuss/channels` | `peran=['member'], scope=['koloni']`, `api.py:126` |
| Route | `GET /api/discuss/channel/<id>/messages` | `peran=['member'], scope=['koloni']`, `api.py:181` |
| Route | `POST /api/discuss/channel/<id>/message` | `peran=['member'], scope=['koloni']`, `api.py:227` |
| Route | `POST /api/discuss/channel/<id>/seen` | `peran=['member'], scope=['koloni']`, `api.py:265` |
| Route | `POST /api/livekit/token` | `namlah_api/controllers/livekit.py:445`; dipanggil `call_screen.dart:77,88` |
| Route | `GET /api/partners/locations` | `peran=['member'], scope=['koloni']`, `partner.py:98`; pin komunitas via `fetchPins` |
| Controller | `namlah-odoo-addons/namlah_discuss/controllers/api.py:48-108,126,181,227,265` | guard deny-by-default + koloni |
| Model | `discuss.channel`, `mail.message`, `discuss.channel.member`, `x_namlah.koloni.link` | keanggotaan menentukan akses |
| Eksternal | LiveKit (hanya token; pertemuan audio/video) | tidak ada DM eksternal |

## 4. Kontrak data ringkas

| Method | Request | Respons sukses | Gagal umum |
| --- | --- | --- | --- |
| `GET /api/discuss/channels` | sesi + koloni aktif | `ok`, `channels[]` (`unread`, `lastMessage`, `canPost`) | `401/403` + `error` |
| `GET /api/discuss/channel/<id>/messages` | `before`, `limit` | `ok`, `messages[]`, `hasMore` | `403` channel lain, `404` |
| `POST /api/discuss/channel/<id>/message` | `body`, opsional `parentId` | `ok`, `messageId` | `403`, validasi body kosong |
| `POST /api/discuss/channel/<id>/seen` | `channelId` di path | `ok` | `403`; gagal client-side ditelan |
| `POST /api/livekit/token` | salah satu `channelId` / `taskId` / `room` | `ok`, `url`, `token`, `room`, `identity` | `403`, parameter tidak lengkap |
| `GET /api/partners/locations` | `koloniCode` | `pins[]` (`PartnerPin`) | `401/403` |

> Token LiveKit bersifat rahasia: gunakan hanya di memori klien untuk join room; jangan dicetak ke log atau disimpan di dokumen.

## 5. Prasyarat & konfigurasi

- Seed/data minimum: minimal satu `discuss.channel` dengan `discuss.channel.member` dan tautan `x_namlah.koloni.link` untuk koloni aktif; akun harus menjadi anggota koloni.
- Parameter `ir.config_parameter`: konfigurasi koneksi LiveKit (nama saja; nilai tidak dicantumkan di sini).
- Layanan eksternal: LiveKit untuk panggilan; Odoo Discuss/OWL untuk jalur embed. Tidak ada pengiriman pesan ke WhatsApp/Telegram dari menu ini.

## 6. Status implementasi & bukti

| Item | Bukti |
| --- | --- |
| UI | `apps/namlah_app/lib/screens/komunitas_screen.dart:25,86-107`; `apps/namlah_app/lib/screens/komunitas_native_screen.dart:56` |
| Klien | `packages/namlah_shared/lib/src/namlah_api_parts/discuss_keranjang_transport.dart:7-43,49-76` |
| Route backend | `namlah-odoo-addons/namlah_discuss/controllers/api.py:126,181,227,265`; `namlah-odoo-addons/namlah_api/controllers/livekit.py:445` |
| Commit terakhir terkait | tidak tersedia (workspace bukan git repo) |
| Smoke test | belum ada |

## 7. Gap, risiko & keputusan owner

- Gap: Dua jalur UI aktif sekaligus — shell (`komunitas_screen.dart`) bisa native atau embed tergantung `KOMUNITAS_EMBED`, sementara `komunitas_native_screen.dart` memakai API Discuss. Perlu satu keputusan platform sebelum doc ini naik status.
- Gap: `komunitas_legacy_screen.dart` masih ada sebagai fallback lama; pastikan tidak dipakai bersamaan dengan jalur native/embed.
- Risiko: Jalur embed bergantung cookie sesi; bila cookie gagal, pengguna melihat Discuss tanpa konteks koloni yang benar (`komunitas_screen.dart:47-64`).
- Risiko: Token LiveKit jika terbocor dapat dipakai join room; jangan simpan token di log atau shared preferences.
- Perlu keputusan owner: Pilih satu jalur kanonik (native Discuss direkomendasikan; embed hanya escape hatch) dan jadwalkan penghapusan jalur yang tidak dipilih. Rujuk [`../RTC-DISCUSS-PROPOSAL.md`](../RTC-DISCUSS-PROPOSAL.md).

## 8. Checklist smoke test

- [ ] Buka menu sebagai `member` koloni A → tidak error, 5 tab native tampil.
- [ ] Empty state tampil bila koloni belum punya channel/forum.
- [ ] Aksi utama berhasil: kirim pesan ke channel → muncul di daftar pesan; tandai seen menghilangkan badge unread.
- [ ] Panggilan LiveKit: `fetchLivekitToken` menghasilkan URL+token dan berhasil join room.
- [ ] Origin/role jahat ditolak (`403`) saat mengakses channel koloni lain.
- [ ] Jalur embed (`KOMUNITAS_EMBED=true`) tetap tampil sebagai fallback dan cookie gagal tidak membuat crash.
- [ ] Tidak ada error baru di log Odoo/tunnel.

## 9. Referensi

- [`../MENU-MATRIX.md`](../MENU-MATRIX.md) — status & catatan gap Komunitas.
- [`../RTC-DISCUSS-PROPOSAL.md`](../RTC-DISCUSS-PROPOSAL.md) — keputusan LiveKit & konteks embed vs native.
- [`../WEBAPP-AUDIT-20261116.md`](../WEBAPP-AUDIT-20261116.md) — temuan historis (validasi terhadap kode saat ini).
- `namlah-odoo-addons/namlah_discuss/__manifest__.py` — deklarasi modul Discuss.
