# -*- coding: utf-8 -*-
"""历史记录路由：列表 / 详情 / 删除

- GET    /api/history       历史记录列表（type 筛选 / 分页 / 按时间倒序 / 数据隔离）
- GET    /api/history/{id}  历史记录详情（区分星座/解梦，返回 input + report）
- DELETE /api/history/{id}  删除历史记录

record_id 全局唯一方案：
    星座记录  → record_id = 原表 id
    解梦记录  → record_id = 原表 id + DREAM_OFFSET（避免两表 id 重叠）
    详情/删除时通过偏移量反解出真实类型与 id。
"""
import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..config import DREAM_OFFSET
from ..database import get_db
from ..deps import get_current_user
from ..models.constellation import ConstellationRecord
from ..models.dream import DreamRecord
from ..models.user import User
from ..utils.response import ApiException, Code, ok

router = APIRouter()


def _encode_record_id(rtype: str, rid: int) -> int:
    """编码全局唯一 record_id"""
    return rid + (DREAM_OFFSET if rtype == 'dream' else 0)


def _decode_record_id(record_id: int) -> tuple:
    """反解 record_id → (type, 真实表 id)"""
    if record_id >= DREAM_OFFSET:
        return 'dream', record_id - DREAM_OFFSET
    return 'constellation', record_id


def _report_summary(report_json: str, field: str, limit: int = 30) -> str:
    """从 report JSON 字符串中提取指定字段的前若干字作为摘要"""
    try:
        report = json.loads(report_json)
        text = report.get(field) or ''
    except Exception:
        text = ''
    text = ' '.join(text.split())
    return text[:limit] if text else ''


def _dream_keyword(content: str) -> str:
    """从梦境内容提取主题关键词（取前 12 个有效字符）"""
    text = ' '.join(content.split())
    return text[:12] if text else '梦境'


def _list_items(db: Session, user_id: int, rtype: str):
    """收集当前用户的两类记录，转成列表项结构，按创建时间倒序"""
    items = []
    if rtype in ('', 'constellation'):
        for r in db.query(ConstellationRecord).filter(ConstellationRecord.user_id == user_id).all():
            items.append({
                'record_id': _encode_record_id('constellation', r.id),
                'type': 'constellation',
                'keyword': r.zodiac_sign,
                'summary': _report_summary(r.report, 'trait'),
                'created_at': (r.created_at or '')[:16],
                '_sort': r.created_at or '',
            })
    if rtype in ('', 'dream'):
        for r in db.query(DreamRecord).filter(DreamRecord.user_id == user_id).all():
            items.append({
                'record_id': _encode_record_id('dream', r.id),
                'type': 'dream',
                'keyword': _dream_keyword(r.dream_content),
                'summary': _report_summary(r.report, 'meaning'),
                'created_at': (r.created_at or '')[:16],
                '_sort': r.created_at or '',
            })
    items.sort(key=lambda x: x['_sort'], reverse=True)
    return items


@router.get('/history')
def list_history(
    record_type: str | None = Query(default=None, alias='type', description='记录类型：constellation / dream'),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """历史记录列表：按创建时间倒序，支持类型筛选与分页，仅返回当前用户记录"""
    rtype = record_type if record_type in ('constellation', 'dream') else ''
    items = _list_items(db, current_user.id, rtype)

    total = len(items)
    total_pages = max(1, (total + page_size - 1) // page_size) if total else 1
    start = (page - 1) * page_size
    page_records = items[start:start + page_size]
    records = [{k: v for k, v in item.items() if k != '_sort'} for item in page_records]

    return ok('成功', {
        'total': total,
        'page': page,
        'page_size': page_size,
        'total_pages': total_pages,
        'records': records,
    })


def _find_record(db: Session, rtype: str, rid: int):
    """按类型与真实 id 查找记录，不存在返回 None"""
    if rtype == 'constellation':
        return db.query(ConstellationRecord).filter(ConstellationRecord.id == rid).first()
    return db.query(DreamRecord).filter(DreamRecord.id == rid).first()


def _record_input(record, rtype: str) -> dict:
    """详情页展示用：记录的输入信息"""
    if rtype == 'constellation':
        return {
            'birth_date': record.birth_date,
            'birth_time': record.birth_time,
            'birth_place': record.birth_place,
            'gender': record.gender,
            'emotion_status': record.emotion_status,
            'occupation': record.occupation,
            'focus': record.focus,
        }
    return {
        'dream_content': record.dream_content,
        'dream_time': record.dream_time,
        'gender': record.gender,
        'age_group': record.age_group,
        'occupation': record.occupation,
        'recent_state': record.recent_state,
        'focus': record.focus,
    }


@router.get('/history/{record_id}')
def history_detail(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """历史记录详情：按类型返回完整 input 与 report"""
    rtype, rid = _decode_record_id(record_id)
    record = _find_record(db, rtype, rid)
    if not record:
        raise ApiException(Code.NOT_FOUND, '该记录不存在或已被删除', 404)
    if record.user_id != current_user.id:
        raise ApiException(Code.FORBIDDEN, '无权访问该记录', 403)

    return ok('成功', {
        'record_id': record_id,
        'type': rtype,
        'created_at': (record.created_at or '')[:16],
        'input': _record_input(record, rtype),
        'report': json.loads(record.report),
    })


@router.delete('/history/{record_id}')
def delete_history(
    record_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """删除历史记录：仅限当前用户自己的记录"""
    rtype, rid = _decode_record_id(record_id)
    record = _find_record(db, rtype, rid)
    if not record:
        raise ApiException(Code.NOT_FOUND, '该记录不存在或已被删除', 404)
    if record.user_id != current_user.id:
        raise ApiException(Code.FORBIDDEN, '无权删除该记录', 403)

    db.delete(record)
    db.commit()
    return ok('删除成功', None)
