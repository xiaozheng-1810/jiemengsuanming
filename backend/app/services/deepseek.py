# -*- coding: utf-8 -*-
"""
DeepSeek API 客户端封装

基于 OpenAI 兼容协议调用 DeepSeek：
    base_url: https://api.deepseek.com
    model:   deepseek-v4-flash
超时 10 秒，超时/失败按《API接口设计.md》返回 50002 友好提示。
错误文案可通过参数定制：星座分析用默认"分析中/分析生成失败"，周公解梦传"解梦中/解梦生成失败"。
"""
from openai import OpenAI

from ..config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL
from ..utils.response import ApiException, Code

# 客户端实例（10 秒超时）
_client = OpenAI(api_key=DEEPSEEK_API_KEY or 'not-set', base_url=DEEPSEEK_BASE_URL, timeout=10)


def call_deepseek(
    system_prompt: str,
    user_prompt: str,
    timeout_message: str = '分析中，请稍后再试',
    fail_message: str = '分析生成失败，请稍后重试',
) -> str:
    """调用 DeepSeek 聊天补全，返回模型文本内容。

    超时 → 抛 50002(timeout_message)；其他失败 → 抛 50002(fail_message)。
    """
    try:
        resp = _client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': user_prompt},
            ],
            max_tokens=2000,
            temperature=0.7,
        )
    except Exception as exc:  # noqa: BLE001 统一转为业务错误
        # 区分超时与普通失败
        if isinstance(exc, TimeoutError) or 'timeout' in str(exc).lower():
            raise ApiException(Code.AI_ERROR, timeout_message, 500) from exc
        raise ApiException(Code.AI_ERROR, fail_message, 500) from exc

    if not resp.choices or not resp.choices[0].message.content:
        raise ApiException(Code.AI_ERROR, fail_message, 500)
    return resp.choices[0].message.content.strip()
