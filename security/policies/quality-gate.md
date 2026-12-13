# Kebijakan Quality Gate

Berlaku untuk pipeline `.github/workflows/ci.yml`. Dokumen ini menjelaskan **apa yang memblokir build**, **apa yang hanya ditiketkan**, dan **apa yang belum ditegakkan**. Pipeline hijau berarti pemeriksaan yang didefinisikan di sini berjalan dan lulus. Itu bukan bukti bahwa aplikasi bebas bug.

Prinsip:

1. Scanner yang gagal, timeout, atau tidak berjalan **bukan** hasil bersih. Statusnya *unknown* dan memblokir rilis.
2. Hasil scanner belum tentu kerentanan valid. Setiap temuan melewati triase (validity, reachability, exposure, impact) sebelum dijadikan tiket atau pengecualian.
3. Pengecualian harus tertulis, punya pemilik, dan punya tanggal kedaluwarsa. Tidak ada *blanket ignore*.

## 1. Keputusan per kondisi

| Kondisi | Keputusan | Ditegakkan sekarang oleh | Status penegakan |
|---|---|---|---|
| Secret valid terdeteksi (di berkas atau riwayat git) | **BLOCK**. Cabut dan rotasi kredensial, tinjau riwayat git | Gitleaks (`fetch-depth: 0`) | Ditegakkan |
| Finding Critical atau High pada SAST (Bandit severity medium ke atas, Semgrep `ERROR`) | **BLOCK** | Bandit `-ll`, Semgrep `--error` | Ditegakkan |
| Kerentanan dependensi yang diketahui (SCA) | **BLOCK**, kecuali ada pengecualian tertulis | `pip-audit` | Ditegakkan (semua tingkat, tanpa pengecualian) |
| CVE Critical atau High pada image, ada versi perbaikan | **BLOCK** | Trivy image `exit-code: 1`, `ignore-unfixed: true` | Ditegakkan |
| CVE Critical atau High pada image, **belum ada** perbaikan | **TRIAGE**, catat sebagai risiko diterima dengan kedaluwarsa | Trivy image kedua tanpa `ignore-unfixed` (non-blocking); hasil `trivy-image.json` disimpan sebagai artifact | Tercatat otomatis; triase tetap manual |
| Misconfiguration Critical atau High pada Dockerfile | **BLOCK** | Trivy config `exit-code: 1` | Ditegakkan |
| Misconfiguration pada `compose.yaml` (DB terbuka, privileged, `docker.sock`, root, secret literal) | **BLOCK** | `tests/test_compose_policy.py` dijalankan pytest | Ditegakkan sebagian (hanya yang dicakup tes). Trivy tidak mencakup format Compose |
| Tes utama atau regression test otorisasi dan rate limit gagal | **BLOCK** | pytest | Ditegakkan |
| Finding Medium atau Low | **TIKET** dengan tanggal target, diprioritaskan berdasarkan konteks | Trivy config dan image menyimpan semua severity sebagai JSON (non-blocking) | Tercatat sebagai artifact; tiket dan triase manual |
| Scanner error, timeout, atau tidak berjalan | **BLOCK (fail safe)**, status *unknown* | Tiap langkah gagal bila scanner gagal; tidak ada `continue-on-error` | Ditegakkan |
| False positive | **PENGECUALIAN terkontrol** (bagian 2) | Tidak ada berkas pengecualian | **Belum ada mekanismenya** |
| DAST baseline (ZAP) terhadap staging | **BLOCK** bila terkonfirmasi dan memenuhi kebijakan, selain itu **TRIAGE**. WARN bawaan bukan otomatis pemblokir | Belum ada | Menunggu staging |

## 2. Aturan pengecualian

Pengecualian hanya sah bila seluruh kolom berikut terisi, dan dicatat di `reports/triage/exceptions.md` (belum dibuat).

| Kolom | Isi |
|---|---|
| ID | Nomor urut, misalnya `EXC-001` |
| Sumber | Tool dan ID aturan atau CVE |
| Lokasi | Berkas, paket, atau image yang terdampak |
| Alasan | Mengapa tidak berlaku atau diterima, disertai bukti (reachability, non-reachability, atau mitigasi) |
| Pemilik | Orang yang bertanggung jawab |
| Peninjau | Orang kedua; pada proyek solo, tuliskan tinjauan mandiri dan tanggalnya |
| Dibuat | Tanggal |
| Kedaluwarsa | Paling lama 30 hari untuk High, 90 hari untuk lainnya (nilai awal, boleh diubah dengan ADR) |

Pengecualian yang melewati tanggal kedaluwarsa dianggap tidak berlaku dan temuannya memblokir kembali.

## 3. Celah yang diketahui (belum ditegakkan)

- Kedaluwarsa pengecualian belum diperiksa otomatis. Daftar ada di `reports/triage/exceptions.md`, tetapi tanggalnya masih dicek manual.
- Versi `bandit` dan `pip-audit` belum dikunci.
- Provenance build (misalnya atestasi SLSA) belum ada. SBOM yang dihasilkan bukan bukti provenance.
- Staging persisten dan deployment record belum ada (lihat `docs/decisions.md`). DAST berjalan terhadap staging sementara di CI, tanpa login dan lewat HTTP.
- Triase hasil Trivy (Medium, Low, dan CVE tanpa perbaikan) masih manual.

Dokumen ini ditinjau kembali setiap fase berpindah atau saat langkah pipeline berubah.