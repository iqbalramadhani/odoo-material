# -*- coding: utf-8 -*-
# ============================================================
# MANIFEST
# File ini adalah "daftar isi" sebuah module Odoo.
# Odoo membacanya saat module di-install atau di-upgrade.
# ============================================================
{
    # Nama module yang tampil di daftar Apps.
    'name': 'Material Registration',

    # Format versi: <versi_odoo>.<versi_module>  -> 14.0.1.0.0
    'version': '14.0.1.0.0',

    # Ringkasan singkat yang tampil di kartu Apps.
    'summary': 'Registrasi material yang akan dijual',

    # Module lain yang wajib terpasang lebih dulu.
    # 'base' adalah module inti Odoo (selalu ada).
    'depends': ['base'],

    # Daftar file yang dimuat Odoo saat install/upgrade.
    # URUTAN PENTING: hak akses dulu, baru view yang membutuhkannya.
    'data': [
        'security/ir.model.access.csv',   # hak akses (siapa boleh baca/tulis/hapus)
        'views/material_views.xml',       # view + action + menu
    ],

    'installable': True,   # module bisa di-install
    'application': True,   # tampil sebagai aplikasi di menu Apps
    'license': 'LGPL-3',
}
