from minio import Minio
from minio.error import S3Error
from common.redis import RedisService
from datetime import timedelta
from flask import current_app as app

def get_minio_client(app):
    """根据 Flask 配置创建 MinIO 客户端"""
    minio_config = app.config  # 获取 Flask 配置

    # 从 Flask 配置中读取 MinIO 信息
    minio_endpoint = minio_config.get('MINIO_ENDPOINT')
    minio_access_key = minio_config.get('MINIO_ACCESS_KEY')
    minio_secret_key = minio_config.get('MINIO_SECRET_KEY')
    minio_secure = minio_config.get('MINIO_SECURE', False)  # 默认使用 HTTP

    # 创建 MinIO 客户端
    minio_client = Minio(
        minio_endpoint,
        access_key=minio_access_key,
        secret_key=minio_secret_key,
        secure=minio_secure  # 使用从配置文件中读取的 secure 配置
    )
    return minio_client

def upload_to_minio(app, file_path, object_name):
    """
    上传本地文件到 MinIO
    """
    minio_client = get_minio_client(app)
    bucket_name = app.config.get('MINIO_BUCKET_NAME')
    # 确保 Bucket 存在
    if not minio_client.bucket_exists(bucket_name):
        minio_client.make_bucket(bucket_name)

    try:
        # 上传文件到 MinIO
        minio_client.fput_object(bucket_name, object_name, file_path)
        return object_name  
    except S3Error as e:
        print(f"上传文件到 MinIO 失败: {e}")
        return None
# ---------------- 生成预签名 URL ----------------
def generate_presigned_url(app, object_name, expire_seconds=2000):
    """
    生成可访问的预签名 URL
    支持 Redis 缓存，如果缓存失效会重新生成
    """
    cache_key = f"minio_url:{object_name}"
    url = RedisService.get_data(cache_key)
    if url:
        return url

    minio_client = get_minio_client(app)
    bucket_name = app.config.get('MINIO_BUCKET_NAME')

    try:
        url = minio_client.presigned_get_object(
            bucket_name,
            object_name,
            expires=timedelta(seconds=expire_seconds)  # 使用 timedelta 避免 total_seconds 错误
        )
        RedisService.store_data(cache_key, url, expire=expire_seconds-30)
        return url
    except S3Error as e:
        print(f"生成预签名 URL 失败: {e}")
        return None
def generate_urls(file_paths, expire_seconds=2000):
    return [url for url in (generate_presigned_url(app, path, expire_seconds) for path in file_paths or []) if url]