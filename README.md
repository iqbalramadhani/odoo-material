# Odoo Material Registration

Module Odoo 14 untuk mencatat **material** yang akan dijual, lengkap dengan
tampilan web (menu, list, form, search), validasi bisnis, hak akses, unit test,
dan REST API sederhana.

Dijalankan dengan **Docker Compose** (Odoo 14 + PostgreSQL 13), jadi tidak perlu
install Odoo di komputer.

---

## Teknologi

| Komponen | Versi |
|---|---|
| Odoo | 14.0 (`odoo:14`) |
| PostgreSQL | 13 (`postgres:13`) |
| Python | 3.7 (di dalam image) |
| Docker Compose | v2 |

---

## Prasyarat

- Docker Desktop (atau Docker Engine + Compose plugin) sudah terpasang dan berjalan.

Cek:

```bash
docker --version
docker compose version
```

---

## Menjalankan Project

```bash
# jalankan di background
docker compose up -d
```

Lalu buka browser:

```
http://localhost:8070
```

Saat pertama kali, buat database baru (mis. `odoo_test`) lalu install module
**Material Registration** (lihat bagian berikut).

Perintah berguna:

```bash
docker compose ps            # cek status container
docker compose logs -f web   # lihat log Odoo
docker compose down          # matikan (data tetap tersimpan di volume)
```

> Kredensial database default (`odoo` / `odoo`) hanya untuk pengembangan lokal.
> Jangan dipakai di production.

---

## Install / Upgrade Module

### Lewat UI
1. Login sebagai admin.
2. Aktifkan **Developer Mode**: `Settings → Activate the developer mode`.
3. Buka **Apps → Update Apps List**.
4. Cari **Material Registration** → **Install**.
5. Menu **Materials** akan muncul.

### Lewat CLI
```bash
# hentikan server dulu agar tidak bentrok saat update registry
docker compose stop web

# install / upgrade module
docker compose run --rm web -d odoo_test -u material --stop-after-init

# nyalakan lagi
docker compose start web
```

Ganti `-u material` menjadi `-i material` jika module belum pernah di-install.

Setelah mengubah kode Python, cukup restart:

```bash
docker compose restart web
```

---

## Struktur Project

```
odoo14-test/
├── addons/
│   └── material/                 # module custom
│       ├── __init__.py
│       ├── __manifest__.py       # metadata + daftar file data
│       ├── controllers/
│       │   ├── __init__.py
│       │   └── main.py           # REST API
│       ├── models/
│       │   ├── __init__.py
│       │   └── material.py       # model + validasi
│       ├── security/
│       │   └── ir.model.access.csv
│       ├── tests/
│       │   ├── __init__.py
│       │   └── test_material.py  # unit test
│       └── views/
│           └── material_views.xml  # view + action + menu
├── .vscode/                      # konfigurasi editor
├── docker-compose.yml
├── README.md
└── odoo-src/ (opsional, tidak di-commit)  # source Odoo untuk autocomplete
```

---

## Model `material.material`

Tabel database: `material_material`.

| Field | Tipe | Keterangan |
|---|---|---|
| `code` | Char | Kode material, wajib, unik |
| `name` | Char | Nama material, wajib |
| `material_type` | Selection | `fabric`, `jeans`, `cotton` |
| `buy_price` | Float | Harga beli, minimal `100` |
| `supplier_id` | Many2one `res.partner` | Supplier, wajib, `ondelete=restrict` |

Aturan bisnis:

- `buy_price < 100` → `ValidationError`.
- `code` duplikat → `ValidationError`.
- Field `required` divalidasi di UI dan database.

Hak akses: semua user internal (`base.group_user`) boleh
read / write / create / unlink.

---

## Diagram ERD

Relasi antar tabel digambarkan pada file [`Diagram ERD.png`](<Diagram ERD.png>):

![Diagram ERD](<Diagram ERD.png>)

