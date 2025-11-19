from flask_restful import Resource
from flask import jsonify
from models.product import db, ProductSpec, ProductParam
from sqlalchemy.exc import SQLAlchemyError
from flask import request

# ---------------- 商品规格 ----------------
class ProductSpecList(Resource):
    def get(self):
        specs = ProductSpec.query.all()
        return [s.to_dict() for s in specs]

    def post(self, product_id):
        data = request.json
        spec = ProductSpec(
            product_id=product_id,
            spec_name=data['spec_name'],
            price=data['price'],
            stock=data.get('stock', 0),
            unit=data.get('unit')
        )
        db.session.add(spec)
        db.session.commit()
        return {"message": "规格添加成功", "id": spec.id}, 201

# ---------------- 商品参数 ----------------
class ProductParamList(Resource):
    def get(self, product_id):
        params = ProductParam.query.filter_by(product_id=product_id).all()
        return [p.to_dict() for p in params]

    def post(self, product_id):
        data = request.json
        param = ProductParam(
            product_id=product_id,
            param_name=data['param_name'],
            param_value=data['param_value']
        )
        db.session.add(param)
        db.session.commit()
        return {"message": "参数添加成功", "id": param.id}, 201