from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from models import db
from bcrypt import hashpw, gensalt, checkpw
import pytz

# 设置上海时区
shanghai_tz = pytz.timezone('Asia/Shanghai')

class UserModel(db.Model):
    __tablename__ = 'app_user'

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    email = db.Column(db.String(255), unique=True, nullable=True)
    phone = db.Column(db.String(20), unique=True, nullable=True)
    password = db.Column(db.String(255), nullable=True)
    nickname = db.Column(db.String(50), nullable=True)
    avatar_url = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(shanghai_tz))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login_at = db.Column(db.DateTime, nullable=True)
    login_type = db.Column(db.String(20), nullable=True)

    def set_password(self, raw_password):
        """对明文密码加密"""
        self.password = hashpw(raw_password.encode('utf-8'), gensalt()).decode('utf-8')

    def check_password(self, raw_password):
        """验证密码"""
        return checkpw(raw_password.encode('utf-8'), self.password.encode('utf-8'))