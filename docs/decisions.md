# Decisions Log — Employee Portal

Catatan keputusan arsitektur, keamanan, dan operasional yang diambil selama pengembangan Fase 1.

| Tanggal | Keputusan | Alasan | Dampak |
| :--- | :--- | :--- | :--- |
| 2026-12-06 | **Pemisahan Role Database (`portal_app`)** | Menerapkan prinsip *least privilege* agar aplikasi tidak berjalan menggunakan *superuser* PostgreSQL. | Aplikasi hanya memiliki akses DML (SELECT, INSERT, UPDATE, DELETE); DDL/migrasi tetap dijalankan secara terpisah. |
| 2026-12-06 | **Dual Rate Limiting pada Login (Per-Akun + Per-IP)** | Mencegah *brute-force* pada satu akun (5/10 menit) sekaligus *credential stuffing* dari satu IP (20/10 menit). | Kedua limiter aktif bersamaan di route `/login` dan mengembalikan `429` dengan header `Retry-After`. |
| 2026-12-06 | **Mitigasi Timing Attack pada Login** | Mencegah *username enumeration* dengan menyamakan waktu respons antara user tidak ditemukan dan password salah. | Menggunakan `check_password_hash(DUMMY_PASSWORD_HASH, ...)` saat user tidak ditemukan di database. |
| 2026-12-06 | **Audit Log Terstruktur (`logs/audit.jsonl`)** | Memastikan setiap aksi sensitif (login, otorisasi gagal, persetujuan cuti, akses slip gaji) tercatat dengan format JSON Lines. | Memudahkan pemantauan keamanan dan analisis insiden tanpa mencampur log aplikasi biasa. |
| 2026-12-06 | **Policy Test untuk `compose.yaml`** | Mencegah konfigurasi Docker yang tidak aman masuk ke repository secara tidak sengaja. | `pytest` otomatis memblokir `privileged: true`, `network_mode: host`, `user: root`, port DB terbuka, dan *hardcoded secrets*. |
| 2026-12-06 | **Pemisahan `requirements-dev.txt`** | Mengurangi ukuran image produksi dan *attack surface* dengan mengeluarkan `pytest` dan `PyYAML` dari `requirements.txt`. | Container `web` di produksi hanya menginstal dependensi runtime yang diperlukan. |