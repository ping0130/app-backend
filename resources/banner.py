from flask import current_app as app , request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_restful import Api, Resource
from models.banners import Banner, db
from common.redis import RedisService
from common.minio_utils import generate_presigned_url

# **1. 获取 & 添加轮播图**
class BannerList(Resource):
    def get(self):
        """获取轮播图列表（按 sort_order 排序）"""
        banners = Banner.query.order_by(Banner.sort_order.asc()).all()
        result = []

        for banner in banners:
            image_url = None  # 默认值，避免未定义
            if banner.file_path:
               # 公共桶直接返回 URL
               image_url = generate_presigned_url(banner.file_path)

            banner.image_url = image_url
            
            result.append({
                "id": banner.id,
                "name": banner.name,
                "sort_order": banner.sort_order,
                "image_url": image_url
            })

        return jsonify(result)

    def post(self):
        """添加新的轮播图"""
        data = request.get_json()
        if not data.get('image_url'):
            return {"error": "图片 URL 不能为空"}, 400
        # 检查 name 是否已存在
        existing_name = Banner.query.filter_by(name=data['name']).first()
        if existing_name:
           return {"error": "轮播图名称已存在"}, 400

        # 检查 sort_order 是否已存在
        existing_sort_order = Banner.query.filter_by(sort_order=data['sort_order']).first()
        if existing_sort_order:
           return {"error": "排序值已存在"}, 400
        new_banner = Banner(
            image_url=data['image_url'],
            name=data.get('name', ''),
            file_path=data.get('file_path', ''),
            sort_order=data.get('sort_order', 0)
        )
        try:
            db.session.add(new_banner)
            db.session.commit()
            return {'success': True, 'message': '轮播图添加成功'}, 200
        except Exception as e:
            db.session.rollback()
            return {'message': str(e)}, 500


# **3. 删除轮播图**
class BannerDeleteEdit(Resource):
    def delete(self, banner_id):
        """删除轮播图"""
        banner = Banner.query.get(banner_id)
        if not banner:
            return {"error": "轮播图不存在"}, 404

        db.session.delete(banner)
        db.session.commit()
        return {'success': True, "message": "删除成功"}, 200
    def put(self, banner_id):
        """更新轮播图的排序"""
        banner = Banner.query.get(banner_id)
        if not banner:
            return {"error": "轮播图不存在"}, 404

        data = request.get_json()
        banner.name = data.get('name', banner.name)
        banner.image_url = data.get('image_url', banner.image_url)
        banner.file_path = data.get('file_path', banner.image_url)
        banner.sort_order = data.get('sort_order', banner.sort_order)
        db.session.commit()
        return jsonify({
            'success': True,
            'message': '轮播图更新成功',
            'data': {
                'id': banner.id,
                'name': banner.name,
                'image_url': banner.image_url,
                'sort_order': banner.sort_order
            }
        })