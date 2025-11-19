from flask import request, jsonify
from flask_jwt_extended import verify_jwt_in_request
from flask_jwt_extended.exceptions import (
    NoAuthorizationError, JWTDecodeError,
    InvalidHeaderError
)
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
# 路径白名单列表
WHITE_LIST = [
    '/admin/user/login',
    '/admin/user/captcha',
    '/upload',
    '/app/product',
    '/api/banners',
    '/app/email/code',
    '/app/user/login',
    '/api/product/sku',
    '/app/product/spec/link',
    '/app/cart/sku',
    '/app/cart',
    '/app/categories',
    '/app/product/detail'
]

# 判断路径是否在白名单中
def is_in_whitelist(path):
    # 精确匹配 或 前缀匹配
    return any(path == w or path.startswith(w + '/') for w in WHITE_LIST)

# JWT 鉴权中间件
def jwt_middleware():
    # 白名单跳过鉴权
    if is_in_whitelist(request.path):
        return

    # 支持通过 URL 参数传递 token
    token = request.args.get("token")
    if token:
        request.environ["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    

    try:
        verify_jwt_in_request()
    except Exception as e:
        return jsonify(success=False, msg=f'Token 无效或过期: {str(e)}'), 401