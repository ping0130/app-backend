from flask_sqlalchemy import SQLAlchemy
from models import db

class Banner(db.Model):
    __tablename__ = 'banners'  # 表名

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=True)  # 图片名称
    image_url = db.Column(db.String(1024), nullable=False)  # 图片 URL
    file_path = db.Column(db.String(1024), nullable=False)  # MinIO 文件路径
    sort_order = db.Column(db.Integer, unique=True, nullable=False, default=0)  # 排序字段，默认为 0

    def __init__(self, image_url, file_path, name=None, sort_order=0):
        self.name = name
        self.image_url = image_url
        self.file_path = file_path
        self.sort_order = sort_order

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "image_url": self.image_url,
            "file_path": self.file_path,
            "sort_order": self.sort_order
        }

