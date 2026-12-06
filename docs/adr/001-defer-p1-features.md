# ADR-001: Penundaan Fitur P1 ke Fase 1b

Status: Accepted
Tanggal: 2026-12-06

## Konteks
Master Blueprint v2.3 membagi fitur aplikasi menjadi P0 (login/logout, profil, slip gaji, pengajuan cuti, approval HR, RBAC + ownership) dan P1 (manajemen user, search, upload attachment). Untuk menjaga kualitas implementasi dan pengujian keamanan awal, Fase 1 perlu fokus pada fondasi P0 yang teruji penuh sebelum masuk ke Fase 2 (AppSec).

## Opsi yang Dipertimbangkan
1. Mengerjakan seluruh fitur P0 dan P1 sebelum Fase 2.
   - Kelebihan: Fitur lengkap sejak awal.
   - Kekurangan: Memperluas attack surface terlalu cepat sebelum kontrol dasar (RBAC, ownership, audit, Docker) tervalidasi.
2. Menyelesaikan P0 + audit JSON + tests + Docker di Fase 1, lalu menunda P1 ke Fase 1b setelah Fase 2.
   - Kelebihan: Fondasi P0 lebih solid, test coverage fokus, dan proses AppSec di Fase 2 lebih terarah.
   - Kekurangan: Fitur admin user management, search, dan upload belum tersedia saat pengujian awal.

## Keputusan
Menunda fitur P1 (manajemen user, search, dan upload attachment) ke Fase 1b setelah Fase 2 selesai.

## Konsekuensi
- Pembuatan akun dan seed data pada Fase 1 dilakukan melalui skrip CLI (`create_user.py`, `seed_payslips.py`).
- Scope pengujian Fase 2 difokuskan pada endpoint dan model P0.