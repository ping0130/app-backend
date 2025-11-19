import os
from flask import request
from flask_restful import Resource
from werkzeug.utils import secure_filename
from common.minio_utils import upload_to_minio, generate_presigned_url  # 导入 MinIO 上传工具
import time

# 配置
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}  # 允许上传的文件类型
UPLOAD_FOLDER = 'uploads'  # 本地上传文件夹

# 确保上传文件夹存在
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# 检查文件类型
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# 重命名文件，使用时间戳 + 原文件扩展名
def rename_file(filename):
    # 获取当前时间戳
    timestamp = int(time.time())
    # 获取文件的扩展名
    ext = filename.rsplit('.', 1)[1].lower()
    # 返回新的文件名（例如：1609459200.png）
    return f"{timestamp}.{ext}"

class ProductImageUpload(Resource):
    def post(self):
        from app import app 
        try:
            # 检查上传文件
            if 'file' not in request.files:
                return {"error": "No file part"}, 400
            
            file = request.files['file']
            if file.filename == '':
                return {"error": "No selected file"}, 400

            if not allowed_file(file.filename):
                return {"error": "Invalid file type"}, 400

            # 安全保存文件
            filename = secure_filename(file.filename)
            # 重命名文件
            renamed_filename = rename_file(filename)
            file_path = os.path.join(UPLOAD_FOLDER, renamed_filename)
            file.save(file_path)

            # 生成 MinIO 存储路径
            object_name = f"products/{renamed_filename}"  # 商品图片路径
            
            # 上传文件到 MinIO
            minio_path = upload_to_minio(app, file_path=file_path, object_name=object_name)

            # 上传成功后删除本地临时文件
            if os.path.exists(file_path):
                os.remove(file_path)
            # 生成可访问 URL
            minio_url = generate_presigned_url(object_name)
            # 返回成功响应
            if minio_url:
                return {
                    "message": "File uploaded successfully",
                    "url": minio_url,
                    "file_path": minio_path
                }, 201
            else:
                return {"error": "Failed to upload to MinIO"}, 500

        except Exception as e:
            # 捕获任何未处理的异常
            return {"error": str(e)}, 500
