from flask_restful import Resource
from flask import jsonify
from models.product import db, ProductSpec, ProductParam,ProductSKU,Product,ProductTag
from sqlalchemy.exc import SQLAlchemyError
from flask import request
from common.minio_utils import generate_urls
from models.category import Category
#商品规格
class ProductSkuList(Resource):
    def get(self, product_id):
        """根据商品ID获取SKU列表"""
        try:
            # 查询商品是否存在
            product = Product.query.get(product_id)
            if not product:
                return {"success": False, "message": "商品不存在"}, 404

            # 查询该商品的所有 SKU
            skus = ProductSKU.query.filter_by(product_id=product_id).all()
            sku_list = []
            for sku in skus:
                sku_list.append({
                    "id": sku.id,
                    "spec_name": sku.spec_name,
                    "sku_code": sku.sku_code,
                    "price": float(sku.price),  # 转 float 避免 Decimal 序列化报错
                    "stock": sku.stock,
                })

            return {"success": True, "data": sku_list}, 200

        except SQLAlchemyError as e:
            db.session.rollback()
            return {"success": False, "message": str(e)}, 500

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

#商品参数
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

#商品详情
class ProductDetailResource(Resource):
    def post(self):
        """通过 POST 获取商品详情"""
        data = request.get_json()
        product_id = data.get("product_id")

        if not product_id:
            return {"message": "缺少 product_id"}, 400

        product = Product.query.get(product_id)
        if not product:
            return {'message': '商品不存在'}, 404

        # 查询商品标签
        tag_entries = ProductTag.query.filter_by(product_id=product.id).all()
        tag_list = [
            {
                'id': tag_entry.tag.id,
                'name': tag_entry.tag.name,
                'status': tag_entry.tag_status
            }
            for tag_entry in tag_entries if tag_entry.tag
        ]

        # 分类名称
        category_name = ''
        if product.category:
            category = Category.query.get(product.category)
            if category:
                category_name = category.name

        # 主图处理
        main_file_paths = [product.file_path] if product.file_path else []
        photos = generate_urls(main_file_paths)

        # 详情轮播图处理
        detail_images = product.detail_images or []
        detailUrls = generate_urls(detail_images)

        # SKU 列表
        skus = ProductSKU.query.filter_by(product_id=product.id).all()
        sku_list = [
            {
                'id': sku.id,
                'spec_name': sku.spec_name,
                'sku_code': sku.sku_code,
                'price': float(sku.price),
                'stock': sku.stock
            }
            for sku in skus
        ]

        # 返回结果
        return {
            'success': True,
            'product': {
                'id': product.id,
                'name': product.name,
                'category': category_name,
                'description': product.description,
                'photos': photos,
                'spec': product.spec,
                'params': product.params,
                'details': product.details,
                'detailImages': detailUrls,
                'tag': tag_list,
                'skus': sku_list
            }
        }, 200
