# -*- coding: utf-8 -*-
"""周公解梦路由：POST /api/dream

流程：参数校验 → 组装精准提示词 → 调 DeepSeek(10s 超时)
     → AI 输出 JSON 解析与结构校验(重试1次) → 保存记录(关联当前用户) → 返回报告
"""
import json
import re

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import DREAM_OFFSET
from ..database import get_db
from ..deps import get_current_user
from ..models.dream import DreamRecord
from ..models.user import User
from ..schemas.dream import DreamRequest
from ..services.deepseek import call_deepseek
from ..services.prompts import DREAM_SYSTEM_PROMPT, build_dream_prompt
from ..utils.response import ApiException, Code, ok

router = APIRouter()

VALID_AGE_GROUPS = {'18-25', '26-35', '36-45', '46-55', '56+'}
VALID_EVALUATIONS = {'好梦', '普通', '需要注意'}


def _parse_and_validate(raw_text: str) -> dict | None:
    """解析 AI 输出并校验结构（对齐 API 文档 7.3 契约）；校验失败返回 None"""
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

    # 1. meaning：非空字符串
    if not isinstance(report.get('meaning'), str) or not report['meaning'].strip():
        return None

    # 2. interpretation：必含 career / love / health 三个字符串字段
    interpretation = report.get('interpretation')
    if not isinstance(interpretation, dict):
        return None
    for key in ('career', 'love', 'health'):
        if not isinstance(interpretation.get(key), str) or not interpretation[key].strip():
            return None

    # 3. suggestions：数组，长度 3~5
    suggestions = report.get('suggestions')
    if not isinstance(suggestions, list) or not (3 <= len(suggestions) <= 5):
        return None
    if not all(isinstance(s, str) and s.strip() for s in suggestions):
        return None
    report['suggestions'] = [s.strip() for s in suggestions]

    # 4. evaluation：必须在枚举内
    if report.get('evaluation') not in VALID_EVALUATIONS:
        return None

    return report


@router.post('/dream')
def create_dream(
    body: DreamRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """周公解梦：调用 DeepSeek 生成 4 项报告并保存至 dream_records"""
    # ---- 参数清洗与校验（40001） ----
    dream_content = body.dream_content.strip()
    dream_time = body.dream_time.strip()
    gender = body.gender.strip()
    age_group = body.age_group.strip()
    occupation = body.occupation.strip()
    recent_state = body.recent_state.strip()
    focus = body.focus.strip()

    if not dream_content:
        raise ApiException(Code.PARAM_ERROR, '请输入梦境内容', 400)
    if len(dream_content) < 10:
        raise ApiException(Code.PARAM_ERROR, '至少输入 10 个字符', 400)
    if not dream_time:
        raise ApiException(Code.PARAM_ERROR, '请输入做梦时间', 400)
    if not gender:
        raise ApiException(Code.PARAM_ERROR, '请选择性别', 400)
    if age_group not in VALID_AGE_GROUPS:
        raise ApiException(Code.PARAM_ERROR, '请选择年龄段', 400)
    if not occupation:
        raise ApiException(Code.PARAM_ERROR, '请输入职业', 400)
    if not recent_state:
        raise ApiException(Code.PARAM_ERROR, '请输入近期状态', 400)
    if not focus:
        raise ApiException(Code.PARAM_ERROR, '请输入解梦关注点', 400)

    # ---- 组装提示词并调用 AI（超时 10s，失败 50002） ----
    user_prompt = build_dream_prompt(
        dream_content=dream_content,
        dream_time=dream_time,
        gender=gender,
        age_group=age_group,
        occupation=occupation,
        recent_state=recent_state,
        focus=focus,
    )

    # AI 返回后解析失败 → 重试 1 次；结构校验不通过 → 50002
    report = None
    for _ in range(2):
        raw = call_deepseek(
            DREAM_SYSTEM_PROMPT,
            user_prompt,
            timeout_message='解梦中，请稍后再试',
            fail_message='解梦生成失败，请稍后重试',
        )
        report = _parse_and_validate(raw)
        if report is not None:
            break
    if report is None:
        raise ApiException(Code.AI_ERROR, '解梦生成失败，请稍后重试', 500)

    # ---- 保存记录（关联当前用户） ----
    record = DreamRecord(
        user_id=current_user.id,
        dream_content=dream_content,
        dream_time=dream_time,
        gender=gender,
        age_group=age_group,
        occupation=occupation,
        recent_state=recent_state,
        focus=focus,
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

    # record_id 需与历史记录系统一致：解梦记录加偏移量保证全局唯一
    return ok(
        '解梦成功' if record_id is not None else '解梦成功，但记录保存失败，请手动保存',
        {'record_id': (record_id + DREAM_OFFSET) if record_id is not None else None,
         'report': report},
    )
