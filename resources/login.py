from flask import request, jsonify
from flask_restful import Resource
from flask_jwt_extended import create_access_token
from models.login import User
import json  # 用于 JSON 序列化
from common.redis import RedisService
from common.rsa_utils import load_private_key, rsa_decrypt

class UserLogin(Resource):
    def post(self):
        data = request.json
        username = data.get('username')
        encrypted_password = data.get('password')
        captcha_text = data.get('captcha_text')
        captcha_id = data.get('captcha_id')

        # 验证参数是否提供
        if not all([username, encrypted_password, captcha_id, captcha_text]):
            return {'message': '请输入用户名&密码&验证码'}, 400
        # 从 Redis 获取验证码
        stored_captcha = RedisService.get_data(f"captcha:{captcha_id}")
        if not stored_captcha:
            return {'message': '验证码已过期'}, 400

        # 验证输入的验证码是否正确（忽略大小写）
        if stored_captcha.lower() != captcha_text.lower():
            return {'message': '验证码无效'}, 400
        
                # ===== 核心修改：解密密码 =====
        try:
            private_key = load_private_key()
            password = rsa_decrypt(encrypted_password, private_key)
        except Exception as e:
            return {'message': f'密码解密失败: {str(e)}'}, 400

        # 查询用户
        user = User.query.filter_by(username=username).first()
        if not user or not user.check_password(password):
            return {'message': '用户名或密码无效'}, 400
        
        # 验证通过后，删除验证码（防止重复使用）
        RedisService.delete_key(f"captcha:{captcha_id}")
        # 生成 JWT Token，使用字符串化的 JSON 作为 identity
        identity = json.dumps({'id': user.id, 'username': user.username, 'role': user.role})
        token = create_access_token(identity=identity)
        return {'data': {'token': token}}, 200