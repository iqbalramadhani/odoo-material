import json

from odoo import http
from odoo.http import request, Response
from odoo.exceptions import ValidationError

MATERIAL_TYPES  = ('fabric','jeans','cotton')
REQUIRED_FIELDS = ('code','name','material_type','buy_price','supplier_id')

def get_json_body():
    try:
        return json.loads(request.httprequest.data or '{}')
    except ValueError:
        return None


def validate_payload(vals):

    if not isinstance(vals, dict):
        return 'Body harus berupa objek JSON'

    missing = [f for f in REQUIRED_FIELDS if vals.get(f) in (None, '')]

    if missing:
        return 'Field wajib diisi: %s' % ', '.join(missing)

    if vals['material_type'] not in MATERIAL_TYPES:
        return 'material_type harus salah satu dari fabric, jeans atau cotton'

    if not isinstance(vals['buy_price'],(int,float)):
        return 'buy_price harus berupa angka'

    supplier = request.env['res.partner'].browse(vals['supplier_id']).exists()

    if not supplier:
        return 'supplier_id tidak ditemukan'

    return None

def validate_update(vals):
    if not isinstance(vals, dict):
        return 'Body harus berupa objek JSON'

    allowed = {k : v for k,v in vals.items() if k in REQUIRED_FIELDS}

    if not allowed:
        return 'Field yang boleh di isi %s' % ', '.join(REQUIRED_FIELDS)

    empty = [f for f, v in allowed.items() if v in (None, '')]

    if empty:
        return 'Field tidak boleh kosong : %s' % ', '.join(empty)

    if 'material_type' in allowed and allowed['material_type'] not in MATERIAL_TYPES:
        return 'material_type harus salah satu dari : fabric, jeans, cotton'

    
    if 'buy_price' in allowed and not isinstance(allowed['buy_price'], (int, float)):
        return 'buy_price harus berupa angka ini'

    if 'supplier_id' in allowed:
        if not request.env['res.partner'].browse(allowed['supplier_id']).exists():
            return 'supplier_id tidak ditemukan'

    return None

def json_response(data, status=200):
    return Response(
        json.dumps(data),
        status=status,
        content_type='application/json',
    )


def serialize(rec):
    return {
        'id': rec.id,
        'code': rec.code,
        'name': rec.name,
        'material_type': rec.material_type,
        'buy_price': rec.buy_price,
        'supplier_id': rec.supplier_id.id,
        'supplier_name': rec.supplier_id.name,
    }

class MaterialController(http.Controller):

    @http.route('/api/materials', type='http', auth='user', methods=['GET'], csrf=False)
    def list_materials(self, material_type=None, **kw):
        domain = []
        if material_type:
            if material_type not in MATERIAL_TYPES:
                return json_response(
                    {'error':'material_type harus bertipe : fabric,jeans, cotton'},
                    400
                )

            domain.append(('material_type','=',material_type))

        records = request.env['material.material'].search(domain)

        return json_response({
            'count':len(records),
            'data': [serialize(r) for r in records]
        })

    @http.route('/api/materials/<int:material_id>', type='http', auth='user', methods=['GET'], csrf=False)
    def get_material(self, material_id, **kw):
        rec = request.env['material.material'].browse(material_id).exists()

        if not rec :
            return json_response({'error':'Material tidak ditemukan'},404)

        return json_response({'data':serialize(rec)})

    @http.route('/api/materials', type='json', auth='user', methods=['POST'], csrf=False)
    def create_material(self, **kw):
        vals = request.jsonrequest
        error = validate_payload(vals)

        if error:
            return {'status': 400, 'error': error}


        try:
            with request.env.cr.savepoint():
                rec = request.env['material.material'].create(
                    {f: vals[f] for f in REQUIRED_FIELDS}
                )
        except ValidationError as e:
            return {'status': 400, 'error': e.args[0]}

        return {'status': 201, 'data': serialize(rec)}

    @http.route('/api/materials/<int:material_id>', type='json', auth='user', methods=['PUT'], csrf=False)
    def update_material(sefl, material_id, **kw):
        rec = request.env['material.material'].browse(material_id).exists()

        if not rec:
            return {'status': 404, 'error':'Material tidak ditemukan'}

        vals = request.jsonrequest
        error = validate_update(vals)

        if error:
            return {'status':400, 'error': error}

        allowed = {k: v for k, v in vals.items() if k in REQUIRED_FIELDS}

        try:
            with request.env.cr.savepoint():
                rec.write(allowed)
        except ValidationError as e:
            return {'status':400, 'error': e.args[0]}

        return {'status':200,'data':serialize(rec)}

    @http.route('/api/materials/<int:material_id>', type='http', auth='user', methods=['DELETE'], csrf=False)
    def delete_material(self, material_id, **k):
        rec = request.env['material.material'].browse(material_id).exists()
        if not rec:
            return json_response({'error': 'Material tidak ditemukan'}, 404)

        rec.unlink()
        return json_response({'message': 'Material berhasil dihapus'})

