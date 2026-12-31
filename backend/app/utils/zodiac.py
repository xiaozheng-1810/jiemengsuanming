# -*- coding: utf-8 -*-
"""星座推算工具：根据出生月/日推算十二星座"""

# (月份, 该星座起始日, 星座名)，依次对应边界
_ZODIAC_BOUNDARIES = [
    (1, 20, '水瓶座'),
    (2, 19, '双鱼座'),
    (3, 21, '白羊座'),
    (4, 20, '金牛座'),
    (5, 21, '双子座'),
    (6, 22, '巨蟹座'),
    (7, 23, '狮子座'),
    (8, 23, '处女座'),
    (9, 23, '天秤座'),
    (10, 24, '天蝎座'),
    (11, 23, '射手座'),
    (12, 22, '摩羯座'),
]


def get_zodiac(month: int, day: int) -> str:
    """根据出生月份与日期推算星座名称"""
    for index, (m, d, name) in enumerate(_ZODIAC_BOUNDARIES):
        if month == m:
            if day >= d:
                return name
            # 早于当月起始日 → 属于上一个星座
            prev = _ZODIAC_BOUNDARIES[index - 1]
            return prev[2]
    return '水瓶座'
