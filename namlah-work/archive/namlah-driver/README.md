# Namlah Driver

Aplikasi pengemudi koloni (Ojek Lokal & Kurir) untuk ekosistem Namlah.
Bukan aplikasi publik — hanya untuk akun pengemudi yang terdaftar (role `kurir` / `ojek`).

## Alur

- Login **Portal Odoo** (bukan akun admin) → cookie sesi `namlah_session` (PersistCookieJar).
- **Pekerjaan**: order masuk/diambil/selesai. Backend = project `Ojek & Kurir Koloni` (per koloni,
  template_code `driver_jobs`) + `project.task`. Stage: `Menunggu → Diantar → Sampai`
  (`x_namlah_sop_step_code`: `driver_waiting` → `driver_enroute` → `driver_done`).
  Field job: `x_namlah_job_kind` (`ojek_lokal`|`kurir`), `x_namlah_fare`, `x_namlah_pickup`,
  `x_namlah_dropoff`, `x_namlah_passenger`.
- **Rute**: aktivasi layanan angkutan (PIN portal Odoo) + daftar 12 jalur resmi Jember.
- **Hasil**: ringkasan pendapatan + riwayat order selesai.
- **Akun**: identitas pengemudi + logout.

## Perintah

```bash
flutter pub get
flutter analyze
flutter test
flutter build apk --release          # APK produksi → build/app/outputs/flutter-apk/app-release.apk
```

## Pengujian lokal (dengan perangkat Android via USB)

1. Jalankan dev server superapp di mesin ini: `cd ../namlah-superapp && npm run dev -- -p 3100`
2. `adb reverse tcp:3100 tcp:3100`
3. Build APK pointer ke localhost:
   `flutter build apk --release --dart-define=DRIVER_API_BASE=http://localhost:3100`
4. `adb install -r build/app/outputs/flutter-apk/app-release.apk`
   Login contoh: `kurir.sigit@lokalmart.test` (koloni Koloni Kaliwates) atau `kurir.rangga@lokalmart.test` (Koloni Sumbersari).

> Default build mengarah ke produksi (`https://namlah-lokalmart.vercel.app`).
> Produksi baru punya endpoint `/api/driver/*` setelah dideploy.

## Provisioning backend (`namlah-superapp/scripts/provision-driver-jobs.mjs`)

Dry-run dulu (tanpa --apply), lalu `--apply`. Membuat: field `x_namlah_*` di `project.task`,
project `Ojek & Kurir Koloni` per koloni + 3 stage, set role `kurir` + membership aktif untuk
akun pilot (Sigit/Rangga), dan seed order contoh (idealnya dipertahankan untuk demo).
