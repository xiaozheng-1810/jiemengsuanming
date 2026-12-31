# -*- coding: utf-8 -*-
"""周公解梦模块的请求模型（Pydantic）"""
from pydantic import BaseModel


class DreamRequest(BaseModel):
    """周公解梦请求：7 项输入"""
    dream_content: str   # 梦境内容（≥10 字符）
    dream_time: str      # 做梦时间（如：昨晚 / 三天前）
    gender: str          # 性别：男 / 女
    age_group: str       # 年龄段：18-25 / 26-35 / 36-45 / 46-55 / 56+
    occupation: str      # 职业
    recent_state: str    # 近期状态
    focus: str           # 解梦关注点
