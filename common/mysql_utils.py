import pymysql
import logging

class MySQLHelper:
    def __init__(self, app):
        """
        初始化 MySQL 连接，并加载配置。
        :param app: Flask 实例，包含 MySQL 配置。
        """
        config = app.config
        try:
            self.conn = pymysql.connect(
                host=config.get("MYSQL_HOST", "localhost"),  # 默认值为 localhost
                port=config.get("MYSQL_PORT", 3306),  # 默认 MySQL 端口
                user=config.get("MYSQL_USER", "root"),  # 默认 root 用户
                password=config.get("MYSQL_PASSWORD", ""),  # 默认空密码
                db=config.get("MYSQL_DB", "test_db"),  # 默认数据库
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
            self.cursor = self.conn.cursor()
        except Exception as e:
            logging.error(f"数据库连接失败: {e}")
            raise

    def query(self, sql, params=None):
        """
        执行查询语句，返回查询结果。
        :param sql: SQL 查询语句
        :param params: 查询参数
        :return: 查询结果，列表形式
        """
        try:
            self.cursor.execute(sql, params)
            return self.cursor.fetchall()
        except Exception as e:
            logging.error(f"执行查询出错: {e}")
            raise

    def execute(self, sql, params=None):
        """
        执行增、删、改操作（如 INSERT, DELETE, UPDATE）。
        :param sql: SQL 执行语句
        :param params: 执行参数
        :return: 影响的行数
        """
        try:
            self.cursor.execute(sql, params)
            self.conn.commit()
            return self.cursor.rowcount
        except Exception as e:
            logging.error(f"执行 SQL 出错: {e}")
            self.conn.rollback()
            raise

    def execute_many(self, sql, param_list):
        """
        执行批量插入、删除或更新操作。
        :param sql: 执行语句
        :param param_list: 参数列表
        :return: None
        """
        try:
            self.cursor.executemany(sql, param_list)
            self.conn.commit()
        except Exception as e:
            logging.error(f"执行批量操作出错: {e}")
            self.conn.rollback()
            raise

    def close(self):
        """
        关闭数据库连接。
        """
        try:
            self.cursor.close()
            self.conn.close()
        except Exception as e:
            logging.error(f"关闭数据库连接出错: {e}")
            raise
