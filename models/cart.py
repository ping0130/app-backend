from flask_sqlalchemy import SQLAlchemy
from models import db
from datetime import datetime

class CartItem(db.Model):
    __tablename__ = "cart"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    user_id = db.Column(db.BigInteger, nullable=False, index=True)      # 用户 ID
    product_id = db.Column(db.BigInteger, nullable=False, index=True)   # 商品 ID
    quantity = db.Column(db.Integer, default=1, nullable=False)
    sku_id = db.Column(db.BigInteger, nullable=True, index=True)       # 商品规格 ID
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