Relasi: satu `res_partner` (supplier) dapat dipakai oleh banyak material melalui
field `supplier_id` (relasi **1 ke banyak** / one-to-many).

> Catatan: pada gambar, tabel material diberi nama `keda_material`. Di
> implementasi, nama tabelnya `material_material` (berasal dari
> `_name = 'material.material'`).

## REST API

Semua endpoint memakai `auth='user'`, artinya harus login dulu dan mengirim
session cookie.

### Login (ambil cookie)

```bash
curl -s -c cookies.txt -X POST http://localhost:8070/web/session/authenticate \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","method":"call","params":{"db":"odoo_test","login":"admin","password":"admin"}}'
```

### Daftar endpoint

| Method | Path | Tipe | Fungsi |
|---|---|---|---|
| GET | `/api/materials` | http | List material (filter `?material_type=`) |
| GET | `/api/materials/<id>` | http | Detail satu material |
| POST | `/api/materials` | json | Buat material |
| PUT | `/api/materials/<id>` | json | Update material |
| DELETE | `/api/materials/<id>` | http | Hapus material |

### Contoh

```bash
# list (semua)
curl -s -b cookies.txt http://localhost:8070/api/materials

# list dengan filter
curl -s -b cookies.txt "http://localhost:8070/api/materials?material_type=fabric"

# detail
curl -s -b cookies.txt http://localhost:8070/api/materials/1

# create (route type='json' -> pakai JSON-RPC)
curl -s -b cookies.txt -X POST http://localhost:8070/api/materials \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","method":"call","params":{"code":"MAT-003","name":"Kain Katun","material_type":"cotton","buy_price":150,"supplier_id":1}}'

# update
curl -s -b cookies.txt -X PUT http://localhost:8070/api/materials/1 \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","method":"call","params":{"buy_price":200}}'

# delete
curl -s -b cookies.txt -X DELETE http://localhost:8070/api/materials/1
```

Catatan validasi API:

- Semua field wajib harus diisi.
- `material_type` harus salah satu dari `fabric`, `jeans`, `cotton`.
- `buy_price` harus angka dan (lewat model) minimal `100`.
- `supplier_id` harus ID `res.partner` yang ada.

---

## Menjalankan Unit Test

Test ada di dua file:

- `addons/material/tests/test_material.py` — unit test model (create, validasi harga,
  field wajib, tipe invalid, kode unik, filter, update, delete).
- `addons/material/tests/test_api.py` — test REST API (create, list, detail,
  update, delete, dan semua validasi).

Gunakan database khusus test (mis. `material_unittest`) supaya data kerja tidak
terganggu. Test API memakai `HttpCase`, jadi **HTTP server harus aktif** (jangan
pakai `--no-http`). Jika server Odoo sedang berjalan di port 8069, pakai port lain
untuk test:

```bash
docker compose exec -T web odoo -d material_unittest -u material \
  --test-enable --test-tags /material --stop-after-init --log-level=test --http-port=8071
```

Hasil yang diharapkan:

```
0 failed, 0 error(s) of 30 tests
```

Jika database test belum ada, buat dulu lewat UI (`http://localhost:8070`)
atau:

```bash
docker compose exec -T web odoo -d material_unittest -i material --stop-after-init --no-http
```

---

## Autocomplete di VS Code (opsional)

Agar Pylance mengenali `from odoo import ...`, sediakan source Odoo secara lokal
(folder ini **tidak di-commit** karena besar):

```bash
# copy package odoo dari container
docker cp odoo14-test-web-1:/usr/lib/python3/dist-packages/odoo ./odoo-src

# buat symlink supaya bisa di-import sebagai `odoo`
ln -sfn odoo-src odoo
```

`.vscode/settings.json` sudah mengarahkan Pylance:

```json
{
    "python.analysis.extraPaths": ["."]
}
```

Reload VS Code (`Developer: Reload Window`) lalu coba `from odoo import models`.

---

## Lisensi

Module ini berlisensi **LGPL-3** (lihat `__manifest__.py`).
