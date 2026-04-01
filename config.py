import os
from datetime import timedelta
from dotenv import load_dotenv
from urllib.parse import quote

load_dotenv()

class Config:
    # ── Database ──────────────────────────────────────────
    # Change these values to match your MySQL setup
    MYSQL_HOST     = os.getenv('MYSQL_HOST',     'localhost')
    MYSQL_PORT     = int(os.getenv('MYSQL_PORT', '3306'))
    MYSQL_USER     = os.getenv('MYSQL_USER',     'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', 'your_password')
    MYSQL_DB       = os.getenv('MYSQL_DB',       'healthai_db')

    SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{MYSQL_USER}:{quote(MYSQL_PASSWORD)}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ── Security ──────────────────────────────────────────
    SECRET_KEY          = os.getenv('SECRET_KEY', 'healthai-secret-change-in-production')
    JWT_SECRET_KEY      = os.getenv('JWT_SECRET_KEY', 'jwt-secret-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)

    # ── ML Models path ────────────────────────────────────
    MODELS_DIR = os.path.join(os.path.dirname(__file__), 'models')
