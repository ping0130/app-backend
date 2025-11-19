from flask import request, jsonify, make_response
from flask_restful import Resource
from sqlalchemy.exc import IntegrityError
from models.login import db, User
from flask_jwt_extended import jwt_required, get_jwt_identity
import json
from datetime import datetime
from common.decorators import role_required
from common.rsa_utils import load_private_key, rsa_decrypt

class UserRegister(Resource):
    def post(self):
        """添加用户"""
        data = request.get_json()

        # 提取字段
        username = data.get('username')
        encrypted_password = data.get('password')
        email = data.get('email')
        phone = data.get('phone')
        role = data.get('role')

        # 验证字段是否缺失
        required_fields = ['username', 'password', 'email', 'phone', 'role']
        missing_fields = [field for field in required_fields if not data.get(field)]
        if missing_fields:
            return jsonify({
                'success': False,
                'message': f'Missing fields: {', '.join(missing_fields)}'
            }), 400
        # ===== RSA 解密 =====
        try:
            private_key = load_private_key()
            password = rsa_decrypt(encrypted_password, private_key)
        except Exception as e:
            return {'message': f'密码解密失败: {str(e)}'}, 400
        
        # 检查用户名或邮箱是否已存在
        if User.query.filter_by(username=username).first():
            return make_response(jsonify({
                'success': False,
                'message': 'Username already exists'
            }), 409)
        
        if User.query.filter_by(email=email).first():
            return make_response(jsonify({
                'success': False,
                'message': 'Email already exists'
            }), 409)
        # 检查手机号码是否已存在
        if User.query.filter_by(phone=phone).first():
            return make_response(jsonify({
                'success': False,
                'message': 'Phone number already exists'
            }), 409)
        # 创建用户
        user = User(
            username=username,
            email=email,
            phone=phone,
            role=role
        )
        user.set_password(password)  # 设置加密密码
        try:
            db.session.add(user)
            db.session.commit()
        except IntegrityError as e:
            db.session.rollback()
            # 捕获具体错误信息
            error_message = str(e.orig) if hasattr(e, 'orig') else str(e)
            return make_response(jsonify({
                'success': False,
                'message': 'Failed to create user, database error occurred.',
                'error': error_message
            }), 500)

        return make_response(jsonify({
            'success': True,
            'message': 'User created successfully'
        }), 201)
    
class UserInfo(Resource):
    @jwt_required()
    def get(self):
        """获取当前登录用户信息"""
        # 获取 JWT 中的 identity
        
        identity = get_jwt_identity()

        # 解析 identity
        try:
            user_info = json.loads(identity)
            username = user_info.get('username')
        except (TypeError, json.JSONDecodeError):
            return {'message': 'token已过期'}, 400

        # 查询用户
        user = User.query.filter_by(username=username).first()
        if not user:
            return {'message': '没有找到用户'}, 404
        # 提取用户名首字符
        first_letter = user.username[0].upper() if user.username else ""
        # 返回用户信息
        return {
            'data': {
                'name': user.username,
                'role': user_info.get('role', 'user'),
                'avatar': 'https://example.com/default-avatar.png',
                'initial': first_letter  # 添加首字符
            }
        }, 200

class Logout(Resource):
    @jwt_required(optional=True) 
    def post(self):
        return {"message": "Logout successful"}, 200
    

class UsersList(Resource):
    @role_required("admin")
    def post(self):
        """获取用户列表，支持分页"""
        page = request.json.get('page', 1)  # 页码，默认为1
        page_size = request.json.get('size', 10)  # 每页条数，默认为10

        try:
            # 查询分页数据，注意 SQLAlchemy 2.x 的用法
            users_query = User.query.paginate(page=page, per_page=page_size, error_out=False)

            # 获取当前页的用户数据和总记录数
            users = users_query.items
            total = users_query.total  # 总记录数

            # 如果没有用户，返回空列表
            if not users:
                return jsonify({
                    'success': False,
                    'message': 'No users found'
                }), 404

            # 格式化用户数据
            users_info = []
            for user in users:
                # 格式化时间，确保 created_at 不为空
                created_at = user.created_at.strftime('%Y-%m-%d %H:%M:%S') if user.created_at else datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')

                user_info = {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'phone': user.phone,
                    'role': user.role,
                    'status': user.status,
                    'created_at': created_at  # 格式化后的时间
                }
                users_info.append(user_info)

            # 返回分页结果
            return jsonify({
                'success': True,
                'data': users_info,
                'total': total,  # 总记录数
                'page': page,  # 当前页码
                'page_size': page_size  # 每页条数
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'message': f'Failed to fetch user list: {str(e)}'
            }), 500

