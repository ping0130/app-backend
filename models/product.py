from flask_sqlalchemy import SQLAlchemy
from models import db
from datetime import datetime
from sqlalchemy.dialects.mysql import JSON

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
    file_path = db.Column(db.String(1024), nullable=True)  # MinIO 文件路径
    detail_images = db.Column(db.JSON)
    spec = db.Column(JSON, nullable=True)
    description = db.Column(db.Text)  # 描述
    details = db.Column(db.Text)  #详情
    params = db.Column(db.String(255)) #参数
    category = db.Column(db.String(255)) #类别
    # 通过关联模型 ProductTag 建立关系
    product_tags = db.relationship("ProductTag", back_populates="product", cascade="all, delete-orphan")
    tags = db.relationship("Tags", secondary="product_tag", viewonly=True)

    def __init__(self, product_id, name, description='', category='', 
                product_images=None, detail_images=None, spec=None, params='', details='', 
                 tag=None,tagstatus=0,file_path=None):
        self.product_id = product_id
        self.name = name
        self.description = description
        self.product_images = product_images or []
        self.detail_images = detail_images or []  # 新增字段初始化
        self.file_path = file_path
        self.spec = spec
        self.category = category
        self.params = params
        self.details = details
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

# 商品规格表
class ProductSpec(db.Model):
    __tablename__ = "product_specs"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True, comment="规格ID")
    spec_name = db.Column(db.String(255), nullable=False, comment="规格名称，如500g/份，1kg/袋")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    def to_dict(self):
        return {
            "id": self.id,
            "spec_name": self.spec_name,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }
    
class ProductSKU(db.Model):
    __tablename__ = "product_sku"
    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    # 商品逻辑上保留 product_id，业务层可用作分类或关联，不强制外键
    product_id = db.Column(db.BigInteger, nullable=False)  
    spec_name = db.Column(db.String(50), nullable=False)   # 规格名称
    sku_code = db.Column(db.String(50), unique=True)       # SKU 编码
    price = db.Column(db.Numeric(10,2), nullable=False)   # 价格
    stock = db.Column(db.Integer, default=0)              # 库存
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# 商品参数表
class ProductParam(db.Model):
    __tablename__ = "product_params"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True, comment="参数ID")
    param_name = db.Column(db.String(100), nullable=False, comment="参数名称，如产地、糖度")
    param_value = db.Column(db.String(255), nullable=False, comment="参数值，如山东烟台、12%")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# 商品图片表
class ProductImage(db.Model):
    __tablename__ = "product_images"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True, comment="图片ID")
    product_id = db.Column(db.BigInteger, nullable=False, index=True, comment="商品ID（逻辑关联 products.id）")
    file_path = db.Column(db.String(500), nullable=False, comment="图片存储路径（MinIO 对象存储路径）")
    url = db.Column(db.String(500), nullable=True, comment="访问 URL（可通过 MinIO 预签名生成）")
    sort_order = db.Column(db.Integer, default=0, comment="排序")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)