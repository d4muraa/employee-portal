# APPSEC-003 — Stored XSS (HTML Injection) pada Alasan Cuti

Laporan assessment · Employee Portal Security Lifecycle · Fase 2 (AppSec)

> Dokumen portofolio pada aplikasi fiktif milik sendiri. Bukan sertifikasi, audit independen, atau jaminan keamanan produksi. Kerentanan dibuat sengaja di branch lab untuk membuktikan bahwa tes dapat mendeteksinya.

| Field | Isi |
|---|---|
| Finding ID | APPSEC-003 |
| Status | **Closed**: fix terverifikasi, regression test hijau, retest lulus |
| Scope / target | Lab lokal milik sendiri, `http://127.0.0.1:5000`, database `lab.db` (data sintetis) |
| Endpoint | `GET /admin/leaves` (tampilan HR), input dari `POST /leave/new` |
| Commit rentan | `a1bd0cd` pada branch `lab/vulnerable` (lokal, tidak pernah di-push) |
| Commit aman (retest) | `main` @ `34c8ea7` |
| Tanggal | 9 Desember 2026 (waktu lokal) |
| Akun dummy | `lab_bob` (employee, pengisi), `lab_hr` (hr, pembaca) |
| Penguji | Daffa Murtadha |

## 1. Ringkasan

Pada keadaan rentan, kolom **Alasan** di Daftar Pengajuan Cuti dirender tanpa escaping. Isi yang diketik karyawan pada form cuti dianggap HTML oleh browser HR. Karena data tersimpan di database dan ditampilkan kepada pengguna lain (HR yang berwenang menyetujui cuti dan melihat slip gaji), ini adalah *stored* XSS. Bukti pada laporan ini memakai tag formatting yang tidak berbahaya (`<b>`); eksekusi skrip **tidak** diuji.

## 2. Prasyarat dan langkah reproduksi

| # | Langkah | Hasil |
|---|---|---|
| 1 | `lab_bob` login, buka **Ajukan Cuti**, isi alasan dengan `<b>inert-test</b>`. | Cuti `id=3`, status `pending` |
| 2 | Logout, login sebagai `lab_hr`, buka **Daftar Cuti** (`/admin/leaves`). | **Rentan:** teks tampil **tebal** (tag dieksekusi sebagai HTML) |
| 3 | Bandingkan dengan cuti `id=2` yang beralasan teks biasa (`test xss`). | Tampil sebagai teks biasa |

Tes otomatis: `tests/test_xss.py::test_leave_reason_is_escaped_in_hr_list`. Pada `a1bd0cd` tes ini **merah**:
`assert b'&lt;b&gt;inert-test&lt;/b&gt;' in ...` (bentuk ter-escape tidak ditemukan di halaman).

## 3. Bukti (data dummy)

![Keadaan rentan: alasan cuti ID 3 tampil tebal](assets/APPSEC-003_01_vulnerable.png)

*Gambar 1. Keadaan rentan: `lab_hr (hr)` membuka `/admin/leaves`. Alasan cuti ID 3 tampil **tebal**; ID 2 (teks biasa) tampil normal.*

![Keadaan aman: alasan cuti ID 3 tampil sebagai teks mentah](assets/APPSEC-003_02_fixed.png)

*Gambar 2. Keadaan aman (`main`): data yang sama tampil sebagai teks mentah `<b>inert-test</b>`.*

## 4. Dampak

**Integritas dan kerahasiaan (potensial):** penyerang berstatus karyawan dapat menyisipkan markup ke halaman yang dibuka HR. Pada lab ini hanya injeksi HTML yang **terbukti**. Dampak yang lebih besar, misalnya skrip yang berjalan dalam sesi HR, bergantung pada apakah Content Security Policy aplikasi (`default-src 'self'`) memblokir skrip inline. Hal itu **belum diuji**, sehingga tidak boleh diklaim terjadi atau tidak terjadi. Pembaca korbannya HR, role dengan hak lebih tinggi daripada pengisi, sehingga perubahan cakupan (scope change) wajar dipertimbangkan.

## 5. Akar masalah

Berkas `app/templates/leave_list.html`, kolom Alasan. Filter `|safe` menonaktifkan autoescape Jinja untuk nilai yang berasal dari pengguna.

| Keadaan | Template |
|---|---|
| Rentan | `<td>{{ leave.reason\|safe }}</td>` |
| Aman | `<td>{{ leave.reason }}</td>` |

Jinja secara bawaan mengubah `<` menjadi `&lt;`. Filter `|safe` berarti "percaya isi ini", yang hanya pantas dipakai untuk HTML yang dibuat oleh aplikasi sendiri, bukan input pengguna.

## 6. Severity

| Faktor | Nilai |
|---|---|
| CVSS v3.1 | `AV:N/AC:L/PR:L/UI:R/S:C/C:L/I:L/A:N` → **5.4 (Medium)** |
| Catatan skor | Dihitung manual; verifikasi ulang dengan kalkulator FIRST. Skor mengasumsikan dampak terbatas karena eksekusi skrip belum dibuktikan |
| Reachability | Setiap alasan cuti yang diisi karyawan dirender untuk HR |
| Exposure | Semua HR; pengisi cukup akun employee biasa |
| Confidence | Tinggi untuk injeksi HTML (tes merah dan tampilan); belum ada bukti eksekusi skrip |

## 7. Remediasi

Menghapus `|safe` sehingga autoescape Jinja berlaku. Perbaikan sudah ada pada `main`. Branch `lab/vulnerable` tetap lokal, tidak di-push, dan tidak pernah dideploy.

## 8. Regression test dan retest

| Pemeriksaan | Commit rentan `a1bd0cd` | Commit aman `main` |
|---|---|---|
| `test_leave_reason_is_escaped_in_hr_list` | **FAILED** | PASSED |
| Tampilan `<b>inert-test</b>` di `/admin/leaves` oleh `lab_hr` | Tebal (tag dieksekusi) | Teks mentah |

Tes ini ditambahkan ke `main` terlebih dahulu (commit `34c8ea7`) sebagai alat ukur, lalu dibawa ke branch lab sebelum template dirusak. Tanggal close: 9 Desember 2026 (waktu lokal).

## 9. Risiko residual dan keterbatasan

- Eksekusi skrip dan efektivitas CSP terhadap payload inline **belum diuji**. Hasil itu menentukan severity sebenarnya.
- Perbaikan mengandalkan autoescape bawaan. Tes saat ini hanya mencakup tampilan Daftar Cuti HR; halaman lain yang menampilkan alasan cuti (misalnya Cuti Saya) tidak dilindungi tes sendiri.
- Tidak ada validasi panjang atau karakter pada kolom alasan sebagai lapisan tambahan (defense in depth).
- Skor CVSS adalah perkiraan; sampel pengujian satu pengisi dan satu pembaca pada data sintetis.