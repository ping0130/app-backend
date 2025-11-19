from flask_restful import Resource
from flask import request
from flask_jwt_extended import create_access_token
from common.redis import RedisService
from models.login import User  # 假设你有 UserModel

class AppUserLogin(Resource):
    def post(self):
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        code = data.get('code')

        if not email:
            return {"success": False, "message": "邮箱不能为空"}, 400

        # 1. 验证码登录
        if code:
            stored_code = RedisService.get_data(f"email_code:{email}")
            if not stored_code or stored_code != code:
                return {"success": False, "message": "验证码错误或已过期"}, 400

            user = User.query.filter_by(email=email).first()
            if not user:
                # 可选：自动注册新用户
                user = User.create_user(email=email)
            
            # 登录成功后删除验证码
            RedisService.delete_key(f"email_code:{email}")

        # 2. 密码登录
        elif password:
            user = User.query.filter_by(email=email).first()
            if not user or not user.check_password(password):
                return {"success": False, "message": "邮箱或密码错误"}, 400
        else:
            return {"success": False, "message": "请输入密码或验证码"}, 400

        # 生成 JWT
        token = create_access_token(identity=user.id)

        return {
            "success": True,
            "message": "登录成功",
            "data": {
                "token": token,
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "nickname": user.nickname
                }
            }
        }
