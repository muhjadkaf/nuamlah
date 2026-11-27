# Seed: buat/patch task-task perencanaan di Odoo project namlah (production).
# Di-jalankan via: Write-Output (Get-Content scripts/one-off/seed_odoo_projects.py -Raw) | python odoo-bin shell -c odoo.conf -d namlah --no-http
# idempotent: project/task dicari berdasarkan nama.

def stage_by_name(name):
    return env['project.task.type'].search([('name', '=', name)], limit=1)

BARU = stage_by_name('Baru')
SELESAI = stage_by_name('Selesai')
print('stages:', BARU.id, SELESAI.id)

def get_or_create_project(name, company_id):
    p = env['project.project'].search([('name', '=', name)], limit=1)
    if p:
        return p, False
    p = env['project.project'].create({'name': name, 'company_id': company_id})
    return p, True

def mk_task(project, name, desc, done=False, priority=0):
    t = env['project.task'].search([('name', '=', name), ('project_id', '=', project.id)], limit=1)
    if t:
        return t, False
    vals = {
        'name': name,
        'project_id': project.id,
        'company_id': project.company_id.id,
        'description': desc,
        'stage_id': (SELESAI if done else BARU).id,
        'priority': priority,
    }
    t = env['project.task'].create(vals)
    return t, True

# ---------- Project 1: Namlah Institute -> Rencana & Milestones (existing, company=1)
p_n1 = env['project.project'].browse(1)
print('project 1:', p_n1.name, 'company:', p_n1.company_id.name)

namlah_tasks = [
    ('Backup lengkap DB + filestore + drill restore (14 Nov 2026) -> dump 12 MB, filestore 1,13 GB (59.290 file)', True, 1),
    ('Gateway universal untuk semua /api/*: request-id -> token -> scope koloni -> guard peran -> validasi -> audit. Perluas CI deny-by-default ke /api/*', False, 1),
    ('device_session: opaque token 15 mnt + refresh rotate + revoke di namlah_api (bukan JWT)', False, 1),
    ('Audit 1 orang berpengalaman Odoo: device_session + record rules (pra-Fase 1)', False, 1),
    ('Stop uid 2 untuk 10 endpoint tulis teratas (checkout, kasir, misi, role, kurasi) + svc_* sempit', False, 1),
    ('Record rules multi-company + helper koloni_scope + suite isolasi tenant (2 koloni fixture; panggil endpoint sebagai koloni A -> hasil != data koloni B) + tes negatif per endpoint', False, 1),
    ('Tes Odoo di CI (docker compose + odoo -i namlah_* --test-enable --stop-after-init)', False, 0),
    ('Pepper PIN pindah dari ir.config_parameter ke env/secret file; lockout akun; rate limit tetap', False, 0),
    ('Outbox consumer + cron SKIP LOCKED (WA/Telegram); migrasi x_namlah.event -> outbox; idempotensi (consumer,event_id); replay via rentang event', False, 0),
    ('OpenAPI ?25 endpoint kritis + schemathesis CI (tahan Fase 2 bila molor)', False, 0),
    ('Sentry + offline-first penuh (server mati malam; outbox ?200; 409 conflicts; prioritas status > order > foto)', False, 0),
    ('Gabung fitur namlah-customer (register PIN/Telegram tanpa password + antrean pesanan offline) ke apps/namlah_app', False, 0),
    ('Matikan deployment Vercel (owner action) -> semua klien sudah menunjuk Odoo; verified', False, 1),
    ('Android Developer Console + Play Console registration (kewajiban Indonesia sejak 30 Sep 2026)', False, 0),
    ('DPIA final + consent + privacy policy `/privasi` + ROPA -> sebelum go-live (PP 33/2026, berlaku 16 Jan 2027)', False, 1),
    ('Closed testing >=12 tester ? 14 hari (minggu 6?7)', False, 0),
    ('Pilot Kaliwates go-live: dry-run cutover + rollback tertulis; 14 hari monitoring hijau', False, 1),
    ('Nonaktifkan akun pilot lama (member.pilot, kurir.pilot, kasir.pilot, surveyor.pilot, ratu.pilot) setelah go-live', False, 0),
    ('Pensiun portal SSR setelah go-live stabil (+4?8 minggu); transaksi hanya via app', False, 0),
    ('Kriteria go/no-go kualitas: suite isolasi 0 gagal; crash-free >=99%; selisih kas kasir = 0; restore <60 mnt tercatat', False, 1),
    ('1 Januari 2027: semua legal ready (DPIA final, DPA, ROPA, privacy policy, retensi, SOP pelanggaran, DP Register)', False, 1),
    ('namlah-protocol tetap eksperimental -> tidak jadi kontrak produksi; ADR event-as-audit bukan source of truth', False, 0),
]
created_n = 0
for name, done, prio in namlah_tasks:
    desc = 'Referensi: Docs/Perencanaan-Namlah.md (Fase 1?3) + Docs/RENCANA-ARSITEKTUR-NAMLAH.md' if False else 'Referensi: Docs/Perencanaan-Namlah.md + Docs/Perencanaan-Lokalmart.md'
    _, created = mk_task(p_n1, name, desc, done=done, priority=prio)
    if created:
        created_n += 1
