# File ini dieksekusi saat Odoo memuat module.
# Tujuannya agar folder `models` ikut dibaca,
# sehingga class model di dalamnya terdaftar ke Odoo.
from . import models
from . import controllers