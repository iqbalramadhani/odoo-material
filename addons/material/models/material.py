# -*- coding: utf-8 -*-
# ============================================================
# MODEL
# Mendefinisikan BENTUK DATA dan ATURAN BISNIS.
# Class ini otomatis menjadi tabel `material_material` di PostgreSQL.
#
# Alur singkat saat user klik "Save":
#   browser -> RPC create() -> cek hak akses -> INSERT ke database
#   -> jalankan @api.constrains -> kalau lolos, data tersimpan.
# ============================================================

from odoo import fields, api, models          # komponen inti Odoo
from odoo.exceptions import ValidationError   # error yang tampil ke user


class Material (models.Model):
    # _name        : nama teknis model. Dipakai di XML, CSV, dan RPC.
    #                Titik diganti underscore saat jadi nama tabel -> material_material.
    _name = 'material.material'

    # _description : label model (tampil di beberapa tempat / log).
    _description = 'Material'

    # _order       : urutan default saat daftar ditampilkan (ORDER BY code).
    _order = 'code'

    # --------------------------------------------------------
    # FIELD = kolom tabel
    # --------------------------------------------------------

    # Char : teks pendek. Argumen pertama = label yang tampil di UI.
    # required=True : wajib diisi (divalidasi UI + database).
    # copy=True     : ikut tersalin saat record di-"Duplicate".
    code = fields.Char('Material Code', required=True, copy=True)
    name = fields.Char('Material Name', required=True)

    # Selection : dropdown.
    # Format pasangan: (value_yang_disimpan, label_yang_ditampilkan).
    material_type = fields.Selection([
        ('fabric', 'Fabric'),    # value ini yang harus dipakai di domain filter
        ('jeans', 'Jeans'),
        ('cotton', 'Cotton')
    ], string='Material Type', required=True)

    # Float : angka desimal. digits=(16,2) = maks 16 digit, 2 di belakang koma.
    buy_price = fields.Float('Material Buy Price', required=True, digits=(16, 2))

    # Many2one : relasi "banyak ke satu".
    # supplier_id menyimpan ID record res.partner (tabel res_partner).
    # ondelete='restrict' : partner tidak boleh dihapus selama masih dipakai di sini.
    supplier_id = fields.Many2one(
        'res.partner', string='Related Supplier',
        required=True, ondelete='restrict'
    )

    # --------------------------------------------------------
    # CONSTRAINT = aturan bisnis.
    # Dijalankan SETELAH create()/write(), bukan sebelum.
    # Kalau raise ValidationError -> transaksi dibatalkan (rollback).
    # --------------------------------------------------------

    @api.constrains('buy_price')   # dipicu setiap buy_price diisi/diubah
    def _check_buy_price(self):
        # self = recordset berisi record yang baru dibuat/diubah.
        for rec in self:
            if rec.buy_price < 100:
                raise ValidationError('Material Buy Price tidak boleh kurang dai 100')

    @api.constrains('code')        # dipicu setiap code diisi/diubah
    def _check_code_unique(self):
        for rec in self:
            # Cari record LAIN yang code-nya sama.
            # ('id', '!=', rec.id) -> jangan menghitung record ini sendiri.
            if self.search_count([('code', '=', rec.code), ('id', '!=', rec.id)]):
                raise ValidationError('Material Code harus unik')
