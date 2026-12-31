# -*- coding: utf-8 -*-
"""认证模块路由：注册、登录、退出登录、获取当前用户"""
import re
import secrets

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from ..config import SESSION_24_HOURS, SESSION_7_DAYS, future_str
from ..database import get_db
from ..deps import get_current_user
from ..models.user import AuthSession, User
from ..schemas.auth import LoginRequest, RegisterRequest
from ..utils.response import ApiException, Code, ok

router = APIRouter()

# 格式校验规则（与需求文档一致）
USERNAME_RE = re.compile(r'^[一-龥a-zA-Z0-9_]{3,20}$')
EMAIL_RE = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')


@router.post('/register')
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    """用户注册：校验格式与唯一性后创建账号（密码明文存储，项目约束）"""
    username = body.username.strip()
    email = body.email.strip()
    password = body.password

    # 格式校验：用户名 3~20（中文/字母/数字/下划线）、密码 6~20、标准邮箱
    if not USERNAME_RE.match(username) or not (6 <= len(password) <= 20) or not EMAIL_RE.match(email):
        raise ApiException(Code.PARAM_ERROR, '用户名/密码/邮箱格式不正确', 400)

    if db.query(User).filter(User.username == username).first():
        raise ApiException(Code.PARAM_ERROR, '用户名已存在', 400)
    if db.query(User).filter(User.email == email).first():
        raise ApiException(Code.PARAM_ERROR, '邮箱已被注册', 400)

    user = User(username=username, password=password, email=email)
    db.add(user)
    db.commit()
    db.refresh(user)

    return ok('注册成功', {'user_id': user.id, 'username': user.username})


@router.post('/login')
def login(body: LoginRequest, db: Session = Depends(get_db)):
    """用户登录：账号（用户名或邮箱）+ 密码校验，remember 决定会话有效期并颁发 token"""
    account = body.account.strip()
    password = body.password

    if not account:
        raise ApiException(Code.PARAM_ERROR, '账号不能为空', 400)
    if not password:
        raise ApiException(Code.PARAM_ERROR, '密码不能为空', 400)

    # 账号可为用户名或邮箱；密码不匹配统一返回 40101，避免泄露账号信息
    user = db.query(User).filter((User.username == account) | (User.email == account)).first()
    if not user or user.password != password:
        raise ApiException(Code.UNAUTHORIZED, '用户名或密码错误', 401)

    # 会话有效期：记住密码 7 天 / 未勾选 24 小时
    expires_in = SESSION_7_DAYS if body.remember else SESSION_24_HOURS
    token = secrets.token_hex(32)
    session = AuthSession(
        user_id=user.id,
        token=token,
        remember=1 if body.remember else 0,
        expires_at=future_str(expires_in),
    )
    db.add(session)
    db.commit()

    return ok('登录成功', {
        'token': token,
        'expires_in': expires_in,
        'user': {'user_id': user.id, 'username': user.username, 'email': user.email},
    })


@router.post('/logout')
def logout(authorization: str = Header(default=''), db: Session = Depends(get_db)):
    """退出登录：删除当前会话；会话已失效时仍可正常退出（需求约定）"""
    token = authorization[len('Bearer '):].strip() if authorization.startswith('Bearer ') else ''
    if token:
        session = db.query(AuthSession).filter(AuthSession.token == token).first()
        if session:
            db.delete(session)
            db.commit()
    return ok('退出登录成功', None)


@router.get('/user')
def get_user_info(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return ok('成功', {
        'user_id': current_user.id,
        'username': current_user.username,
        'email': current_user.email,
        'created_at': current_user.created_at,
    })
