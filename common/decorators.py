import json
from functools import wraps
from flask_jwt_extended import get_jwt_identity
from flask import jsonify

def role_required(role):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            identity = get_jwt_identity()

            # 如果 identity 是字符串，需要先转成 dict
            if isinstance(identity, str):
                try:
                    identity = json.loads(identity)
                except json.JSONDecodeError:
                    return {'code': 403, 'msg': '无效身份信息'}, 403

            user_role = identity.get("role")
            if user_role != role:
                return {'code': 403, 'msg': '权限不足'}, 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator

