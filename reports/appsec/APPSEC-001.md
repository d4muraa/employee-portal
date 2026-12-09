# APPSEC-001 — Broken Object Level Authorization pada Detail Slip Gaji

Laporan assessment · Employee Portal Security Lifecycle · Fase 2 (AppSec)

> Dokumen portofolio pada aplikasi fiktif milik sendiri. Bukan sertifikasi, audit independen, atau jaminan keamanan produksi. Kerentanan dibuat sengaja di branch lab untuk membuktikan bahwa tes dapat mendeteksinya.

| Field | Isi |
|---|---|
| Finding ID | APPSEC-001 |
| Status | **Closed**: fix terverifikasi, regression test hijau, retest lulus |
| Scope / target | Lab lokal milik sendiri, `http://127.0.0.1:5000`, database `lab.db` (data sintetis) |
| Commit rentan | `c15c241` pada branch `lab/vulnerable` (lokal, tidak pernah di-push) |
| Commit aman (retest) | `main` @ `b09a512` |
| Tanggal | 8 Desember 2026 |
| Akun dummy | `lab_alice` (employee), `lab_bob` (employee) |
| Penguji | Daffa Murtadha |

## 1. Ringkasan

Pada keadaan rentan, route `GET /payslip/<id>` mengambil slip gaji hanya berdasarkan nomor slip, tanpa memeriksa siapa pemiliknya. Pengguna yang sudah login dengan role *employee* dapat membaca slip gaji karyawan lain dengan mengganti angka di URL. Autentikasi tetap berfungsi, tetapi otorisasi tingkat objek hilang.

## 2. Prasyarat dan langkah reproduksi

| # | Langkah | Hasil |
|---|---|---|
| 1 | Siapkan `lab.db`: slip id=1 milik `lab_alice` (nominal dummy 1111111), slip id=2 milik `lab_bob` (2222222). | Data siap |
| 2 | Login sebagai `lab_alice`, buka `/payslip/1` (milik sendiri). | 200, sesuai harapan |
| 3 | Ubah URL menjadi `/payslip/2` (milik `lab_bob`). | **Rentan: 200** dan menampilkan nominal 2222222. **Seharusnya: 404** |

Tes otomatis: `tests/test_idor.py::test_employee_cannot_read_other_payslip`. Pada `c15c241` tes ini **merah** (`assert 200 == 404`); hasil berkas: 1 failed, 5 passed.

## 3. Bukti (data dummy)

![Keadaan rentan: lab_alice membuka /payslip/2](assets/APPSEC-001_01_vulnerable_alice-reads-bob.png)

*Gambar 1. Keadaan rentan: `lab_alice (employee)` membuka `/payslip/2` dan melihat `Payslip 2026-11: 2222222`, milik `lab_bob`.*

Audit log, keadaan rentan (field dipilih; sisanya dihilangkan agar ringkas):

```json
{"timestamp": "2026-12-08T10:12:38Z", "action": "payslip.read", "result": "success",
 "actor_id": 1, "actor_role": "employee", "object_type": "payslip",
 "object_id": "2", "http_status": 200}
```

![Keadaan aman: permintaan yang sama dijawab 404](assets/APPSEC-001_02_fixed_alice-gets-404.png)

*Gambar 2. Keadaan aman (`main`): permintaan yang sama dijawab 404.*

Audit log, keadaan aman:

```json
{"timestamp": "2026-12-08T10:19:33Z", "action": "payslip.read", "result": "denied",
 "actor_id": 1, "actor_role": "employee", "object_type": "payslip",
 "object_id": "2", "reason_code": "not_found_or_not_owner", "http_status": 404}
```

## 4. Dampak

**Kerahasiaan:** nominal slip gaji (data kelas *Restricted*) milik semua karyawan dapat dibaca oleh role employee mana pun. Nomor slip berurutan sehingga memudahkan enumerasi. **Integritas dan ketersediaan:** tidak terdampak. Pada lab ini semua data fiktif; dampak nyata hanya berlaku bila pola yang sama muncul di sistem sungguhan.

## 5. Akar masalah

Berkas `app/routes/employee.py`, fungsi `payslip()`. Query hanya menyaring berdasarkan nomor slip, tanpa syarat pemilik. `@login_required` membuktikan *siapa* penggunanya, tetapi tidak menjawab *objek mana* yang boleh ia akses.

| Keadaan | Query |
|---|---|
| Rentan | `Payslip.query.filter_by(id=payslip_id).first()` |
| Aman | `Payslip.query.filter_by(id=payslip_id, user_id=current_user.id).first()` |

Hasil kosong dijawab 404, sehingga server tidak membedakan "slip tidak ada" dari "slip bukan milikmu". ID acak atau sulit ditebak bukan pengganti pemeriksaan ini.

## 6. Severity

| Faktor | Nilai |
|---|---|
| CVSS v3.1 | `AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N` → **6.5 (Medium)** |
| Catatan skor | Dihitung manual; verifikasi ulang dengan kalkulator FIRST sebelum dikutip di luar dokumen ini |
| Reachability | Route aktif untuk setiap pengguna yang login |
| Exposure | Semua akun yang dapat login; tidak perlu interaksi pengguna lain |
| Confidence | Tinggi: reproduksi manual, tes merah, dan audit log konsisten |

## 7. Remediasi

Menambahkan kembali syarat pemilik pada query (lihat bagian 5). Perbaikan sudah ada pada `main`. Branch `lab/vulnerable` tetap lokal, tidak di-push, dan tidak pernah dideploy.

## 8. Regression test dan retest

| Pemeriksaan | Commit rentan `c15c241` | Commit aman `main` |
|---|---|---|
| `test_employee_cannot_read_other_payslip` | **FAILED** (200 == 404) | PASSED |
| Permintaan manual `/payslip/2` oleh `lab_alice` | 200, nominal bocor | 404 |
| Audit log `payslip.read` | `success` | `denied` (`not_found_or_not_owner`) |
| Akses slip sendiri (`test_employee_can_read_own_payslip`) | PASSED | PASSED |

Tanggal close: 8 Desember 2026. Retest dilakukan ulang dengan data dan akun yang sama pada `lab.db`.

## 9. Risiko residual dan keterbatasan

- **Telemetri:** pada keadaan rentan, log tidak memuat relasi pemilik, sehingga akses sah (slip sendiri) dan akses lintas pemilik tampak sama-sama `success`. Ini celah deteksi untuk Fase 4.
- Temuan ini hanya mencakup route `/payslip/<id>`. Objek lain (profil, cuti) ditutup oleh tes terpisah, bukan oleh laporan ini.
- Pembatasan laju untuk pola enumerasi nomor slip belum diuji.
- Skor CVSS adalah perkiraan; sampel pengujian satu aktor penyerang dan satu korban pada data sintetis.