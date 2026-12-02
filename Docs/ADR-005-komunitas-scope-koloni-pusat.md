# ADR-005 — Scope Komunitas & Akses Koloni Pusat

- **Status:** Accepted
- **Tanggal:** 2026-12-02
- **Terkait:** ADR-002, MENU-MATRIX, menus/komunitas.md, ARSITEKTUR-DISCUSS-SARANG-SEMUT.md

## 1. Konteks

Audit menu Komunitas menemukan kebocoran scope lintas-koloni dan kontradiksi dokumen. Pemilik produk menetapkan pengecualian: **admin atau member koloni pusat (`namlah_institute`) dapat mengakses semua data, channel, dan DM di semua koloni tanpa batas**.

## 2. Keputusan

1. Koloni pusat kanonik adalah `namlah_institute`.
2. Akses pusat diberikan jika user `base.group_system`, atau punya membership aktif (`x_status=active`, `x_active=True`) di koloni `namlah_institute`.
3. Efek akses pusat: melihat semua channel Discuss, Kabar, forum, direktori, DM lintas koloni; dapat post/DM lintas koloni; API mengembalikan `centralAccess`.
4. Non-pusat dibatasi ke koloni sendiri + aliansi `approved` dua arah (`x_namlah.koloni.link`).
5. Sumber identitas scope adalah membership aktif kanonik ADR-002 D3; mirror `res.partner` bukan discriminator akses.
6. Gate menu Komunitas: user tanpa membership aktif tidak melihat/tidak dapat membuka Komunitas; pusat/anggota aktif tetap dapat.
7. Discuss native tetap kanonik; tanpa embed/iframe.

## 3. Implementasi

- `namlah_api.helpers`: `CENTRAL_KOLONI_CODE`, `is_central_actor`, ally scope, `actor_has_active_membership`, `centralAccess` pada actor/identity.
- `namlah_discuss/api.py`: scope pusat/koloni+aliansi untuk channel/messages/post/seen.
- `namlah_discuss/komunitas.py`: `/scope`, `/seen`, `/dm`, `/members` pakai membership aktif dan scope pusat.
- `namlah_discuss` OWL: memuat scope server, filter channel/DM/kabar, guard open channel.
- `namlah_portal_komunitas`: actor dari membership aktif; pusat melewati filter koloni.
- `namlah_api` social/misc forum: pusat melewati batas koloni; non-pusat koloni/aliansi.
- Flutter `SessionIdentity.canAccessKomunitas`: `centralAccess` atau `hasActiveMembership`; Beranda menyembunyikan Komunitas bila tidak memenuhi.

## 4. Konsekuensi

- Koloni pusat menjadi super-scope komunitas; perubahan berdampak privasi lintas koloni dan perlu audit.
- Record rules Odoo native Discuss belum sepenuhnya menggantikan scope kustom ORM RPC OWL; enforcement ditambah pada endpoint JSON/RPC kustom dan filtering client. Hardening lanjutan: record rules/service layer `discuss.channel`/`mail.message`.

## 5. Verifikasi

- `python scripts/run_adr_static_tests.py`
- `python scripts/check_deny_by_default.py --enforce --check-inventory --enforce-adr002`
- Smoke manual: non-member tidak melihat Komunitas; member biasa hanya koloni+aliansi; member/admin `namlah_institute` melihat semua koloni/channel/DM.
