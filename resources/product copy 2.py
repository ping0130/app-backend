# resources/product.py
from flask import request, current_app as app
from flask_restful import Resource
from models.product import db, Product, Tags, ProductTag, ProductSKU
from models.category import Category
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload
import uuid
from common.minio_utils import generate_presigned_url
from common.redis import RedisService

class ProductList(Resource):
    # 获取商品列表
    def post(self):
        page = request.json.get('page', 1)  # 页码，默认为1
        size = request.json.get('size', 10)  # 每页条数，默认为10
        try:
            query = Product.query.options(joinedload(Product.product_tags))
            total = query.count()  # 获取总条数
            products = query.offset((page - 1) * size).limit(size).all()
            product_list = []

            for product in products:
                product_images = None
                if product.file_path:
                    cache_key = f"minio_url:{product.file_path}" if product.file_path else None
                    # 先查 Redis
                    cached_url = RedisService.get_data(cache_key)
                    if cached_url:
                        product_images = cached_url
                    else:
                        # Redis 没有，重新生成 URL 并写入 Redis
                        presigned_url = generate_presigned_url(app, product.file_path)
                        if presigned_url:
                            product_images = presigned_url
                # 查询每个商品的标签（通过 ProductTag 中间表）
                tag_links = ProductTag.query.filter_by(product_id=product.id).all()
                tags = []
                for link in tag_links:
                    tag = Tags.query.get(link.tag_id)
                    if tag:
                       tags.append({
                           'id': tag.id,
                           'name': tag.name,
                           'status': link.tag_status
                       })
                # 获取 SKU
                skus = ProductSKU.query.filter_by(product_id=product.id).all()
                sku_list = []
                for sku in skus:
                    sku_list.append({
                        'id': sku.id,
                        'spec_name': sku.spec_name,
                        'sku_code': sku.sku_code,
                        'price': float(sku.price),
                        'stock': sku.stock
                    })
                product_data = {
                  'id': product.id,
                   'name': product.name,
                   'product_images': product_images,
                   'params': product.params,
                   'description': product.description,
                   'category': product.category,
                   'details': product.details,
                   'spec': product.spec,
                   'skus': sku_list,
                   'tag': tags   # 添加标签列表
                }
                product_list.append(product_data)

            return {
                'total': total,
                'page': page,
                'size': size,
                'products': product_list}, 200

        except SQLAlchemyError as e:
           return {'message': str(e)}, 500    
class AddProduct(Resource):
    # 创建新商品
    def post(self):
        data = request.get_json()
        print("收到的数据:", data)

        required_fields = ['name', 'description', 'category', 'details', 'params', 'photos', 'skus']
        missing_fields = [field for field in required_fields if field not in data or not data.get(field)]
        if missing_fields:
            return {'message': f'缺少必填字段: {", ".join(missing_fields)}'}, 400

        # 检查商品名称是否重复
        existing_product = Product.query.filter_by(name=data['name']).first()
        if existing_product:
            return {'message': '商品名称已存在'}, 400

        # 生成唯一的 session_id
        product_id = str(uuid.uuid4())

        try:
            # 创建商品
            new_product = Product(
                name=data['name'],
                file_path=data.get('file_path', []),
                description=data['description'],
                category=data['category'],
                params=data['params'],
                details=data['details'],
                product_id=product_id,
                detail_images=data.get('detailFilePaths', []),
            )
            db.session.add(new_product)
            db.session.commit()
            db.session.refresh(new_product)

            # 处理标签
            tags_data = data.get('tag', [])
            for tag_id in tags_data:
                tag = Tags.query.get(tag_id)
                if tag:
                    product_tag = ProductTag(product_id=new_product.id, tag_id=tag.id, tag_status=1)
                    db.session.add(product_tag)
                else:
                    db.session.rollback()
                    return {'message': f'标签 {tag_id} 不存在'}, 400
            db.session.commit()

            # 处理 SKU
            skus_data = data.get('skus', [])
            for sku in skus_data:
                # 必填字段校验
                if not sku.get('spec_name') or not sku.get('price'):
                    db.session.rollback()
                    return {'message': 'SKU 必须包含 spec_name 和 price'}, 400
                new_sku = ProductSKU(
                    product_id=new_product.id,
                    spec_name=sku['spec_name'],
                    sku_code=sku.get('sku_code', ''),
                    price=float(sku['price']),
                    stock=int(sku.get('stock', 0))
                )
                db.session.add(new_sku)
            db.session.commit()

            return {'success': True, 'message': '商品及 SKU 已成功创建', 'id': new_product.id}, 201

        except SQLAlchemyError as e:
            db.session.rollback()
            return {'message': str(e)}, 500

