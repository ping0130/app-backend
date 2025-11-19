import random
import string
import io
import base64
import uuid
from PIL import Image, ImageDraw, ImageFont
from flask import jsonify
from flask_restful import Resource
from common.redis import RedisService  # 假设 RedisService 是已封装好的 Redis 操作

class CaptchaResource(Resource):
    def get(self):
        # 1. 生成随机验证码文本
        captcha_text = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))

        # 2. 创建一个白色背景的图片
        width, height = 120, 38  # 图片宽高
        image = Image.new('RGB', (width, height), color=(255, 255, 255))  # 白色背景

        # 3. 获取一个字体
        try:
            font = ImageFont.truetype("C:\\devops\\python\\app\\common\Arial.ttf", size=25)  # 使用合适的字体路径
        except IOError:
            font = ImageFont.load_default()  # 如果没有指定字体路径则使用默认字体

        # 4. 创建一个可以在图片上绘制的对象
        draw = ImageDraw.Draw(image)

        # 5. 计算文本大小（使用 textbbox）
        bbox = draw.textbbox((0, 0), captcha_text, font=font)  # 获取文本的bounding box
        text_width, text_height = bbox[2] - bbox[0], bbox[3] - bbox[1]  # 计算宽高

        # 6. 计算文本的位置（居中）
        text_x = (width - text_width) // 2
        text_y = (height - text_height) // 2

        # 7. 设置文本颜色
        text_color = (0, 0, 0)  # 黑色文本

        # 8. 在图片上绘制文本
        draw.text((text_x, text_y), captcha_text, font=font, fill=text_color)

        # 9. 加入一些干扰线（可以选做）
        for _ in range(5):
            start_x = random.randint(0, width)
            start_y = random.randint(0, height)
            end_x = random.randint(0, width)
            end_y = random.randint(0, height)
            draw.line([(start_x, start_y), (end_x, end_y)], fill=(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))

        # 10. 将图片转换为 Base64 编码
        image_bytes = io.BytesIO()
        image.save(image_bytes, format="PNG")
        image_bytes.seek(0)
        b64_str = base64.b64encode(image_bytes.getvalue()).decode('utf-8')

        # 11. 生成唯一ID，用作 redis key
        captcha_id = str(uuid.uuid4())

        # 12. 存入 Redis: key = captcha_id, value = captcha_text
        RedisService.store_data(f"captcha:{captcha_id}", captcha_text, expire=120)

        # 13. 返回给前端
        return jsonify({
            'captcha_id': captcha_id,
            'captcha_img': f"data:image/png;base64,{b64_str}"
        })
