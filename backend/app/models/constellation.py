# -*- coding: utf-8 -*-
"""星座分析记录模型（对应《开发文档/数据库设计.md》constellation_records 表）"""
from sqlalchemy import Column, ForeignKey, Integer, String, text
from sqlalchemy.orm import relationship

from ..database import Base


class ConstellationRecord(Base):
    """星座分析记录表 constellation_records"""
    __tablename__ = 'constellation_records'

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    birth_date = Column(String, nullable=False)      # 出生日期 YYYY-MM-DD
    birth_time = Column(String, nullable=False)      # 出生时间 HH:MM
    birth_place = Column(String, nullable=False)     # 出生地点
    gender = Column(String, nullable=False)          # 性别
    emotion_status = Column(String, nullable=False)  # 情感状态
    occupation = Column(String, nullable=False)      # 职业身份
    focus = Column(String, nullable=False)           # 测算关注点
    zodiac_sign = Column(String, nullable=False)     # 星座类型
    report = Column(String, nullable=False)          # AI 完整报告（JSON 字符串）
    created_at = Column(String, nullable=True,
                        server_default=text("(datetime('now','localtime'))"))

    user = relationship('User')
