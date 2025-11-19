from flask_restful import Resource
from models.category import Category, db
from flask import request, jsonify,  current_app as app
from models.product import Product,ProductSKU
from common.redis import RedisService
from common.minio_utils import generate_presigned_url

class CategoryList(Resource):
    def get(self):
        page = int(request.args.get('page', 1))
        size = int(request.args.get('size', 10))
    
        categories = Category.query.paginate(page=page, per_page=size)
        items = [{'id': c.id, 'name': c.name, 'sort': c.sort} for c in categories.items]

        return jsonify({
           'items': items,
           'total': categories.total
         })
    def post(self):
        data = request.get_json() or {}

        name = data.get('name')
        sort = data.get('sort')

        if not name:
           return {'success': False, 'message': '分类名称不能为空'}, 400
        if not sort:
           return {'success': False, 'message': '分类排序不能为空'}, 400
        
        # 检查 sort 是否重复
        existing = Category.query.filter_by(sort=sort).first()
        if existing:
           return {'success': False, 'message': f'排序 {sort} 已存在，请使用不同的数字'}, 400
    
        new_category = Category(name=name, sort=sort)

        try:
           db.session.add(new_category)
           db.session.commit()
           return {'success': True, 'data': new_category.to_dict()}, 201
        except Exception as e:
           db.session.rollback()
           return {'success': False, 'message': f'新增失败：{str(e)}'}, 500
class CategoryDelete(Resource):
    def delete(self, id):  #接收路径参数 id
        category = Category.query.get(id)
        if category:
            db.session.delete(category)
            db.session.commit()
            return jsonify({'message': '分类删除成功'})
        else:
            return jsonify({'message': '分类不存在'}), 404
    def put(self, id):
        data = request.get_json()
        category = Category.query.get(id)

        if not category:
            return {'success': False, 'message': '分类不存在'}, 404

        # 更新字段（可选更新）
        name = data.get('name', category.name)
        sort = int(data.get('sort', category.sort))
       # 检查 sort 是否重复，排除自己
        existing = Category.query.filter(Category.sort==sort, Category.id!=id).first()
        if existing:
         return {'success': False, 'message': f'排序 {sort} 已存在，请使用不同的数字'}, 400

        category.name = name
        category.sort = sort        

        try:
            db.session.commit()
            return {'success': True, 'data': category.to_dict()}
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': f'更新失败：{str(e)}'}, 500
        
class AppCategoryList(Resource):
    def get(self):
        categories = Category.query.order_by(Category.sort.asc()).all()
        data = [
        {"id": c.id, "name": c.name}
        for c in categories
        ]
        return jsonify({"success": True, "data": data})
class GetProductsByCategory(Resource):
    def get(self, category_id):
        # 查询指定分类下的商品
        products = Product.query.filter_by(category=category_id).all()

        data = []
        for product in products:
            product_images = None
            if product.file_path:
               product_images = generate_presigned_url(product.file_path)     
            # 处理 SKU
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
            # 组装返回数据
            product_dict = {
                'id': product.id,
                'name': product.name,
                'description': product.description,
                'product_images': product_images,
                'category_id': product.category,
                'skus': sku_list
            }
            data.append(product_dict)

        return jsonify({'success': True, 'data': data})