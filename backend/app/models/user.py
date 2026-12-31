# -*- coding: utf-8 -*-
"""用户与会话数据模型（对应《开发文档/数据库设计.md》users / sessions 表）"""
from sqlalchemy import Column, ForeignKey, Integer, String, text
from sqlalchemy.orm import relationship

from ..database import Base


class User(Base):
    """用户表 users"""
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String, unique=True, nullable=False)   # 用户名，唯一
    password = Column(String, nullable=False)                # 密码（项目约束：明文存储）
    email = Column(String, unique=True, nullable=False)      # 邮箱，唯一
    created_at = Column(String, nullable=True,
                        server_default=text("(datetime('now','localtime'))"))  # 注册时间

    sessions = relationship('AuthSession', back_populates='user')


class AuthSession(Base):
    """登录会话表 sessions"""
    __tablename__ = 'sessions'

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    token = Column(String, unique=True, nullable=False, index=True)  # 登录令牌，唯一
    remember = Column(Integer, default=0, nullable=False)            # 是否记住密码（0/1）
    expires_at = Column(String, nullable=False)                      # 过期时间 YYYY-MM-DD HH:MM:SS
    created_at = Column(String, nullable=True,
                        server_default=text("(datetime('now','localtime'))"))

    user = relationship('User', back_populates='sessions')
