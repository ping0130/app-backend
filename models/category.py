from datetime import datetime
from models import db

# 分类模型
class Category(db.Model):
    __tablename__ = 'categories'  # 数据库表名
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)    # 分类名称，不可为空
    sort = db.Column(db.Integer, default=0) 
    created_at = db.Column(db.DateTime, default=datetime.utcnow)   # 创建时间
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)  # 更新时间

    def __init__(self, name=None, sort=None):
        self.name = name or ''
        self.sort = sort or ''

    # 将模型对象转换为字典格式，方便序列化
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "sort": self.sort,
            "created_at": self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            "updated_at": self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }