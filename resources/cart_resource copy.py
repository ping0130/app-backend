from flask_restful import Resource
from flask import request, jsonify, current_app as app
from models.cart import db, CartItem
from models.product import ProductTag,ProductSKU
from models.login import User
from models.product import Product,Tags
from collections import defaultdict
from common.redis import RedisService
from common.minio_utils import generate_presigned_url

class ProductCartList(Resource):
    def get(self, user_id):
        # 验证用户是否存在
        user = User.query.get(user_id)
        if not user:
            return {"success": False, "message": "用户不存在"}, 400

        # 查询购物车
        cart_items = CartItem.query.filter_by(user_id=user_id).all()
        # 2. 提取所有商品 ID
        product_ids = list({ci.product_id for ci in cart_items})
        sku_ids = list({ci.sku_id  for ci in cart_items if getattr(ci, "sku_id", None)})
        # 3. 一次性连表查所有标签
        rows = (
            db.session.query(
                ProductTag.product_id,
                Tags.id.label("tag_id"),
                Tags.name.label("tag_name"),
                ProductTag.tag_status
            )
            .join(Tags, ProductTag.tag_id == Tags.id)
            .filter(ProductTag.product_id.in_(product_ids))
            .all()
        )
                # 4. 按商品 ID 分组
        tags_map = defaultdict(list)
        for product_id, tag_id, tag_name, tag_status in rows:
            tags_map[product_id].append({
                "id": tag_id,
                "name": tag_name,
                "status": tag_status
            })
        sku_map = {}
        if sku_ids:
           skus = ProductSKU.query.filter(ProductSKU.id.in_(sku_ids)).all()
           sku_map = {s.id: s for s in skus}
        # 5. 查询所有商品（一次性避免 N+1）
        products = Product.query.filter(Product.id.in_(product_ids)).all()
        product_map = {p.id: p for p in products}
                # 6. 拼装返回结果
        result = []
        for ci in cart_items:
            product = product_map.get(ci.product_id)
            if not product:
                continue
            # 找对应 SKU
            sku = sku_map.get(ci.sku_id) if getattr(ci, "sku_id", None) else None
            product_image = ""
            if product.file_path:
               cache_key = f"minio_url:{product.file_path}"
               cached_url = RedisService.get_data(cache_key)
               if cached_url:
                   product_image = cached_url
               else:
                   presigned_url = generate_presigned_url(app, product.file_path)
                   if presigned_url:
                      product_image = presigned_url
                      RedisService.store_data(cache_key, presigned_url, expire=3600)  # 可选过期时间
            result.append({
                "cart_id": ci.id,
                "product_id": product.id,
                "name": product.name,
                "sku_id": sku.id if sku else None,
                "spec_name": sku.spec_name if sku else "",
                "price": float(sku.price) if sku else 0.0,
                "image": product_image,
                "quantity": ci.quantity,
                "tags": tags_map.get(product.id, [])
            })

        return {"success": True, "data": result}, 200    


class ProductCartItem(Resource):
    def post(self):
        data = request.json or {}
        user_id  = data.get("user_id")
        product_id = data.get("product_id")
        quantity = data.get("quantity", 1)
        sku_id = data.get("sku_id") 
        # 参数校验
        if not user_id  or not product_id:
          return {"success": False, "message": "username 和 product_id 必填"}, 400
        # 验证用户存在
        user = User.query.get(user_id)
        if not user:
            return {"success": False, "message": "用户不存在"}, 400

        # 验证商品存在
        product = Product.query.get(product_id)
        if not product:
            return {"success": False, "message": "商品不存在"}, 400
        print("数据库查询到的 product.id:", product.id)

        # 如果传了 spec_id，检查规格是否存在
        sku = None
        if sku_id:
            spec = ProductSKU.query.get(sku_id)
            if not spec:
                return {"success": False, "message": "sku不存在"}, 400
            
        # 查找是否已有购物车项（需要加上 spec_id）
        cart_item = CartItem.query.filter_by(
            user_id=user_id,
            product_id=product_id,
            sku_id=sku_id
        ).first()

        if cart_item:
            cart_item.quantity += quantity
        else:
            cart_item = CartItem(
                user_id=user_id,
                product_id=product_id,
                sku_id=sku_id,
                quantity=quantity
            )
            db.session.add(cart_item)

        db.session.commit()

        return {
            "success": True,
            "cart_item": {
                "id": cart_item.id,
                "user_id": cart_item.user_id,
                "product_id": cart_item.product_id,
                "sku_id": cart_item.sku_id,
                "quantity": cart_item.quantity
            }
        }, 200

    def put(self, cart_id):
        """更新购物车数量"""
        data = request.json or {}
        user_id = data.get("user_id")
        quantity = data.get("quantity")

        if not user_id or quantity is None:
            return {"success": False, "message": "user_id 和 quantity 必填"}, 400

        # 验证购物车项存在且属于该用户
        cart_item = CartItem.query.filter_by(id=cart_id, user_id=user_id).first()
        if not cart_item:
            return {"success": False, "message": "购物车项不存在或无权限"}, 404

        # 更新数量
        cart_item.quantity = quantity
        db.session.commit()

        return {
            "success": True,
            "cart_item": {
                "cart_id": cart_item.id,
                "user_id": cart_item.user_id,
                "product_id": cart_item.product_id,
                "sku_id": cart_item.sku_id,
                "quantity": cart_item.quantity
            }
        }, 200

    def delete(self, cart_id):
        """删除购物车商品"""
        data = request.json or {}
        user_id = data.get("user_id")
        if not user_id:
            return {"success": False, "message": "user_id 必填"}, 400

        # 验证购物车项存在且属于该用户
        cart_item = CartItem.query.filter_by(id=cart_id, user_id=user_id).first()
        if not cart_item:
            return {"success": False, "message": "购物车项不存在或无权限"}, 404

        db.session.delete(cart_item)
        db.session.commit()

        return {"success": True, "message": "删除成功"}, 200
class UpdateCartSku(Resource):
    def put(self, cart_id):  # 从 URL 拿 cart_id
        try:
            data = request.get_json()
            user_id = data.get("user_id")
            sku_id = data.get("sku_id")

            if not all([user_id, sku_id]):
                return {"success": False, "message": "参数缺失"}, 400

            cart_item = CartItem.query.filter_by(id=cart_id, user_id=user_id).first()
            if not cart_item:
                return {"success": False, "message": "购物车记录不存在"}, 404

            # 更新 SKU
            cart_item.sku_id = sku_id
            db.session.commit()

            return {
                "success": True,
                "message": "规格更新成功",
                "cart_item": {
                    "id": cart_item.id,
                    "sku_id": cart_item.sku_id,
                    "quantity": cart_item.quantity
                }
            }, 200

        except Exception as e:
            db.session.rollback()
            return {"success": False, "message": f"服务器错误: {str(e)}"}, 500