from minio import Minio
from minio.error import S3Error
from common.redis import RedisService
from datetime import timedelta
from flask import current_app as app
from urllib.parse import urljoin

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
def get_public_url(object_name):
    """
    公共桶直接返回完整 URL（包含 http/https）
    """
    endpoint = app.config.get('MINIO_ENDPOINT').rstrip('/')  # e.g. "10.10.0.202:30900"
    bucket_name = app.config.get('MINIO_BUCKET_NAME').strip('/')
    object_name = object_name.lstrip('/')
    secure = app.config.get('MINIO_SECURE', False)

    # 自动加上协议前缀
    if not endpoint.startswith(('http://', 'https://')):
        scheme = 'https' if secure else 'http'
        endpoint = f"{scheme}://{endpoint}"

    # 拼接完整 URL
    return f"{endpoint}/{bucket_name}/{object_name}"
def generate_urls(object_names):
    """
    批量生成公共桶 URL
    object_names: list of object_name
    返回 list of URL
    """
    if not object_names:
        return []
    return [get_public_url(obj) for obj in object_names]

generate_presigned_url = get_public_url