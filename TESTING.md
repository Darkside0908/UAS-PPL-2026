# Automated Functional Testing - DamnCRUD

Pengujian fungsional otomatis untuk aplikasi DamnCRUD (branch `uas2026`)
menggunakan **Python + Selenium WebDriver**, dieksekusi **paralel** dengan
**Pytest + pytest-xdist**, dan dijalankan pada pipeline **GitHub Actions**.

## Struktur

```
.github/workflows/ci.yml        pipeline CI/CD (lint -> functional test)
tests/conftest.py               fixture, page object, helper data uji
tests/test_tc04_create_contact.py    TC-04  Tambah kontak (data valid)
tests/test_tc05_create_validation.py TC-05  Validasi field wajib kosong
tests/test_tc07_update_contact.py    TC-07  Ubah data kontak
tests/test_tc09_delete_contact.py    TC-09  Hapus kontak + konfirmasi
tests/test_tc11_search_contact.py    TC-11  Pencarian kontak
requirements.txt                dependency Python
pytest.ini                      konfigurasi pytest & marker
docker-compose.test.yml         lingkungan uji lokal (opsional)
```

## Variabel lingkungan

| Variabel | Default | Keterangan |
|---|---|---|
| `BASE_URL` | `http://127.0.0.1:8080` | Alamat aplikasi yang diuji |
| `APP_USER` | `admin` | Username login |
| `APP_PASS` | `nimda666!` | Password login |
| `SELENIUM_REMOTE_URL` | *(kosong)* | Diisi bila memakai Selenium Grid |
| `SELENIUM_TIMEOUT` | `20` | Batas tunggu explicit wait (detik) |
| `ARTIFACT_DIR` | `artifacts` | Lokasi screenshot kegagalan |

## Menjalankan secara lokal

Prasyarat: PHP 8.2 + MariaDB/MySQL, Google Chrome, Python 3.11.

```bash
# 1. Siapkan database dari dump repository
mysql -uroot -proot123 < db/damncrud.sql

# 2. Samakan nama basis data pada konfigurasi koneksi
#    (functions.php menuliskan 'badcrud', dump membuat 'damncrud')
sed -i "s/'badcrud'/'damncrud'/" functions.php

# 3. Jalankan aplikasi (output_buffering wajib aktif, lihat bagian Temuan)
php -d output_buffering=4096 -S 127.0.0.1:8080 -t .

# 4. Install dependency & jalankan pengujian paralel
pip install -r requirements.txt
pytest -v -n 5 --dist loadfile --html=artifacts/report.html --self-contained-html
```

### Alternatif: lewat Docker

```bash
docker compose -f docker-compose.test.yml up -d
pip install -r requirements.txt
SELENIUM_REMOTE_URL=http://127.0.0.1:4444 BASE_URL=http://web:8080 \
  pytest -v -n 5 --dist loadfile
```

## Catatan eksekusi paralel

`-n 5 --dist loadfile` menempatkan setiap file test pada worker terpisah,
sehingga kelima test case berjalan bersamaan. Agar aman dari race condition:

* setiap test membuat datanya sendiri dengan token acak (`uuid4`), tidak
  memakai data bawaan `damncrud.sql`;
* verifikasi hasil selalu melalui kolom pencarian DataTables menggunakan token
  unik tersebut, bukan berdasarkan posisi baris;
* data uji dihapus kembali oleh fixture `contact_factory` setelah test selesai.

## Temuan pada aplikasi

| Berkas | Temuan |
|---|---|
| `functions.php` | Nama database `badcrud`, sedangkan dump membuat `damncrud`. Kredensial DB ditulis langsung di kode. |
| `login.php` | Nilai `username` digabung langsung ke query SQL (rawan SQL injection). |
| `login.php` | `session_start()` dan `header()` dipanggil setelah output HTML dikirim. Login gagal total bila `output_buffering` nonaktif (default PHP 8 CLI server). |
| `create.php` | Variabel `$id` dipakai sebelum didefinisikan pada `execute()`. |
| `update.php` | Tidak ada pengecekan sesi login; field `phone` selalu dirender `value=""` sehingga data lama tidak ikut terisi. |
