# -*- coding: utf-8 -*-
"""星座分析模块的请求模型（Pydantic）"""
from pydantic import BaseModel


class ConstellationRequest(BaseModel):
    """星座分析请求：7 项个人信息"""
    birth_date: str      # 出生日期 YYYY-MM-DD
    birth_time: str      # 出生时间 HH:MM
    birth_place: str     # 出生地点
    gender: str          # 性别：男 / 女
    emotion_status: str  # 情感状态：单身 / 恋爱 / 已婚
    occupation: str      # 职业身份
    focus: str           # 测算关注点
