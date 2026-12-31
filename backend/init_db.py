# -*- coding: utf-8 -*-
"""
星梦智能助手 - 数据库初始化脚本

按《开发文档/数据库设计.md》第 4 节建表 SQL 创建 SQLite 数据库。
数据库文件：backend/star_dream.db（与脚本同目录）
仅使用 Python 标准库 sqlite3，无需安装任何依赖。

可重复执行（所有建表均使用 IF NOT EXISTS），不会破坏已有数据。

运行方式：
    cd backend
    python init_db.py
"""
import os
import sqlite3

# 数据库文件路径：backend/star_dream.db
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'star_dream.db')

# 建表 SQL（摘自《开发文档/数据库设计.md》第 4 节）
SCHEMA_SQL = """
-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT    NOT NULL UNIQUE,           -- 用户名，唯一
    password   TEXT    NOT NULL,                  -- 密码（明文）
    email      TEXT    NOT NULL UNIQUE,           -- 邮箱，唯一
    created_at TEXT DEFAULT (datetime('now', 'localtime')) -- 注册时间
);

-- 星座分析记录表
CREATE TABLE IF NOT EXISTS constellation_records (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL,
    birth_date     TEXT    NOT NULL,              -- 出生日期 YYYY-MM-DD
    birth_time     TEXT    NOT NULL,              -- 出生时间 HH:MM
    birth_place    TEXT    NOT NULL,              -- 出生地点
    gender         TEXT    NOT NULL,              -- 性别
    emotion_status TEXT    NOT NULL,              -- 情感状态
    occupation     TEXT    NOT NULL,              -- 职业身份
    focus          TEXT    NOT NULL,              -- 测算关注点
    zodiac_sign    TEXT    NOT NULL,              -- 星座类型
    report         TEXT    NOT NULL,              -- AI 完整报告
    created_at     TEXT DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 解梦记录表
CREATE TABLE IF NOT EXISTS dream_records (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL,
    dream_content TEXT    NOT NULL,               -- 梦境内容（≥10 字符）
    dream_time    TEXT    NOT NULL,               -- 做梦时间
    gender        TEXT    NOT NULL,               -- 性别
    age_group     TEXT    NOT NULL,               -- 年龄段
    occupation    TEXT    NOT NULL,               -- 职业
    recent_state  TEXT    NOT NULL,               -- 近期状态
    focus         TEXT    NOT NULL,               -- 解梦关注点
    report        TEXT    NOT NULL,               -- AI 完整报告
    created_at    TEXT DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 索引（提升历史记录查询性能：按用户 + 时间倒序）
CREATE INDEX IF NOT EXISTS idx_constellation_user_time ON constellation_records (user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_dream_user_time           ON dream_records (user_id, created_at);

-- 登录会话表（记住密码 7 天 / 未勾选 24 小时）
CREATE TABLE IF NOT EXISTS sessions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    token      TEXT    NOT NULL UNIQUE,        -- 登录令牌
    remember   INTEGER DEFAULT 0,              -- 是否记住密码（0/1）
    expires_at TEXT NOT NULL,                  -- 过期时间
    created_at TEXT DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
"""


def init_db():
    """创建数据库文件与全部表结构，返回表清单"""
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        # 读取表清单
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        tables = [row[0] for row in cursor.fetchall()]
        return tables
    finally:
        conn.close()


if __name__ == '__main__':
    tables = init_db()
    print('数据库初始化完成: %s' % DB_PATH)
    print('表清单 (%d 张): %s' % (len(tables), ', '.join(tables)))
