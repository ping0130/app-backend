from flask_sqlalchemy import SQLAlchemy
from models import db

# 中间表：商品与标签的多对多关联
class ProductTag(db.Model):
    __tablename__ = 'product_tag'
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), primary_key=True)
    tag_id = db.Column(db.Integer, db.ForeignKey('tags.id'), primary_key=True)
    tag_status = db.Column(db.Integer, default=0)  # 标签状态字段
    sort_order = db.Column(db.Integer, default=0)#控制标签商品排序

    # 建立外键关系
    product = db.relationship("Product", back_populates="product_tags")
    tag = db.relationship("Tags", back_populates="tag_products")

class Product(db.Model):
    __tablename__ = 'products'
    __table_args__ = {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4'}
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    product_id = db.Column(db.String(36), unique=True, nullable=False)  # 商品ID
    name = db.Column(db.String(255), nullable=False)  # 商品名称
    product_images = db.Column(db.JSON)
    spec = db.Column(db.String(255))  # #规格
    description = db.Column(db.Text)  # 描述
    price = db.Column(db.Float, nullable=False)  # 价格
    market_price = db.Column(db.Float, nullable=False, default=0)  # 市场价格，默认值为0
    inventory = db.Column(db.Integer, nullable=False, default=0)  # 库存，默认值为0
    details = db.Column(db.Text)  #详情
    params = db.Column(db.String(255)) #参数
    category = db.Column(db.String(255)) #类别
    # 通过关联模型 ProductTag 建立关系
    product_tags = db.relationship("ProductTag", back_populates="product", cascade="all, delete-orphan")
    tags = db.relationship("Tags", secondary="product_tag", viewonly=True)

    def __init__(self, product_id, name, price, description='', category='', product_images=None, spec=None, params='', details='',market_price=0, inventory=0, tag=None,tagstatus=0):
        self.product_id = product_id
        self.name = name
        self.price = price
        self.description = description
        self.product_images = product_images or []
        self.spec = spec
        self.category = category
        self.params = params
        self.details = details
        self.market_price = market_price  # 设置市场价格
        self.inventory = inventory  # 设置库存
        self.tag = tag or []  # 设置商品标签，默认为空数组
        self.tagstatus = tagstatus  # 设置标签状态，默认为0

class Tags(db.Model):
    __tablename__ = 'tags'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    tag_products = db.relationship("ProductTag", back_populates="tag", cascade="all, delete-orphan")
    def to_dict(self):
        return {
            'value': self.id,
            'name': self.name
        }

