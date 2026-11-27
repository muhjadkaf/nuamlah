# archive/ — App Terpisah yang Diarsipkan (14 Nov 2026)

Tiga app Flutter ini sebelumnya berdiri sendiri (hasil fork-copy, masing-masing
`api_client.dart`/`theme.dart` sendiri) dan dikonsolidasikan menjadi **satu app** di
`apps/namlah_app/` (basis `namlah-mobile` dulu, lihat `docs/Perencanaan-Namlah.md` §4.7).
Kecuali customer: replika penuh Namlah Customer APK sudah **dikeluarkan dari archive**
dan menjadi tampilan utama `mart2.lokal.or.id` di `apps/namlah_customer/`.

| Folder | Dulu | Nasib |
|---|---|---|
| `apps/namlah_customer/` | "LokalMart" customer (v0.2.0+2) — dulu `archive/namlah-customer/` | **DIPROMOSIKAN 22 Nov 2026** → tampilan utama mart2; sumber build satu-satunya untuk dark web. Jangan diarsipkan lagi. |
| `archive/namlah-driver/` | Kurir (v0.1.0+1) | diarsipkan; digabung ke `apps/namlah_app` (modul peran) |
| `archive/namlah-agen/` | Kasir/POS (v0.1.0+1) | diarsipkan; digabung ke `apps/namlah_app` (modul peran) |
| `archive/namlah-umkm/` | UMKM (v0.1.0+1) | diarsipkan; digabung ke `apps/namlah_app` (modul peran) |

**Jangan** build/rilis dari `archive/`. Kode tetap di-git demi referensi & histori.
Aplikasi yang didistribusikan = `apps/namlah_customer/` (customer/mart2),
`apps/namlah_app/` (superapp & mart light), dan `packages/namlah_shared/`.

| Folder | Dulu | Nasib |
|---|---|---|
| `archive/lokalrtc/` | Prototipe webapp panggilan LiveKit standalone (15 Nov 2026) — dibuat saat investigasi "panggilan di Flutter" | diarsipkan 15 Nov 2026 (keputusan owner: satu app); panggilan LiveKit diintegrasikan ke `apps/namlah_app` (Komunitas › channel › tombol Telepon) via `namlah_shared` |
