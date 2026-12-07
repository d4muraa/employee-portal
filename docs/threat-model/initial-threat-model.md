# Initial Threat Model — Employee Portal

Versi: Fase 1–2 Hardening  
Tanggal: 2026-12-08

## 1. Aset Utama
- **Kredensial & Sesi User:** Password hash (`scrypt`), session cookie.
- **Data Slip Gaji (`payslips`):** Informasi gaji karyawan (Confidential/Restricted).
- **Data Cuti (`leave_requests`):** Riwayat pengajuan dan keputusan HR.
- **Log Audit (`audit.jsonl`):** Jejak aktivitas keamanan dan bisnis.

## 2. Trust Boundaries
1. **Browser / Reverse Proxy <-> Flask App:** Semua input user, parameter URL, form, dan header forwarding dianggap tidak tepercaya. Validasi, otorisasi, dan parsing header proxy (`ProxyFix` via `TRUSTED_PROXY_COUNT`) wajib dikontrol di server.
2. **Flask App <-> PostgreSQL:** Berjalan di `app_private` network Docker; port database tidak dipublish ke host publik dan aplikasi hanya berjalan dengan role DML `portal_app`.

## 3. Ancaman Utama & Mitigasi (STRIDE Ringkas)
| Kategori | Ancaman | Mitigasi Saat Ini |
|---|---|---|
| **Spoofing** | Brute-force login, *username enumeration*, & *IP spoofing* via `X-Forwarded-For` | Dual rate limiting (`Flask-Limiter`: 5/10 menit per-akun + 20/10 menit per-IP), normalisasi username *case-insensitive*, `DUMMY_PASSWORD_HASH`, hash `scrypt`, cookie `HttpOnly` & `SameSite=Lax`, serta `ProxyFix` terkendali (`TRUSTED_PROXY_COUNT`). |
| **Tampering** | CSRF, *mass assignment*, & manipulasi input cuti/profil | `CSRFProtect` global, form WTForms eksplisit, *whitespace stripping*, validasi tanggal WIB, batas durasi cuti 30 hari, serta pencegahan pengajuan cuti tumpang-tindih (*overlapping*). |
| **Information Disclosure** | IDOR pada slip gaji / cuti / profil & kebocoran data mentah | Ownership check berbasis `current_user.id` pada query server-side, rendering HTML template (`payslip_detail.html`), dan logging akses daftar cuti admin (`admin.leaves.list`). |
| **Elevation of Privilege** | Employee/Admin menyetujui atau menolak cuti, maupun HR memproses cuti sendiri | Decorator `@role_required`, pemisahan menu dashboard per role, larangan *self-approval*/*self-rejection* pada `admin.py`, serta pemisahan hak akses DML database (`portal_app`). |
| **Repudiation** | Aksi sensitif tidak terlacak atau log tidak terstandardisasi untuk SIEM | Audit log JSON Lines (`logs/audit.jsonl`) dengan `RotatingFileHandler` (10 MB x 5 backup), timestamp UTC, `schema_version`, `event_id`, `src_ip`, `http_method`, `route`, dan volume persisten. |