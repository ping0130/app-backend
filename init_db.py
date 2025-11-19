# init_db.py
from app import app
from models import db  # 导入你定义的模型类
from sqlalchemy.exc import SQLAlchemyError, OperationalError

def init_db():
    with app.app_context():  # 确保使用 Flask 应用上下文
        try:
            # 检查数据库连接
            print("正在检查数据库连接...")
            connection = db.engine.connect()  # 尝试建立数据库连接
            connection.close()  # 关闭连接

            print("数据库连接成功！")

            # 开始创建数据库表
            print("开始创建数据库表...")
            db.create_all()  # 创建数据库表
    
            print("数据库表已成功创建！")
        
        except OperationalError as e:
            print(f"数据库连接错误: {e}")  # 捕获数据库连接错误并输出详细信息
        except SQLAlchemyError as e:
            print(f"SQLAlchemy 错误: {e}")  # 捕获 SQLAlchemy 错误并输出详细信息
        except Exception as e:
            print(f"发生其他错误: {e}")  # 捕获其他类型的错误并输出详细信息
        finally:
            print("完成数据库表创建过程.")

if __name__ == '__main__':
    init_db()