# 处理单个商品（如删除商品）的 Resource
class ProductManagementResource(Resource):
    def delete(self, product_id):
        """删除指定商品"""
        product = Product.query.get(product_id)
        if not product:
            return {'message': '商品不存在'}, 404

        try:
            db.session.delete(product)
            db.session.commit()
            return {'success': True, 'message': '商品已成功删除'}, 200
        except Exception as e:
            db.session.rollback()
            return {'message': str(e)}, 500
    def get(self, product_id):
        """查询指定商品"""
        product = Product.query.get(product_id)
        if not product:
            return {'message': '商品不存在'}, 404  # 如果商品不存在，返回404
        # 查询商品标签列表
        tag_entries = ProductTag.query.filter_by(product_id=product.id).all()
        tag_list = [
           {
             'id': tag_entry.tag.id,
             'name': tag_entry.tag.name,
             'status': tag_entry.tag_status
           }
        for tag_entry in tag_entries if tag_entry.tag  # 防止空引用
        ]
            # 查询分类名称
        category_name = ''
        if product.category:
           category = Category.query.get(product.category)
           if category:
            category_name = category.name
            # 处理图片 URL
        photos = []
        if product.file_path:
            file_name = product.file_path
            print(f"[DEBUG] 原始 file_name: {file_name} | 类型: {type(file_name)}")
            cache_key = f"minio_url:{file_name}"
            cached_url = RedisService.get_data(cache_key)
            if cached_url:
               photos.append(cached_url)
            else:
               presigned_url = generate_presigned_url(app, file_name)
               if presigned_url:
                  photos.append(presigned_url)
                  RedisService.store_data(cache_key, presigned_url, expire=3600)
        #商品详情图（detail_images）处理
        detail_photos = []
        if product.detail_images:
           for file_name in product.detail_images:
             cache_key = f"minio_url:{file_name}"
             cached_url = RedisService.get_data(cache_key)
             if cached_url:
                detail_photos.append(cached_url)
             else:
                presigned_url = generate_presigned_url(app, file_name)
                if presigned_url:
                    detail_photos.append(presigned_url)
                    RedisService.store_data(cache_key, presigned_url, expire=3600)
        # 查询商品 SKU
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

        # 返回商品详情
        return {
            'success': True,
            'product': {
                'id': product.id,
                'name': product.name,
                'category': category_name,
                'description': product.description,
                'photos': photos,
                'detailImages': detail_photos, 
                'spec': product.spec,
                'params': product.params,
                'details': product.details,
                'tag': tag_list,
                'skus': sku_list
            }
        }, 200
    def put(self, product_id):
        """更新指定商品"""
        product = Product.query.get(product_id)
        if not product:
           return {'message': '商品不存在'}, 404

        data = request.get_json()
        required_fields = ['name', 'description', 'category', 'details', 'params', 'photos']
        missing_fields = [field for field in required_fields if field not in data or not data.get(field)]
        if missing_fields:
           return {'message': f'缺少必填字段: {", ".join(missing_fields)}'}, 400
        # 确保旧数据类型正确
        old_images = Product.detail_images
        if isinstance(old_images, str):
            try:
              old_images = json.loads(old_images)
            except Exception:
               old_images = []
        elif not isinstance(old_images, list):
             old_images = []

        # 获取前端传来的图片 URL 列表
        front_urls = data.get('detailImages') or []
        new_file_paths = []
        for url in front_urls:
           if not url:
             continue
           # 只取 "products/xxx.jpg" 部分
           parts = url.split('products/')
           if len(parts) > 1:
              file_path = 'products/' + parts[-1].split('?')[0]
           else:
              # 如果意外没找到，取最后两级路径兜底
              file_path = '/'.join(url.split('/')[-2:])
           new_file_paths.append(file_path)

        # 去重保持顺序
        new_file_paths = list(dict.fromkeys(new_file_paths))

        # 计算变化（防止无意义写入数据库）
        old_set, new_set = set(old_images), set(new_file_paths)
        deleted = list(old_set - new_set)
        added = list(new_set - old_set)

        # 5️只有当发生变化时才更新
        if added or deleted:
           product.detail_images = new_file_paths
           db.session.add(product)
           db.session.commit()
           print(f"图片更新: 新增 {len(added)} 张, 删除 {len(deleted)} 张")
        else:
           print("图片未变化，无需更新数据库")

        # 更新商品字段
        product.name = data['name']
        product.description = data['description']
        category_from_front = data.get('category')
        if isinstance(category_from_front, int):
            product.category = category_from_front
        product.details = data['details']
        product.params = data['params']
        product.spec = data['spec']
        product.product_images = data['photos']
        file_path = data.get('file_path')
        if file_path not in (None, ''):
            product.file_path = file_path

        try:
           # 处理标签
            new_tags = data.get('tag', [])
            print('tag',new_tags)
            if not isinstance(new_tags, list):
               return {'message': '标签格式错误，必须是数组'}, 400

            # 1. 删除旧的标签关联
            db.session.query(ProductTag).filter_by(product_id=product.id).delete()

            # 2. 插入新的标签
            for tag_id in new_tags:
                if not isinstance(tag_id, int):
                  return {'message': '标签ID格式错误,必须是整数'}, 400
                new_pt = ProductTag(product_id=product.id, tag_id=tag_id, tag_status=1)
                db.session.add(new_pt)
             # ----------------- 处理 SKU -----------------
            new_skus = data.get('skus', [])
            if not isinstance(new_skus, list):
                   return {'message': 'skus 必须是数组'}, 400

            # 查询数据库里该商品的所有 SKU
            existing_skus = {sku.spec_name: sku for sku in ProductSKU.query.filter_by(product_id=product.id).all()}
            
            sent_spec_names = []
            for sku_data in new_skus:
                spec_name = sku_data.get('spec_name')
                if not spec_name:
                  return {'message': 'SKU 缺少规格名称 spec_name'}, 400

          
                sent_spec_names.append(spec_name)

                # 判断 (product_id, spec_name) 是否已存在
                sku = ProductSKU.query.filter_by(product_id=product.id, spec_name=spec_name).first()

                if sku:
                   # 更新已有 SKU
                   sku.sku_code = sku_data.get('sku_code', sku.sku_code)
                   sku.price = sku_data.get('price', sku.price)
                   sku.stock = sku_data.get('stock', sku.stock)
                else:
                   # 新建 SKU
                   new_sku = ProductSKU(
                      product_id=product.id,
                      spec_name=spec_name,
                      sku_code=sku_data.get('sku_code', ''),
                      price=sku_data.get('price', 0),
                      stock=sku_data.get('stock', 0)
                    )
                   db.session.add(new_sku)
                    # 删除前端未传的 SKU（即被移除的规格）
            for spec_name, sku in existing_skus.items():
                if spec_name not in sent_spec_names:
                    db.session.delete(sku)
            # 提交商品和标签信息
            db.session.add(product)
            db.session.commit()
            return {'success': True, 'message': '商品已成功编辑'}, 200
        except SQLAlchemyError as e:
           db.session.rollback()
           return {'message': str(e)}, 500


