# resources/app_product.py
from flask import request
from flask_restful import Resource
from models.product import db, Product, ProductSKU
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload
from flask import jsonify, current_app as app
from flask_jwt_extended import jwt_required
from common.minio_utils import generate_presigned_url
from common.redis import RedisService

class AppProductList(Resource):
    # 获取商品列表
    def get(self):
        try:
            products  = Product.query.all()
            product_list = []

            for product in products:
                product_images = None
                if product.file_path:
                   product_images = generate_presigned_url(product.file_path)
                # 查询 SKU 表中所有与该商品关联的 SKU
                skus = ProductSKU.query.filter_by(product_id=product.id).all()
                sku_list = []
                for sku in skus:
                    sku_list.append({
                        "id": sku.id,
                        "spec_name": sku.spec_name,
                        "sku_code": sku.sku_code,
                        "price": float(sku.price),
                        "stock": sku.stock
                    })
                product_data = {
                  'id': product.id,
                   'name': product.name,
                   'product_images': product_images,
                   'params': product.params,
                   'description': product.description,
                   'category': product.category,
                   'details': product.details,
                   "skus": sku_list,
                }
                product_list.append(product_data)

            return jsonify({
                'total': len(product_list),
                'products': product_list
            })

        except SQLAlchemyError as e:
            return {'message': str(e)}, 500
