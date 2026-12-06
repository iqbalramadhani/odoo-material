import json

from odoo.tests.common import HOST, HttpCase, tagged
from odoo.tools import config


@tagged('post_install', '-at_install')
class TestMaterialApi(HttpCase):

    def setUp(self):
        super().setUp()
        self.Material = self.env['material.material']
        self.supplier = self.env['res.partner'].create({'name': 'Supplier API'})
        self.payload = {
            'code': 'MAT-001',
            'name': 'Kain Katun',
            'material_type': 'cotton',
            'buy_price': 150,
            'supplier_id': self.supplier.id,
        }
        self.authenticate('admin', 'admin')

    # ---------- helper ----------
    def _url(self, path):
        # Odoo 14 tidak menyediakan self.base_url(); bangun manual dari HOST + http_port.
        return 'http://%s:%s%s' % (HOST, config['http_port'], path)

    def _get(self, path):
        return self.opener.get(self._url(path))

    def _create(self, payload=None):
        """POST (type json). Return isi result: {'status':..., 'data'/'error':...}"""
        r = self.opener.post(
            self._url('/api/materials'),
            data=json.dumps(payload if payload is not None else self.payload),
            headers={'Content-Type': 'application/json'})
        return r.json()['result']

    def _update(self, material_id, payload):
        """PUT (type json). Kalau gaya PUT berubah, ubah hanya fungsi ini."""
        r = self.opener.put(
            self._url('/api/materials/%s' % material_id),
            data=json.dumps(payload),
            headers={'Content-Type': 'application/json'})
        return r.json()['result']

    def _delete(self, material_id):
        """DELETE (type http). Return response asli."""
        return self.opener.delete(self._url('/api/materials/%s' % material_id))

    def _make(self, **override):
        """Buat material langsung lewat model (tanpa API)."""
        vals = dict(self.payload, **override)
        return self.Material.create(vals)

    # ---------- CREATE ----------
    def test_create_success(self):
        res = self._create()
        self.assertEqual(res['status'], 201)
        self.assertEqual(res['data']['code'], 'MAT-001')
        self.assertTrue(self.Material.search([('code', '=', 'MAT-001')]))

    def test_create_missing_field(self):
        del self.payload['name']
        res = self._create()
        self.assertEqual(res['status'], 400)
        self.assertIn('name', res['error'])

    def test_create_price_below_100(self):
        self.payload['buy_price'] = 50
        res = self._create()
        self.assertEqual(res['status'], 400)

    def test_create_price_exactly_100(self):
        self.payload['buy_price'] = 100
        self.assertEqual(self._create()['status'], 201)

    def test_create_invalid_type(self):
        self.payload['material_type'] = 'silk'
        self.assertEqual(self._create()['status'], 400)

    def test_create_unknown_supplier(self):
        self.payload['supplier_id'] = 99999999
        self.assertEqual(self._create()['status'], 400)

    def test_create_duplicate_code(self):
        self._make()
        self.assertEqual(self._create()['status'], 400)

    # ---------- READ ----------
    def test_list_all(self):
        self._make(code='MAT-001')
        self._make(code='MAT-002', material_type='jeans')
        r = self._get('/api/materials')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['count'], 2)

    def test_list_filter_by_type(self):
        self._make(code='MAT-001', material_type='cotton')
        self._make(code='MAT-002', material_type='jeans')
        r = self._get('/api/materials?material_type=jeans')
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body['count'], 1)
        self.assertEqual(body['data'][0]['material_type'], 'jeans')

    def test_list_filter_invalid_type(self):
        r = self._get('/api/materials?material_type=silk')
        self.assertEqual(r.status_code, 400)

    def test_get_one(self):
        rec = self._make()
        r = self._get('/api/materials/%s' % rec.id)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['data']['code'], 'MAT-001')

    def test_get_one_not_found(self):
        r = self._get('/api/materials/99999999')
        self.assertEqual(r.status_code, 404)

    # ---------- UPDATE ----------
    def test_update_success(self):
        rec = self._make()
        res = self._update(rec.id, {'name': 'Kain Baru', 'buy_price': 200})
        self.assertEqual(res['status'], 200)
        rec.invalidate_cache()
        self.assertEqual(rec.name, 'Kain Baru')
        self.assertEqual(rec.buy_price, 200)

    def test_update_price_below_100(self):
        rec = self._make()
        res = self._update(rec.id, {'buy_price': 10})
        self.assertEqual(res['status'], 400)
        rec.invalidate_cache()
        self.assertEqual(rec.buy_price, 150)

    def test_update_empty_name(self):
        rec = self._make()
        self.assertEqual(self._update(rec.id, {'name': ''})['status'], 400)

    def test_update_empty_body(self):
        rec = self._make()
        self.assertEqual(self._update(rec.id, {})['status'], 400)

    def test_update_not_found(self):
        self.assertEqual(self._update(99999999, {'name': 'X'})['status'], 404)

    # ---------- DELETE ----------
    def test_delete_success(self):
        rec = self._make()
        rec_id = rec.id
        r = self._delete(rec_id)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(self.Material.browse(rec_id).exists())

    def test_delete_not_found(self):
        r = self._delete(99999999)
        self.assertEqual(r.status_code, 404)