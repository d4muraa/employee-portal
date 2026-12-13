# Catatan Triase dan Pengecualian

Mengikuti [kebijakan quality gate](../../security/policies/quality-gate.md). Berkas ini memuat dua hal: pengecualian yang **aktif** dan log triase temuan scanner beserta keputusannya.

## 1. Pengecualian aktif

Dua pengecualian aktif, keduanya berisiko rendah.

| ID | Sumber | Lokasi | Alasan dan bukti | Pemilik | Peninjau | Dibuat | Kedaluwarsa |
|---|---|---|---|---|---|---|---|
| EXC-001 | ZAP 10031 | Form login `/login` | False positive: input pengguna dirender ter-escape oleh WTForms dan Jinja, tag mentah tidak lolos. Bukti di TRIAGE-002 | Daffa Murtadha | Tinjauan mandiri, 12 Des 2026 | 2026-12-12 | 2027-03-12 |
| EXC-002 | ZAP 90004 | Semua halaman | Aplikasi Satu aturan ZAP (90004) yang mencakup tiga header: COEP, COOP, dan CORP. Aplikasi tidak memakai fitur yang butuh isolasi lintas-origin. Risiko rendah. Menambah COOP dan CORP `same-origin` adalah opsi hardening murah untuk nanti | Daffa Murtadha | Tinjauan mandiri, 12 Des 2026 | 2026-12-12 | 2027-03-12 |

## 2. Log triase

### TRIAGE-001: Temuan Trivy pada image (target "Python")

| Field | Isi |
|---|---|
| Tanggal | 8 Desember 2026 |
| Sumber | Trivy v0.70.0, *container image scan* pada `employee-portal:ci` (CI) |
| Temuan | 6 kerentanan: 1 Critical dan 5 High pada target tanpa jalur berkas bernama "Python" |
| Paket terdampak | `certifi 2026.6.17`, `msgpack 1.1.2`, `setuptools 70.3.0`, `urllib3 2.7.0` |
| Validity | Deteksi benar: versi tersebut memang ada di image |
| Reachability | Bukan dependensi aplikasi. Keempat versi sama persis dengan daftar `pip/_vendor/vendor.txt` pada pip 26.2.1, yaitu salinan internal milik pip. Aplikasi tidak memanggil pip saat runtime. Pada pip 26.3, kode `PackageIndex` milik setuptools (sumber CVE-2025-47273) juga tidak ditemukan di dalam paket pip |
| Exposure | Hanya di dalam image; tidak ada jalur dari request pengguna ke pip |
| Impact | Tidak ada jalur eksploitasi lewat aplikasi yang ditemukan. Ini penilaian reachability, bukan pembuktian bahwa kerentanannya tidak ada |
| Severity | Mengikuti klasifikasi Trivy (Critical dan High); tidak dinilai ulang |
| Keputusan | **Diperbaiki, bukan dikecualikan.** `RUN python -m pip uninstall --yes pip` ditambahkan di `Dockerfile` setelah dependensi terpasang, sehingga paket vendored itu tidak ada lagi di image |
| Bukti | Commit `e28d183`; run CI berikutnya dilaporkan hijau oleh pemilik. Log run tidak disimpan di repo |
| Status | **Resolved** |

**Tindak lanjut (selesai):** commit `522c70f` dan `e28d183` sempat menambahkan empat paket langsung ke `requirements.txt` (`certifi`, `msgpack`, `setuptools`, `urllib3`) dengan batas bawah `>=`. Aplikasi tidak memerlukannya. Keempatnya dihapus pada commit `build: remove unused certifi, msgpack, setuptools, urllib3`. CI run #57 berstatus hijau setelah penghapusan, sehingga pemindaian image tetap lolos tanpa paket-paket itu. Ini menguatkan bahwa temuan awal berasal dari salinan vendored milik pip, bukan dari dependensi aplikasi.


### TRIAGE-002: Alert ZAP Baseline pada aplikasi lokal

| Field | Isi |
|---|---|
| Tanggal | 12 Desember 2026 |
| Sumber | ZAP Baseline 2.17.1 (digest `sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c`) |
| Target | `http://web:8000`, Docker Compose lokal, data dummy |
| Cakupan | 7 URL, **tanpa login**, lewat HTTP. Halaman terautentikasi (slip gaji, cuti) belum dipindai. HSTS dan flag `Secure` pada cookie belum teruji |
| Hasil awal | FAIL 0, WARN 7, PASS 61 (`zap-baseline-initial-2026-12-11`) |
| Hasil retest | FAIL 0, WARN 5, PASS 63 (`zap-baseline-retest-2026-12-12`) |

| Alert | Awal → retest | Validity | Keputusan | Status |
|---|---|---|---|---|
| 10031 Atribut HTML dikontrol pengguna | x4 → x4 | **False positive.** Input `"><b>zap-test</b>` pada form login dirender sebagai `value="&#34;&gt;&lt;b&gt;zap-test&lt;/b&gt;"`; tag mentah tidak lolos (diuji dengan Flask test client) | Pengecualian terkontrol (EXC-001) | Accepted |
| 10049 Storable and Cacheable Content | x4 → "Non-Storable" x5 | Valid | Perbaikan: `Cache-Control: no-store` untuk respons non-statis. Tes: `test_authenticated_page_is_not_cacheable` | Resolved; alert kini informasional |
| 10055 CSP tanpa `base-uri` dan `form-action` | x5 → hilang | Valid, rendah | Perbaikan: direktif ditambahkan. Tes: `test_csp_defines_directives_without_fallback` | Resolved |
| 10063 Permissions-Policy tidak ada | x5 → hilang | Valid, rendah | Perbaikan: header ditambahkan. Tes: `test_permissions_policy_is_set` | Resolved |
| 10111 Authentication Request Identified | x1 → x1 | Informasional, bukan kelemahan | Tidak ada tindakan | Informational |
| 10112 Session Management Response Identified | x2 → x2 | Informasional, bukan kelemahan | Tidak ada tindakan | Informational |
| 90004 Cross-Origin-Embedder-Policy | x13 → x13 | Rendah; aplikasi tidak membutuhkan isolasi lintas-origin | Risiko diterima (EXC-002) | Accepted |

Gate: tidak ada FAIL, sehingga pindai ini tidak memblokir. Pengecualian EXC-001 dan EXC-002 menunggu dicatat di tabel pengecualian aktif.