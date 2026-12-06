# ADR 0001: Pemilihan Flask dan PostgreSQL sebagai Tech Stack Utama

- **Status:** Accepted
- **Tanggal:** 2026-12-06

## Konteks
Aplikasi *Employee Portal* membutuhkan fondasi backend dan database yang mendukung kontrol akses berbasis peran (RBAC), integritas data transaksi (pengajuan cuti & slip gaji), migrasi skema yang terstruktur, serta penerapan praktik DevSecOps (CSRF, rate limiting, security headers, dan containerization).

## Keputusan
1. **Backend Framework: Flask**
   - **Alasan:** Flask bersifat *lightweight* dan eksplisit, sehingga setiap kontrol keamanan (CSRF, session cookie flags, rate limiting, security headers, dan audit logging) dikonfigurasi secara sadar tanpa "sihir" tersembunyi.
   - **Ekosistem:** Terintegrasi matang dengan SQLAlchemy, Alembic (Flask-Migrate), Flask-Login, Flask-WTF, dan Flask-Limiter.
   - **Alternatif yang dipertimbangkan:** Django (terlalu *opinionated* dan membawa banyak fitur bawaan yang tidak dibutuhkan untuk ruang lingkup ini) dan FastAPI (lebih cocok untuk API-only, sedangkan portal ini menggunakan *server-side rendered templates* dengan Jinja2).

2. **Database: PostgreSQL**
   - **Alasan:** Mendukung integritas relasional yang ketat (*foreign keys*, *unique constraints*), transaksi ACID untuk alur persetujuan cuti, serta pemisahan hak akses (*least privilege*) antara *superuser* migrasi dan user aplikasi (`portal_app`).
   - **Kesiapan Produksi:** Stabil dijalankan di dalam container Docker dengan volume persisten dan didukung penuh oleh Alembic untuk siklus `upgrade`/`downgrade`.
   - **Alternatif yang dipertimbangkan:** SQLite (hanya cocok untuk pengembangan lokal/testing, tidak mendukung pemisahan role DB atau konkurensi tinggi di produksi).

## Konsekuensi
- **Positif:** Kontrol penuh atas postur keamanan aplikasi, skema database mudah diaudit dan di-rollback, serta mudah di-containerize.
- **Negatif:** Membutuhkan konfigurasi manual untuk fitur-fitur yang di framework lain sudah aktif secara *default* (seperti security headers dan rate limiter), namun hal ini sudah ditangani melalui *test suite* dan *policy checks*.