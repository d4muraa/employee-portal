# Catatan Triase dan Pengecualian

Mengikuti [kebijakan quality gate](../../security/policies/quality-gate.md). Berkas ini memuat dua hal: pengecualian yang **aktif** dan log triase temuan scanner beserta keputusannya.

## 1. Pengecualian aktif

Tidak ada pengecualian aktif.

| ID | Sumber | Lokasi | Alasan dan bukti | Pemilik | Peninjau | Dibuat | Kedaluwarsa |
|---|---|---|---|---|---|---|---|
| (kosong) | | | | | | | |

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