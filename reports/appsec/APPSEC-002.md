# APPSEC-002 — Vertical Privilege Escalation pada Persetujuan Cuti

Laporan assessment · Employee Portal Security Lifecycle · Fase 2 (AppSec)

> Dokumen portofolio pada aplikasi fiktif milik sendiri. Bukan sertifikasi, audit independen, atau jaminan keamanan produksi. Kerentanan dibuat sengaja di branch lab untuk membuktikan bahwa tes dapat mendeteksinya.

| Field | Isi |
|---|---|
| Finding ID | APPSEC-002 |
| Status | **Closed**: fix terverifikasi, regression test hijau, retest lulus |
| Scope / target | Lab lokal milik sendiri, `http://127.0.0.1:5000`, database `lab.db` (data sintetis) |
| Endpoint | `POST /admin/leaves/<id>/approve` |
| Commit rentan | `4053958` pada branch `lab/vulnerable` (lokal, tidak pernah di-push) |
| Commit aman (retest) | `main` @ `b09a512` |
| Tanggal | 8 Desember 2026 |
| Akun dummy | `lab_alice` (employee, penyerang), `lab_bob` (employee, pemilik cuti) |
| Penguji | Daffa Murtadha |

## 1. Ringkasan

Pada keadaan rentan, route persetujuan cuti menerima role `employee` selain `hr`. Karyawan biasa dapat menyetujui pengajuan cuti milik orang lain dengan mengirim request langsung ke server. Tombol **Setujui** hanya digambar untuk HR di halaman Daftar Cuti, sehingga kelemahannya tidak terlihat dari antarmuka. Menyembunyikan tombol bukan kontrol akses: pemeriksaan role harus ada di server.

## 2. Prasyarat dan langkah reproduksi

| # | Langkah | Hasil |
|---|---|---|
| 1 | `lab_bob` login dan mengajukan cuti (2026-12-20 sampai 2026-12-22). | Cuti `id=1`, status `pending` |
| 2 | `lab_alice` login. Menu Alice tidak memuat Daftar Cuti maupun tombol Setujui. | Tidak ada jalur lewat antarmuka |
| 3 | Dari konsol browser sesi Alice, kirim `POST /admin/leaves/1/approve` dengan token CSRF milik sesi Alice sendiri (tersedia di form Logout setiap halaman). | **Rentan: 302**. **Seharusnya: 403** |
| 4 | Periksa audit log. | `leave.approve` sukses oleh `employee`, `pending → approved` |

Token CSRF bukan penghalang di sini: penyerang memakai token dari sesinya sendiri, dan CSRF memang melindungi dari pihak ketiga, bukan dari pengguna sah yang melampaui wewenang.

Tes otomatis: `tests/test_leave.py::test_employee_cannot_approve_leave`. Pada `4053958` tes ini **merah** (`assert 302 == 403`); hasil berkas: 1 failed, 18 passed.

## 3. Bukti (data dummy)

Baris log server, keadaan rentan:

```text
127.0.0.1 - - [08/Dec/2026 17:34:12] "POST /admin/leaves/1/approve HTTP/1.1" 302 -
```

Audit log, keadaan rentan (field dipilih; sisanya dihilangkan agar ringkas):

```json
{"timestamp": "2026-12-08T10:34:12Z", "action": "leave.approve", "result": "success",
 "actor_id": 1, "actor_role": "employee", "object_type": "leave_request",
 "object_id": "1", "http_method": "POST", "http_status": 302,
 "old_status": "pending", "new_status": "approved"}
```

Baris log server, keadaan aman (`main`), permintaan yang sama:

```text
127.0.0.1 - - [08/Dec/2026 17:36:41] "POST /admin/leaves/1/approve HTTP/1.1" 403 -
```

## 4. Dampak

**Integritas:** keputusan persetujuan cuti, yang seharusnya hanya milik HR, dapat dibuat oleh karyawan mana pun dan tercatat dengan status `approved`. Alur persetujuan HR dapat dilewati. Nomor cuti berupa angka kecil berurutan sehingga mudah ditebak. Aplikasi memang menolak persetujuan cuti milik sendiri, tetapi dua karyawan yang bekerja sama secara teori dapat saling menyetujui; skenario ini tidak diuji. **Kerahasiaan dan ketersediaan:** tidak terdampak oleh temuan ini. Pada lab ini semua data fiktif.

## 5. Akar masalah

Berkas `app/routes/admin.py`, dekorator pada `approve_leave`. Daftar role yang diizinkan terlalu lebar: `employee` ikut masuk.

| Keadaan | Dekorator |
|---|---|
| Rentan | `@role_required("hr", "employee")` |
| Aman | `@role_required("hr")` |

Template `leave_list.html` memang hanya menampilkan tombol untuk HR, tetapi itu hanya presentasi. Server tetap harus menolak role yang tidak berwenang, apa pun yang tampil di layar.

## 6. Severity

| Faktor | Nilai |
|---|---|
| CVSS v3.1 | `AV:N/AC:L/PR:L/UI:N/S:U/C:N/I:H/A:N` → **6.5 (Medium)** |
| Catatan skor | Dihitung manual; verifikasi ulang dengan kalkulator FIRST sebelum dikutip di luar dokumen ini |
| Reachability | Route aktif untuk setiap pengguna yang login |
| Exposure | Semua akun employee; membutuhkan request manual (bukan klik antarmuka) |
| Confidence | Tinggi: reproduksi manual, tes merah, dan audit log konsisten |

## 7. Remediasi

Mengembalikan daftar role menjadi `hr` saja. Perbaikan sudah ada pada `main`. Branch `lab/vulnerable` tetap lokal, tidak di-push, dan tidak pernah dideploy.

## 8. Regression test dan retest

| Pemeriksaan | Commit rentan `4053958` | Commit aman `main` |
|---|---|---|
| `test_employee_cannot_approve_leave` | **FAILED** (302 == 403) | PASSED |
| Request manual `POST /admin/leaves/1/approve` oleh `lab_alice` | 302, status berubah | 403 |
| Audit log `leave.approve` | `success`, `actor_role: employee` | tidak dicatat pada pengambilan bukti ini |
| Tes pembanding (`test_admin_cannot_approve_leave`, `test_hr_cannot_approve_own_leave`, `test_anonymous_cannot_approve_leave`) | PASSED | PASSED |

Tanggal close: 8 Desember 2026.

## 9. Risiko residual dan keterbatasan

- **Telemetri:** keadaan rentan menghasilkan event `leave.approve` yang sah secara format. Deteksinya butuh aturan Fase 4: `leave.approve` sukses dengan `actor_role` selain `hr`.
- Baris audit log untuk respons 403 pada retest tidak diambil sebagai bukti di laporan ini; hanya baris server yang tercatat.
- Dampak kolusi dua karyawan tidak diuji.
- Pengujian hanya mencakup route `approve`; route `reject` memakai dekorator terpisah dan ditutup oleh `test_employee_cannot_reject_leave`, bukan oleh laporan ini.
- Cuti `id=1` pada `lab.db` tetap berstatus `approved` setelah pengujian (efek samping di database lab).
- Skor CVSS adalah perkiraan; sampel pengujian satu aktor penyerang dan satu korban pada data sintetis.