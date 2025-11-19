from flask_restful import Resource
from flask import request
from common.email_utils import EmailService
from common.redis import RedisService
import random

class EmailCodeResource(Resource):
    """发送邮箱验证码接口"""

    def post(self):
        data = request.get_json()
        email = data.get('email')

        if not email:
            return {"success": False, "message": "邮箱不能为空"}, 400
        # 检查 Redis 是否存在有效验证码
        existing_code = RedisService.get_data(f"email_code:{email}")
        if existing_code:
            return {"success": False, "message": "验证码已发送，请5分钟后再试"}, 429

        code = str(random.randint(100000, 999999))

        # 发送邮件
        success, msg = EmailService.send_email(
            to_email=email,
            subject="登录验证码",
            body=f"您的验证码是：{code}，有效期 5 分钟。"
        )

        if not success:
            return {"success": False, "message": f"发送失败: {msg}"}, 500

        # 存 Redis，有效期 5 分钟
        RedisService.store_data(f"email_code:{email}", code, expire=300)

        return {"success": True, "message": "验证码已发送"}
