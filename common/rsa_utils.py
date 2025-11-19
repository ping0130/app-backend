# common/rsa_utils.py
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives import hashes
import base64

# 加载私钥
def load_private_key(path="keys/vue-flask-private.pem"):
    with open(path, "rb") as key_file:
        private_key = serialization.load_pem_private_key(
            key_file.read(),
            password=None,
        )
    return private_key

# 读取公钥
def load_public_key(path="keys/vue-flask-public.pem"):
    with open(path, "rb") as key_file:
        public_key = serialization.load_pem_public_key(
            key_file.read()
        )
    return public_key

# 解密函数
def rsa_decrypt(encrypted_text, private_key):
    encrypted_bytes = base64.b64decode(encrypted_text)  # JSEncrypt 返回的是 Base64
    decrypted_bytes = private_key.decrypt(
        encrypted_bytes,
        padding.PKCS1v15()  # 必须和 JSEncrypt 保持一致
    )
    return decrypted_bytes.decode('utf-8')
