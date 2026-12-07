# Laporan Pengujian Keamanan (Fase 2)

Dokumen ini mencatat hasil pengujian keamanan manual (*pentest* lokal) dan *automated security checks* (SAST, *dependency audit*, serta CI/CD) pada aplikasi **Employee Portal**.

---

## 1. Pengujian Keamanan Manual (Lokal)

Pengujian dilakukan terhadap container Docker yang berjalan di `http://127.0.0.1:8000` menggunakan `curl`.

| Kategori Uji | Skenario & Perintah | Ekspektasi | Hasil Aktual | Status |
| :--- | :--- | :--- | :--- | :---: |
| **Security Headers** | `curl.exe -I http://127.0.0.1:8000/login` | Header `CSP`, `X-Content-Type-Options`, `Referrer-Policy`, serta cookie `HttpOnly` & `SameSite=Lax` aktif | Semua header keamanan dan atribut cookie muncul sesuai konfigurasi | **PASS** |
| **CSRF Protection** | `POST /login` tanpa `csrf_token` | Request ditolak dengan `400 Bad Request` | Mengembalikan `HTTP/1.1 400 BAD REQUEST` (`The CSRF token is missing.`) | **PASS** |
| **Rate Limiting** | `POST /login` 6x berturut-turut dengan password salah | Percobaan ke-6 diblokir dengan `429 Too Many Requests` | Percobaan 1–5 `HTTP 200`, percobaan ke-6 `HTTP 429` | **PASS** |
| **RBAC / Access Control** | Login sebagai `budi` (`employee`), lalu akses `GET /admin` | Akses ditolak dengan `403 Forbidden` | Login `HTTP 302`, akses `GET /admin` mengembalikan `HTTP 403` | **PASS** |

---

## 2. Automated Security Checks (SAST & Dependency Audit)

Pengujian otomatis dijalankan di lokal dan diintegrasikan ke dalam pipeline CI/CD GitHub Actions

---

## 3. Verifikasi Clean Clone

Pengujian dilakukan dengan men-clone repository ke direktori baru dan menjalankan seluruh stack Docker dari awal.

* **Build & Migration:** `docker compose up -d --build` dan `flask --app run db upgrade` berjalan tanpa error.
* **Inisialisasi User:** User awal dibuat menggunakan skrip `docker compose exec web python create_user.py`.
* **Catatan Lingkungan (Windows):** Script `init-app-user.sh` wajib menggunakan *line ending* `LF` (sudah dikunci melalui `.gitattributes`) agar container PostgreSQL tidak gagal start dengan error `exit (127)`.
* **Status:** **PASS** (aplikasi dapat dijalankan dan login berhasil dari *clean clone*).