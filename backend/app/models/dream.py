# -*- coding: utf-8 -*-
"""周公解梦记录模型（对应《开发文档/数据库设计.md》dream_records 表）"""
from sqlalchemy import Column, ForeignKey, Integer, String, text
from sqlalchemy.orm import relationship

from ..database import Base


class DreamRecord(Base):
    """解梦记录表 dream_records"""
    __tablename__ = 'dream_records'

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    dream_content = Column(String, nullable=False)   # 梦境内容（≥10 字符）
    dream_time = Column(String, nullable=False)      # 做梦时间
    gender = Column(String, nullable=False)          # 性别
    age_group = Column(String, nullable=False)       # 年龄段
    occupation = Column(String, nullable=False)      # 职业
    recent_state = Column(String, nullable=False)    # 近期状态
    focus = Column(String, nullable=False)           # 解梦关注点
    report = Column(String, nullable=False)          # AI 完整报告（JSON 字符串）
    created_at = Column(String, nullable=True,
                        server_default=text("(datetime('now','localtime'))"))

    user = relationship('User')
