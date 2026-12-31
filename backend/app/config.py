# -*- coding: utf-8 -*-
"""全局配置：数据库路径、会话有效期、AI 配置、时间工具函数"""
import os
from datetime import datetime, timedelta

from dotenv import load_dotenv

# 数据库文件路径：backend/star_dream.db
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # backend/
DATABASE_PATH = os.path.join(BACKEND_DIR, 'star_dream.db')
DATABASE_URL = 'sqlite:///' + DATABASE_PATH.replace('\\', '/')

# 加载 backend/.env（AI 配置等敏感信息）
load_dotenv(os.path.join(BACKEND_DIR, '.env'))

# DeepSeek AI 配置（从 .env 读取，不入代码）
DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', '')
DEEPSEEK_BASE_URL = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')
DEEPSEEK_MODEL = os.getenv('DEEPSEEK_MODEL', 'deepseek-v4-flash')

# 会话有效期（秒）：记住密码 7 天 / 未勾选 24 小时
SESSION_7_DAYS = 7 * 24 * 3600
SESSION_24_HOURS = 24 * 3600

# 解梦记录 record_id 偏移量：星座记录用原表 id，解梦记录加此偏移，保证两表 record_id 全局唯一
DREAM_OFFSET = 1_000_000


def now_str() -> str:
    """当前时间，格式 YYYY-MM-DD HH:MM:SS（本地时间）"""
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def future_str(seconds: int) -> str:
    """当前时间 + seconds，格式 YYYY-MM-DD HH:MM:SS"""
    return (datetime.now() + timedelta(seconds=seconds)).strftime('%Y-%m-%d %H:%M:%S')
