# app.py
import os
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from models import db
from models.app_user import UserModel
from flask_migrate import Migrate
from config.config import load_config
from flask_restful import Api
from resources.product import ProductList, TagResource,ProductManagementResource,NewProductsResource,AddProduct
from resources.upload import ProductImageUpload
from resources.login import UserLogin
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from resources.user import UserRegister,UserInfo,Logout,UsersList,UserStatus,UserUpdate,UserDelete
from resources.captcha import CaptchaResource
from common.redis import RedisService
from resources.banner import BannerList,BannerDeleteEdit
from resources.category import CategoryList, CategoryDelete, AppCategoryList, GetProductsByCategory
from common.jwt_middleware import jwt_middleware
from resources.app_product import AppProductList
from resources.product_details import ProductSkuList,ProductDetailResource
from resources.cart_resource import ProductCartList, ProductCartItem,UpdateCartSku
from flask_mail import Mail
from resources.email_code import EmailCodeResource
from resources.app_user_login import AppUserLogin
from resources.link_spec import LinkProductSpec
app = Flask(__name__)
api = Api()

env = os.environ.get('FLASK_ENV', 'dev')  # 默认环境为开发环境
# 加载指定环境的配置文件
load_config(app, env)
print(f"[CONFIG] 当前环境: {env}")
print(f"[CONFIG] JWT_SECRET_KEY: {app.config.get('JWT_SECRET_KEY')}")
# 初始化数据库
CORS(app)
JWTManager(app)
db.init_app(app)
migrate = Migrate(app, db)
# 初始化 Redis
RedisService.init_app(app)
mail = Mail(app)
# ===== 全局请求拦截 =====
@app.before_request
def global_auth():
    return jwt_middleware()

# 添加路由
api.add_resource(ProductImageUpload, '/upload')
api.add_resource(ProductList, '/api/product/list')
api.add_resource(AppProductList, '/app/product')
api.add_resource(ProductCartList, '/app/cart/user/<int:user_id>')
api.add_resource(ProductCartItem, '/app/cart', '/app/cart/<int:cart_id>')
api.add_resource(UpdateCartSku, '/app/cart/sku/<int:cart_id>')
api.add_resource(AddProduct, '/api/product/add')
api.add_resource(LinkProductSpec, '/app/product/spec/link')
api.add_resource(AppUserLogin, '/app/user/login')
api.add_resource(ProductManagementResource, '/api/products/<int:product_id>')
api.add_resource(ProductSkuList, '/api/product/sku', '/api/product/sku/<int:product_id>')
api.add_resource(UserLogin, '/admin/user/login')
api.add_resource(EmailCodeResource, '/app/email/code')
api.add_resource(UserRegister, '/admin/user/register')
api.add_resource(UserInfo, '/admin/user/info')
api.add_resource(Logout, '/admin/user/logout')
api.add_resource(UsersList, '/admin/user/list')
api.add_resource(UserStatus, '/admin/user/status/<int:user_id>')
api.add_resource(CaptchaResource, '/admin/user/captcha')
api.add_resource(UserUpdate, "/admin/user/update/<int:user_id>")
api.add_resource(UserDelete, '/admin/user/<int:user_id>')
api.add_resource(TagResource, '/api/tags')
api.add_resource(BannerList, '/api/banners')
api.add_resource(BannerDeleteEdit, '/api/banners/<int:banner_id>')
api.add_resource(CategoryList,'/api/categories')
api.add_resource(AppCategoryList,'/app/categories')
api.add_resource(GetProductsByCategory, '/app/product/category/<int:category_id>')
api.add_resource(CategoryDelete,'/api/categories/<int:id>')
api.add_resource(NewProductsResource,'/api/new-products')
api.add_resource(ProductDetailResource, '/app/product/detail')
# 初始化 API
api.init_app(app)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
