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
| 2026-12-08 | **ProxyFix Terkendali (`TRUSTED_PROXY_COUNT`)** | Memastikan `request.remote_addr` untuk rate limiting dan audit log membaca IP klien asli di balik reverse proxy tanpa membuka celah *IP spoofing* via header `X-Forwarded-For`. | `ProxyFix` hanya aktif jika `TRUSTED_PROXY_COUNT > 0`. |
| 2026-12-08 | **Normalisasi Username *Case-Insensitive* saat Login** | Menghindari kegagalan login akibat perbedaan huruf kapital dan memastikan *rate limiter* per-akun tidak terpecah oleh variasi penulisan username. | Pencarian user di `/login` menormalisasi input dengan `strip().lower()` menggunakan `func.lower`. |
| 2026-12-08 | **Validasi Cuti Berbasis WIB, Batas 30 Hari, & Anti-Overlap** | Mencegah pengajuan cuti mundur karena perbedaan UTC vs WIB, alasan kosong (*whitespace*), durasi berlebihan, dan pengajuan ganda pada tanggal yang sama. | `LeaveForm` memakai `today_wib()` (`Asia/Jakarta`), membatasi durasi maksimal 30 hari, serta memblokir tanggal yang bertabrakan dengan status `pending`/`approved`. |
| 2026-12-08 | **Rotasi Audit Log (`RotatingFileHandler`) & Konsistensi Event** | Mencegah disk penuh akibat pertumbuhan `audit.jsonl` dan menyamakan skema event sebelum integrasi Wazuh SIEM. | Log dirotasi setiap 10 MB (maksimal 5 backup), mendukung `AUDIT_LOG_PATH` untuk isolasi test, aman di luar request context, serta mencatat `admin.leaves.list` dan `leave.submit`. |
| 2026-12-08 | **Pinning `trivy-action` dengan Commit SHA di CI** | Menghilangkan ketergantungan pada branch mengambang (`@master`) untuk melindungi integritas *supply-chain* GitHub Actions. | Kedua step Trivy di `.github/workflows/ci.yml` terkunci ke *full commit SHA* `v0.36.0`. |