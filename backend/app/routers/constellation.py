# -*- coding: utf-8 -*-
"""星座分析路由：POST /api/constellation

流程：参数校验 → 推算星座 → 组装精准提示词 → 调 DeepSeek(10s 超时)
     → AI 输出 JSON 解析与结构校验(重试1次) → 保存记录(关联当前用户) → 返回报告
"""
import json
import re

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models.constellation import ConstellationRecord
from ..models.user import User
from ..schemas.constellation import ConstellationRequest
from ..services.deepseek import call_deepseek
from ..services.prompts import SYSTEM_PROMPT, build_constellation_prompt
from ..utils.response import ApiException, Code, ok
from ..utils.zodiac import get_zodiac

router = APIRouter()


def _parse_and_validate(raw_text: str, zodiac_sign: str) -> dict | None:
    """解析 AI 输出并校验结构（对齐 API 文档 7.2 契约）；校验失败返回 None"""
    # 清理可能存在的 Markdown 代码块包裹
    text = raw_text.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    try:
        report = json.loads(text)
    except Exception:
        return None
    if not isinstance(report, dict):
        return None

    # 1. zodiac_sign：非空，回显后端推算的星座
    if not isinstance(report.get('zodiac_sign'), str) or not report['zodiac_sign'].strip():
        return None
    report['zodiac_sign'] = zodiac_sign

    # 2. trait：非空字符串
    if not isinstance(report.get('trait'), str) or not report['trait'].strip():
        return None

    # 3. fortune：必含 career / love / health 三个字符串字段
    fortune = report.get('fortune')
    if not isinstance(fortune, dict):
        return None
    for key in ('career', 'love', 'health'):
        if not isinstance(fortune.get(key), str) or not fortune[key].strip():
            return None

    # 4. lucky_color：数组，长度 1~2
    colors = report.get('lucky_color')
    if not isinstance(colors, list) or not (1 <= len(colors) <= 2):
        return None
    if not all(isinstance(c, str) and c.strip() for c in colors):
        return None
    report['lucky_color'] = [c.strip() for c in colors]

    # 5. lucky_number：数组，长度 1~3，元素为整数
    numbers = report.get('lucky_number')
    if not isinstance(numbers, list) or not (1 <= len(numbers) <= 3):
        return None
    try:
        report['lucky_number'] = [int(n) for n in numbers]
    except (TypeError, ValueError):
        return None

    # 6. suggestion：非空字符串
    if not isinstance(report.get('suggestion'), str) or not report['suggestion'].strip():
        return None

    return report


@router.post('/constellation')
def create_constellation(
    body: ConstellationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """星座分析：调用 DeepSeek 生成 6 项报告并保存至 constellation_records"""
    # ---- 参数清洗与校验（40001） ----
    birth_date = body.birth_date.strip()
    birth_time = body.birth_time.strip()
    birth_place = body.birth_place.strip()
    gender = body.gender.strip()
    emotion_status = body.emotion_status.strip()
    occupation = body.occupation.strip()
    focus = body.focus.strip()

    if not all([birth_date, birth_time, birth_place, gender, emotion_status, occupation, focus]):
        raise ApiException(Code.PARAM_ERROR, '请填写完整的星座分析信息', 400)

    m = re.fullmatch(r'(\d{4})-(\d{2})-(\d{2})', birth_date)
    if not m:
        raise ApiException(Code.PARAM_ERROR, '出生日期格式不正确', 400)
    year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not (1970 <= year <= 2010) or not (1 <= month <= 12) or not (1 <= day <= 31):
        raise ApiException(Code.PARAM_ERROR, '出生日期不正确', 400)

    mt = re.fullmatch(r'(\d{2}):(\d{2})', birth_time)
    if not mt or not (0 <= int(mt.group(1)) <= 23) or not (0 <= int(mt.group(2)) <= 59):
        raise ApiException(Code.PARAM_ERROR, '出生时间格式不正确', 400)

    # ---- 推算星座 ----
    zodiac_sign = get_zodiac(month, day)

    # ---- 组装提示词并调用 AI（超时 10s，失败 50002） ----
    user_prompt = build_constellation_prompt(
        birth_date=birth_date,
        birth_time=birth_time,
        birth_place=birth_place,
        gender=gender,
        emotion_status=emotion_status,
        occupation=occupation,
        focus=focus,
        zodiac_sign=zodiac_sign,
    )

    # AI 返回后解析失败 → 重试 1 次；结构校验不通过 → 50002
    report = None
    for _ in range(2):
        raw = call_deepseek(SYSTEM_PROMPT, user_prompt)
        report = _parse_and_validate(raw, zodiac_sign)
        if report is not None:
            break
    if report is None:
        raise ApiException(Code.AI_ERROR, '分析生成失败，请稍后重试', 500)

    # ---- 保存记录（关联当前用户） ----
    record = ConstellationRecord(
        user_id=current_user.id,
        birth_date=birth_date,
        birth_time=birth_time,
        birth_place=birth_place,
        gender=gender,
        emotion_status=emotion_status,
        occupation=occupation,
        focus=focus,
        zodiac_sign=zodiac_sign,
        report=json.dumps(report, ensure_ascii=False),
    )
    # 落库失败时仍返回报告，并按 PRD 提示记录保存失败
    record_id = None
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
        record_id = record.id
    except Exception:
        db.rollback()

    return ok(
        '分析成功' if record_id is not None else '分析成功，但记录保存失败，请手动保存',
        {'record_id': record_id, 'zodiac_sign': zodiac_sign, 'report': report},
    )
