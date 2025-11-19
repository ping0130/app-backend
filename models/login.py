from flask_sqlalchemy import SQLAlchemy
from bcrypt import hashpw, gensalt, checkpw
from models import db
from datetime import datetime
import pytz

# 设置上海时区
shanghai_tz = pytz.timezone('Asia/Shanghai')

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)  # 存储加密密码
    email = db.Column(db.String(255), unique=True, nullable=False)  # 邮箱
    phone = db.Column(db.String(15), unique=True, nullable=True)  # 手机号
    role = db.Column(db.String(50), default='user')  # 用户角色
    status = db.Column(db.String(20), nullable=False, default='active')  # 状态（active/inactive）
    avatar = db.Column(db.String(255), default='https://example.com/default-avatar.png')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(shanghai_tz))

    def set_password(self, raw_password):
        """对明文密码加密"""
        self.password = hashpw(raw_password.encode('utf-8'), gensalt()).decode('utf-8')

    def check_password(self, raw_password):
        """验证密码"""
        return checkpw(raw_password.encode('utf-8'), self.password.encode('utf-8'))

