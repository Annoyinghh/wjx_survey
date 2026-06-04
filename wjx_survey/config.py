import os
from dotenv import load_dotenv

# 优先加载本地 .env 文件（本地开发）
_config_dir = os.path.dirname(os.path.abspath(__file__))
_env_path = os.path.join(_config_dir, '.env')
_env_local_path = os.path.join(_config_dir, '.env.local')
if os.path.exists(_env_path):
    load_dotenv(_env_path, encoding='utf-8')
elif os.path.exists(_env_local_path):
    load_dotenv(_env_local_path, encoding='utf-8')

# 获取运行环境
ENV = os.getenv('FLASK_ENV', 'local')

# 获取数据库连接配置
DATABASE_URL = os.getenv('DATABASE_URL')
DB_HOST = os.getenv('DB_HOST')

if DATABASE_URL:
    # 云端模式：使用PostgreSQL
    DB_TYPE = 'postgresql'
    print(f"[CONFIG] 使用 PostgreSQL (云端模式)")
    DB_CONFIG = {'database_url': DATABASE_URL}
elif DB_HOST:
    # 明确配置了 MySQL
    DB_TYPE = 'mysql'
    print(f"[CONFIG] 使用 MySQL (本地开发)")
    DB_CONFIG = {
        'host': DB_HOST,
        'port': int(os.getenv('DB_PORT', 3306)),
        'user': os.getenv('DB_USER', 'root'),
        'password': os.getenv('DB_PASSWORD', '123456'),
        'database': os.getenv('DB_NAME', 'wjx_survey'),
        'charset': 'utf8mb4',
        'autocommit': True
    }
else:
    # 默认模式：使用 SQLite (零配置)
    DB_TYPE = 'sqlite'
    print(f"[CONFIG] 使用 SQLite (极致部署模式)")
    DB_CONFIG = {
        'database': 'wjx_survey.db'
    }

# Flask 配置
SECRET_KEY = os.getenv('SECRET_KEY', 'wjx_survey_secret_key')

DEBUG = os.getenv('DEBUG', 'True').lower() == 'true' if ENV == 'local' else False

# 问卷填写器使用 HTTP 模式（云端兼容）
print(f"[CONFIG] 填写器模式: HTTP")