print('namlah project: created', created_n, 'tasks')

# ---------- Project LokalMart -> Rencana & Milestones (baru, company=2 PT LKB)
p_lk, created_p = get_or_create_project('LokalMart -> Rencana & Milestones', 2)
print('lokalmart project:', p_lk.name, 'id=', p_lk.id, 'created=', created_p)

lokalmart_tasks = [
    ('Company tree LokalMart: Namlah Institute -> PT Lokal Karya Bakti -> Jawa Timur -> Kabupaten Jember -> Kecamatan Kaliwates + 2 koloni (Koloni Local Pilot, Koloni Kaliwates) + 21 pricelists + 3 akun PIC', True, 1),
    ('Keputusan: onboarding massal 500 PIC per branch -> mekanisme (script CSV oleh admin vs PIC Nasional generate undangan)', False, 1),
    ('Harga siang/malam: formula final (batas % maks; markup terukur, bukan +48,5% di Rp10.100->Rp15.000); label transparansi konsumen; PPN siang/malam (akuntan); siapa menerima selisih (platform/koperasi/UMKM)', False, 1),
    ('DPIA final + consent + privacy policy `/privasi` + ROPA -> sebelum go-live; target 31 Des 2026 (PP 33/2026 berlaku 16 Jan 2027)', False, 1),
    ('DP Register PT LKB: PPDP bila wajib; nomor DPO/kontak DP; pertanggungjawaban pengendali data PT LKB', False, 1),
    ('Backup luar PC: dump + filestore (1,13 GB) + terenkripsi + object storage (region ID bila mungkin); RPO/RTO tertulis; drill terjadwal', False, 1),
    ('Rotasi password admin Institute + PIC Nasional (tercatat odoo.log) -> SEGERA', False, 1),
    ('TOTP wajib untuk admin root + PIC Nasional (auth_totp bawaan Odoo Community)', False, 0),
    ('Audit ACL base.group_user: permukaan internal (ir.menu/ACLs) untuk grup LokalMart -> sebelum go-live', False, 0),
    ('Onboarding test PIC massal: 5 PIC per branch (bulk provisioning end-to-end)', False, 0),
    ('SOP onboarding PIC + eLearning wajib (tasks di Aktivitas, tanpa keluar dari app) untuk SEMUA peran internal', False, 0),
    ('Verifikasi apps menunjuk Odoo (Vercel mati); owner matikan deployment Vercel (dikonfirmasi)', False, 1),
    ('Keputusan: TIDAK ADA VPS dulu -> server mati terjadwal malam; app WAJIB bekerja tanpa server (offline-first customer/kasir/kurir/UMKM; sync saat server hidup)', True, 0),
    ('Suite isolasi tenant LokalMart (branch vs koloni): panggil tabel/PO sebagai PIC branch A != boleh lihat data branch B -> 0 gagal', False, 1),
    ('Target 12 bulan: 500 PIC per branch -> roadmap rekrutmen (1 branch/bulan -> 6 bulan penuh)', False, 0),
    ('Migrasi data pilot -> produksi bersih (dump dulu; dry-run 2?; restore drill sebelum go-live)', False, 1),
    ('Pilot go-live Kaliwates: dry-run cutover + rollback tertulis; 14 hari monitoring; go/no-go kualitas (isolasi 0 gagal; selisih kas 0)', False, 1),
    ('1 Januari 2027: semua legal ready (DPIA final, DPA, ROPA, privacy policy, retensi, SOP pelanggaran, DP Register) -> sebelum member nyata masuk', False, 1),
]
created_l = 0
for name, done, prio in lokalmart_tasks:
    desc = 'Referensi: Docs/Perencanaan-Lokalmart.md + Docs/DPIA-ROPA-draf.md'
    _, created = mk_task(p_lk, name, desc, done=done, priority=prio)
    if created:
        created_l += 1
print('lokalmart project: created', created_l, 'tasks')
print('DONE')

# commit eksplisit -> shell tanpa commit akan rollback saat keluar
env.cr.commit()
print('COMMITTED')
