from flask import request, jsonify
from flask_restful import Resource
from models.product import Product, db

class LinkProductSpec(Resource):
    def post(self):
        data = request.json
        product_id = data.get("product_id")
        spec_id = data.get("spec_id")

        if not product_id or not spec_id:
            return jsonify({"code": 400, "message": "缺少参数 product_id 或 spec_id"})

        # 查询商品
        product = Product.query.filter_by(id=product_id).first()
        if not product:
            return jsonify({"code": 404, "message": "商品不存在"})

        # 更新规格字段
        product.spec = spec_id
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "规格关联成功",
            "data": {"product_id": product_id, "spec": spec_id}
        })
