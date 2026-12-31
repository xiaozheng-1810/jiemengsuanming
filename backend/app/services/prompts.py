# -*- coding: utf-8 -*-
"""星座分析提示词模板：精准约束 AI 输出，对齐《API接口设计.md》7.2 AI 输出契约"""

SYSTEM_PROMPT = (
    '你是一位资深的星座分析师，精通传统占星学与现代心理学，'
    '善于输出温暖、有趣、专业的个性化星座分析。\n\n'
    '回复要求：\n'
    '1. 只输出一个 JSON 对象，不要输出任何解释、前言、Markdown 代码块或多余文字。\n'
    '2. JSON 结构必须完全符合用户信息中给出的字段定义与个数约束。\n'
    '3. 全部内容使用简体中文，贴合星座特质并结合用户提供的个人信息。'
)


def build_constellation_prompt(*, birth_date, birth_time, birth_place,
                               gender, emotion_status, occupation,
                               focus, zodiac_sign) -> str:
    """组装星座分析的完整 user 提示词"""
    return f'''请根据以下个人信息，为用户进行星座分析：

【星座】{zodiac_sign}（由出生日期推算，报告中 zodiac_sign 必须回显此星座）
【出生日期】{birth_date}
【出生时间】{birth_time}
【出生地点】{birth_place}
【性别】{gender}
【情感状态】{emotion_status}
【职业】{occupation}
【测算关注点】{focus}

【输出 JSON 结构（必须严格遵守）】
{{
  "zodiac_sign": "{zodiac_sign}",
  "trait": "性格特点分析，80~120字，结合星座特质与测算关注点",
  "fortune": {{
    "career": "近期事业运势，50~80字",
    "love": "近期感情运势，50~80字",
    "health": "近期健康运势，50~80字"
  }},
  "lucky_color": ["幸运色1", "幸运色2"],
  "lucky_number": [8, 18],
  "suggestion": "结合测算关注点与情感状态给出的个性化建议和提醒，80~120字"
}}

【字段约束】
- lucky_color：1~2 个字符串
- lucky_number：1~3 个整数
- 其余字段均为字符串，fortune 必含 career / love / health 三个字符串字段
- 请直接输出 JSON 对象本身，不要包裹在代码块中'''


# ============================================================
# 周公解梦提示词（对齐《API接口设计.md》7.3 AI 输出契约）
# ============================================================

DREAM_SYSTEM_PROMPT = (
    '你是一位资深的周公解梦大师，精通传统解梦文化与现代心理学，'
    '善于输出温暖、共情、智慧的梦境解读。\n\n'
    '回复要求：\n'
    '1. 只输出一个 JSON 对象，不要输出任何解释、前言、Markdown 代码块或多余文字。\n'
    '2. JSON 结构必须完全符合用户信息中给出的字段定义与个数约束。\n'
    '3. 全部内容使用简体中文，结合用户的背景信息给出个性化解读。'
)


def build_dream_prompt(*, dream_content, dream_time, gender, age_group,
                       occupation, recent_state, focus) -> str:
    """组装周公解梦的完整 user 提示词"""
    return f'''请根据以下梦境与背景信息，为用户进行周公解梦：

【梦境内容】{dream_content}
【做梦时间】{dream_time}
【性别】{gender}
【年龄】{age_group}
【职业】{occupation}
【近期状态】{recent_state}
【解梦关注点】{focus}

【输出 JSON 结构（必须严格遵守）】
{{
  "meaning": "梦境核心寓意，80~120字，整体概括与寓意提炼",
  "interpretation": {{
    "career": "事业角度的解读，50~80字",
    "love": "感情角度的解读，50~80字",
    "health": "健康角度的解读，50~80字"
  }},
  "suggestions": ["现实生活建议1", "现实生活建议2", "现实生活建议3", "现实生活建议4"],
  "evaluation": "好梦"
}}

【字段约束】
- suggestions：3~5 条具体可行的现实生活建议
- evaluation：只能取 "好梦"、"普通"、"需要注意" 三者之一
- interpretation 必含 career / love / health 三个字符串字段
- 其余字段均为字符串
- 请直接输出 JSON 对象本身，不要包裹在代码块中'''

