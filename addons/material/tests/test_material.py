from psycopg2 import IntegrityError

from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase
from odoo.tools import mute_logger

class TestMaterialModel(TransactionCase):

    def setUp(self):
        super().setUp()

        self.Material = self.env['material.material']
        self.supplier = self.env['res.partner'].create({'name':'Supplier Test'})
        self.vals = {
            'code' : 'MAT-001',
            'name' : 'Kain Katun',
            'material_type' : 'cotton',
            'buy_price' : 150.0,
            'supplier_id' : self.supplier.id
        }

    # ---------- CREATE ----------
    def test_create_valid(self):
        rec = self.Material.create(self.vals)
        self.assertEqual(rec.code, 'MAT-001')
        self.assertEqual(rec.material_type, 'cotton')
        self.assertEqual(rec.supplier_id, self.supplier)

    def test_all_material_types_allowed(self):
        for i, mtype in enumerate(('fabric', 'jeans', 'cotton')):
            self.vals.update(code='MAT-T%s' % i, material_type=mtype)
            rec = self.Material.create(self.vals)
            self.assertEqual(rec.material_type, mtype)

    # ---------- VALIDASI HARGA ----------
    def test_price_below_100_rejected(self):
        self.vals['buy_price'] = 99.99
        with self.assertRaises(ValidationError):
            self.Material.create(self.vals)

    def test_price_exactly_100_allowed(self):
        self.vals['buy_price'] = 100
        rec = self.Material.create(self.vals)
        self.assertEqual(rec.buy_price, 100)

    # ---------- FIELD WAJIB ----------
    @mute_logger('odoo.sql_db')
    def test_required_fields(self):
        for field in ('code', 'name', 'material_type', 'buy_price', 'supplier_id'):
            vals = dict(self.vals)
            del vals[field]
            with self.subTest(field=field):
                with self.assertRaises((IntegrityError, ValidationError)):
                    # savepoint: batalkan hanya percobaan ini,
                    # supaya error NOT NULL tidak membuat seluruh transaksi test aborted
                    with self.cr.savepoint():
                        self.Material.create(vals)

    def test_invalid_material_type_rejected(self):
        self.vals['material_type'] = 'silk'
        with self.assertRaises(ValueError):
            self.Material.create(self.vals)

    # ---------- KODE UNIK ----------
    def test_code_must_be_unique(self):
        self.Material.create(self.vals)
        with self.assertRaises(ValidationError):
            self.Material.create(self.vals)

    # ---------- READ + FILTER ----------
    def test_filter_by_material_type(self):
        self.Material.create(self.vals)                       # cotton
        self.vals.update(code='MAT-002', material_type='jeans')
        self.Material.create(self.vals)                       # jeans

        jeans = self.Material.search([('material_type', '=', 'jeans')])
        self.assertEqual(len(jeans), 1)
        self.assertEqual(jeans.code, 'MAT-002')

    # ---------- UPDATE ----------
    def test_update_material(self):
        rec = self.Material.create(self.vals)
        rec.write({'name': 'Kain Baru', 'buy_price': 200})
        self.assertEqual(rec.name, 'Kain Baru')
        self.assertEqual(rec.buy_price, 200)

    def test_update_price_below_100_rejected(self):
        rec = self.Material.create(self.vals)
        with self.assertRaises(ValidationError):
            rec.write({'buy_price': 10})

    # ---------- DELETE ----------
    def test_delete_material(self):
        rec = self.Material.create(self.vals)
        rec_id = rec.id
        rec.unlink()
        self.assertFalse(self.Material.browse(rec_id).exists())