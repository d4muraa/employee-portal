# Initial Threat Model — Employee Portal

Versi: Fase 1 Baseline  
Tanggal: 2026-12-06

## 1. Aset Utama
- **Kredensial & Sesi User:** Password hash (`scrypt`), session cookie.
- **Data Slip Gaji (`payslips`):** Informasi gaji karyawan (Confidential/Restricted).
- **Data Cuti (`leave_requests`):** Riwayat pengajuan dan keputusan HR.
- **Log Audit (`audit.jsonl`):** Jejak aktivitas keamanan dan bisnis.

## 2. Trust Boundaries
1. **Browser <-> Flask App:** Semua input user, parameter URL, dan form dianggap tidak tepercaya. Validasi dan otorisasi wajib dilakukan di server.
2. **Flask App <-> PostgreSQL:** Berjalan di `app_private` network Docker; port database tidak dipublish ke host publik.

## 3. Ancaman Utama & Mitigasi Fase 1 (STRIDE Ringkas)
| Kategori | Ancaman | Mitigasi Saat Ini |
|---|---|---|
| **Spoofing** | Brute-force login / tebak password | `Flask-Limiter` (5 percobaan/10 menit) + hash `scrypt` + cookie `HttpOnly` & `SameSite=Lax`. |
| **Tampering** | CSRF & manipulasi field (mass assignment) | `CSRFProtect` global + form WTForms eksplisit (hanya field yang diizinkan). |
| **Information Disclosure** | IDOR pada slip gaji / cuti / profil | Ownership check berbasis `current_user.id` pada query server-side. |
| **Elevation of Privilege** | Employee/Admin menyetujui cuti atau akses payroll | Decorator `@role_required` + larangan self-approval pada `admin.py`. |
| **Repudiation** | Aksi sensitif tidak terlacak | Audit log JSON Lines (`logs/audit.jsonl`) dengan timestamp UTC & volume persisten. |