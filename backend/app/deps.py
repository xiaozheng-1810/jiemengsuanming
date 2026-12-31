# -*- coding: utf-8 -*-
"""认证依赖：从 Authorization: Bearer <token> 校验会话并返回当前用户"""
from fastapi import Depends, Header
from sqlalchemy.orm import Session

from .config import now_str
from .database import get_db
from .models.user import AuthSession, User
from .utils.response import ApiException, Code


def get_current_user(
    authorization: str = Header(default=''),
    db: Session = Depends(get_db),
) -> User:
    """校验 Bearer token，返回当前登录用户；无效或过期抛 40101"""
    if not authorization.startswith('Bearer '):
        raise ApiException(Code.UNAUTHORIZED, '请先登录', 401)
    token = authorization[len('Bearer '):].strip()
    if not token:
        raise ApiException(Code.UNAUTHORIZED, '请先登录', 401)

    session = db.query(AuthSession).filter(AuthSession.token == token).first()
    if not session:
        raise ApiException(Code.UNAUTHORIZED, '请先登录', 401)

    # 会话过期（同格式字符串按字典序比较）
    if session.expires_at < now_str():
        db.delete(session)
        db.commit()
        raise ApiException(Code.UNAUTHORIZED, '请先登录', 401)

    user = db.query(User).filter(User.id == session.user_id).first()
    if not user:
        raise ApiException(Code.UNAUTHORIZED, '请先登录', 401)
    return user