class UserStatus(Resource):
    def put(self, user_id):
        """
        修改用户状态
        :param user_id: 用户的 ID
        """
        try:
            # 获取请求数据
            data = request.get_json()
            new_status = data.get('status')

            if new_status not in ['active', 'inactive']:
                return jsonify({'success': False, 'message': 'Invalid status value'})

            # 查找用户
            user = User.query.get(user_id)
            if not user:
                return jsonify({'success': False, 'message': 'User not found'}), 404

            # 更新状态
            user.status = new_status
            db.session.commit()

            return jsonify({'success': True, 'message': 'User status updated successfully'})
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': f'Failed to update status: {str(e)}'}), 500

class UserUpdate(Resource):
    def put(self, user_id):
        """编辑用户，仅更新有变化的字段"""
        user = User.query.get(user_id)
        if not user:
            return make_response(jsonify({'success': False, 'message': 'User not found'}), 404)

        data = request.get_json()
        updated_fields = {}  # 记录变更的字段

        # 遍历需要更新的字段
        for field in ["username", "email", "phone", "role", "password"]:
            new_value = data.get(field)
            old_value = getattr(user, field)

            if new_value is not None and new_value != old_value:  # 仅当值变化时才更新
                if field == "password":  # 处理密码加密
                    try: 
                      private_key = load_private_key()
                      decrypted_password  = rsa_decrypt(new_value, private_key) #解密前端密文
                      user.set_password(decrypted_password )  # 这里调用 User 模型的方法进行加密
                      updated_fields[field] = {"old": "****", "new": "****"}  # 防止泄露
                    except Exception as e:
                        return make_response(jsonify({
                            'success': False,
                            'message': f'Password decryption failed: {str(e)}'
                        }), 400)
                else:
                    setattr(user, field, new_value)
                    updated_fields[field] = {"old": old_value, "new": new_value}

        if updated_fields:
            db.session.commit()  # 只有字段有变化时才提交数据库

            print(f"更新的字段: {updated_fields}")  # 打印更新的字段
            return make_response(jsonify({
                'success': True,
                'message': 'User updated successfully',
                'updated_fields': updated_fields,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'phone': user.phone,
                    'role': user.role,
                    'password':user.password
                }
            }), 200)
        else:
            return make_response(jsonify({
                'success': False,
                'message': 'No changes detected, user not updated'
            }), 200)  # 返回 200 但不更新

class UserDelete(Resource):
    def delete(self, user_id):
        """删除用户：需要管理员权限，不能删除自己"""
        
        # 获取 JWT identity（它是一个 JSON 字符串）
        current_user_info_str = get_jwt_identity()

        # 将 JSON 字符串转换回字典
        current_user_info = json.loads(current_user_info_str)

        # 获取用户的 ID、用户名和角色
        current_user_id = current_user_info.get('id')
        print("当前登录用户 ID:", current_user_id)  # 调试日志

        # 获取当前用户信息
        current_user = User.query.get(current_user_id)
        if not current_user:
            return make_response(jsonify({'success': False, 'message': 'Invalid token or user not found'}), 401)

        # 确保当前用户是管理员
        if current_user.role != 'admin':
            return make_response(jsonify({'success': False, 'message': 'Permission denied'}), 403)

        # 查询要删除的用户
        user = User.query.get(user_id)
        print("要删除的用户 ID:", user_id)
        if not user:
            return make_response(jsonify({'success': False, 'message': 'User not found'}), 404)

        # 防止用户删除自己
        if current_user_id == user_id:
            return make_response(jsonify({'success': False, 'message': 'You cannot delete yourself'}), 403)

        try:
            db.session.delete(user)
            db.session.commit()
            return make_response(jsonify({'success': True, 'message': 'User deleted successfully'}), 200)
        except Exception as e:
            db.session.rollback()
            return make_response(jsonify({'success': False, 'message': 'Error deleting user', 'error': str(e)}), 500)