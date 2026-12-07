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

## 2. Automated Security Checks (SAST, SCA, Secret & Container Scan)

Seluruh pemeriksaan otomatis dijalankan melalui pipeline GitHub Actions (`.github/workflows/ci.yml`) pada setiap *push* dan *pull request* ke branch `main`:

| Lapisan Uji | Tool | Cakupan & Konfigurasi | Hasil | Status |
| :--- | :--- | :--- | :--- | :---: |
| **Unit & Security Policy Test** | `pytest` | Auth (*case-insensitive* login), RBAC, IDOR, CSRF, rate limit, session invalidation, audit log, race condition & validasi cuti (WIB, *whitespace*, anti-*overlap*), *negative tests* penolakan cuti admin/HR, dan policy `compose.yaml` | Seluruh test lulus | **PASS** |
| **SAST (Kode Python)** | `Bandit` | Pemindaian statis direktori `app/` (`-r app/ -ll`) | Tidak ada temuan `MEDIUM`/`HIGH` | **PASS** |
| **SCA (Dependensi Python)** | `pip-audit` | Audit paket pada `requirements.txt` terhadap database CVE | 0 kerentanan pada library Python | **PASS** |
| **Secret Scanning** | `GitLeaks` | Pemindaian seluruh riwayat *commit* Git (`fetch-depth: 0`) | Tidak ada *hardcoded secret* atau token bocor | **PASS** |
| **IaC & Config Scan** | `Trivy` (`config`) | Audit `Dockerfile` dan `compose.yaml` untuk kepatuhan non-root, jaringan, dan konfigurasi aman (`CRITICAL,HIGH`, *pinned* via commit SHA `v0.36.0`) | Tidak ada *misconfiguration* kritis/tinggi | **PASS** |
| **Container Image Scan** | `Trivy` (`image`) | Pemindaian *image* `employee-portal:ci` (`ignore-unfixed: true`, `CRITICAL,HIGH`, *pinned* via commit SHA `v0.36.0`) | Awalnya ditemukan 83 CVE Debian (`76 HIGH`, `7 CRITICAL`); selesai setelah patch paket OS di `Dockerfile` | **PASS** |
| **SBOM Generation** | `Syft` | Pembuatan *Software Bill of Materials* format CycloneDX (`sbom.cdx.json`) | Artifact SBOM terunggah di GitHub Actions | **PASS** |
| **Staging Smoke Test** | `Docker Compose` | Build & jalankan stack `db` + `web` (`--wait`), migrasi DB, dan cek `HTTP /login` | Stack sehat dan endpoint `/login` merespons normal | **PASS** |

---

## 3. Verifikasi Clean Clone

Pengujian dilakukan dengan men-clone repository ke direktori baru dan menjalankan seluruh stack Docker dari awal.

* **Build & Migration:** `docker compose up -d --build` dan `flask --app run db upgrade` berjalan tanpa error.
* **Inisialisasi User:** User awal dibuat menggunakan skrip `docker compose exec web python create_user.py`.
* **Catatan Lingkungan (Windows):** Script `init-app-user.sh` wajib menggunakan *line ending* `LF` (sudah dikunci melalui `.gitattributes`) agar container PostgreSQL tidak gagal start dengan error `exit (127)`.
* **Status:** **PASS** (aplikasi dapat dijalankan dan login berhasil dari *clean clone*).