# 获取标签资源
class TagResource(Resource):
    def get(self):
        try:
            # 查询所有标签
            tags = Tags.query.all()
            # 返回标签数据
            return [tag.to_dict() for tag in tags], 200
        except Exception as e:
            return {'error': str(e)}, 500
    def put(self):
        """
        修改商品标签状态
        请求体格式: { "product_id": 1, "tag_id": 2, "tag_status": 0 }
        """
        data = request.get_json()
        product_id = data.get('product_id')
        tag_id = data.get('tag_id')
        tag_status = data.get('tag_status')

        if not all([product_id, tag_id]) or tag_status not in [0, 1]:
            return {'message': '参数不完整或非法'}, 400

        try:
            # 查询中间表记录
            product_tag = ProductTag.query.filter_by(product_id=product_id, tag_id=tag_id).first()
            if not product_tag:
                return {'message': '未找到对应的标签绑定记录'}, 404

            # 更新状态
            product_tag.tag_status = tag_status
            db.session.commit()
            return {'success': True, 'message': '标签状态已更新'}, 200

        except SQLAlchemyError as e:
            db.session.rollback()
            return {'message': f'数据库错误: {str(e)}'}, 500
class NewProductsResource(Resource):
    def get(self):
        # 获取标签名为“新品推荐”的标签
        tag = Tags.query.filter_by(name='新品').first()
        if not tag:
            return {'success': True, 'products': []}

        # 获取中间表中 tag_status=1 的关联记录
        product_tags = ProductTag.query.filter_by(tag_id=tag.id, tag_status=1).all()

        # 构造返回数据
        product_list = []
        for pt in product_tags:
            product = pt.product
            product_list.append({
                'id': product.id,
                'name': product.name,
                'sort_order': pt.sort_order  # ✅ 从中间表取排序字段
            })

        return {'success': True, 'products': product_list}
    
    def put(self):
        """ 更新排序值 """
        try:
            # 获取请求中的数据
            data = request.get_json()
            product_id = data.get('id')
            sort_order = data.get('sort_order')

            if not product_id or sort_order is None:
                return {'message': '缺少参数 id 或 sort_order'}, 400

            # 查找对应的 ProductTag 记录
            product_tag = ProductTag.query.filter_by(product_id=product_id).first()
            if not product_tag:
                return {'message': '产品未找到'}, 404

            # 更新排序值
            product_tag.sort_order = sort_order
            db.session.commit()

            return {'message': '排序更新成功'}, 200

        except SQLAlchemyError as e:
            db.session.rollback()  # 回滚事务
            return {'message': f'数据库错误: {str(e)}'}, 500