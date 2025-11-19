# resources/app_user_login.py
from flask import request, jsonify
from flask_restful import Resource
from models.app_user import UserModel
from common.redis import RedisService
from flask_jwt_extended import create_access_token
from datetime import timedelta
from models import db
from common.rsa_utils import load_private_key, rsa_decrypt

class AppUserLogin(Resource):
    def post(self):
        data = request.json
        email = data.get('email')
        phone = data.get('phone')
        encrypted_password  = data.get('password')
        code = data.get('code')

        if not encrypted_password or not code or (not email and not phone):
            return jsonify({"success": False, "message": "账号、密码或验证码不能为空"})

        # 解密密码
        try:
            private_key = load_private_key()
            password = rsa_decrypt(encrypted_password, private_key)
        except Exception as e:
            return jsonify({"success": False, "message": f"密码解密失败: {str(e)}"})

        # 根据登录方式获取 key
        key = email if email else phone

        # 校验验证码
        stored_code = RedisService.get_data(f"email_code:{key}") if email else RedisService.get_data(f"sms_code:{phone}")
        if not stored_code or stored_code != code:
            return jsonify({
                "success": False,
                "message": "验证码错误或已过期"
            })

        # 查询用户
        query_filter = {"email": email} if email else {"phone": phone}
        user = UserModel.query.filter_by(**query_filter).first()

        if user:
            if not user.check_password(password):
                return jsonify({"success": False, "message": "密码错误"})
        else:
            # 用户不存在，接口层创建
            user = UserModel(
                email=email,
                phone=phone,
                nickname=key,  # nickname 默认等于账号
                login_type='email' if email else 'phone'
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()

        # 登录成功，生成 JWT
        access_token = create_access_token(identity=str(user.id), expires_delta=timedelta(days=7))

        # 更新最后登录时间
        user.last_login_at = db.func.now()
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "登录成功",
            "token": access_token,
            "user": {
                "id": user.id,
                "email": user.email,
                "phone": user.phone,
                "nickname": user.nickname,
                "avatar_url": user.avatar_url
            }
        })
