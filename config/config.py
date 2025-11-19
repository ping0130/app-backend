import os
import yaml

def load_config(app, config_name):
    """
    加载 YAML 配置文件并更新 Flask 配置
    :param app: Flask 实例
    :param config_name: 环境名称（例如 'dev'、'prod'、'test'）
    """
    config_file = f'config/config_{config_name}.yaml'
    
    if not os.path.exists(config_file):
        raise FileNotFoundError(f"Configuration file {config_file} does not exist")
    
    with open(config_file, 'r',encoding='utf-8') as f:
        config = yaml.safe_load(f)
        
    app.config.update(config)  # 更新 Flask 配置
