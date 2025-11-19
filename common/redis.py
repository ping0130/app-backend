import redis

class RedisService:
    """
    Redis 操作类，封装 Redis 连接及常用操作。
    """
    redis_client = None  # 静态变量，存储 Redis 连接实例

    @classmethod
    def init_app(cls, app):
        """
        在 Flask 启动时初始化 Redis 连接
        :param app: Flask 实例
        """
        cls.redis_client = redis.Redis(
            host=app.config.get("REDIS_HOST", "127.0.0.1"),
            port=app.config.get("REDIS_PORT", 6379),
            db=app.config.get("REDIS_DB", 0),
            password=app.config.get("REDIS_PASSWORD") or None,
            decode_responses=app.config.get("DECODE_RESPONSES", True)
        )

    @classmethod
    def get_redis(cls):
        """
        获取 Redis 连接
        """
        if cls.redis_client is None:
            raise ValueError("Redis 尚未初始化，请先调用 RedisService.init_app(app)")
        return cls.redis_client

    @classmethod
    def store_data(cls, key, value, expire=None):
        """
        设置键值，可选过期时间（秒）
        """
        cls.get_redis().set(key, value, ex=expire)

    @classmethod
    def get_data(cls, key):
        """
        获取键值
        """
        return cls.get_redis().get(key)

    @classmethod
    def delete_key(cls, key):
        """
        删除键
        """
        cls.get_redis().delete(key)

    @classmethod
    def exists_key(cls, key):
        """
        检查键是否存在
        """
        return cls.get_redis().exists(key)

    @classmethod
    def increment_key(cls, key, amount=1):
        """
        递增键值
        """
        return cls.get_redis().incr(key, amount)

    @classmethod
    def expire_key(cls, key, seconds):
        """
        设置键的过期时间
        """
        cls.get_redis().expire(key, seconds)
