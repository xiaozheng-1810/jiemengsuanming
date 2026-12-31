# -*- coding: utf-8 -*-
"""认证模块的请求模型（Pydantic）"""
from pydantic import BaseModel


class RegisterRequest(BaseModel):
    """注册请求：用户名、密码、邮箱"""
    username: str
    password: str
    email: str


class LoginRequest(BaseModel):
    """登录请求：账号（用户名或邮箱）、密码、是否记住密码"""
    account: str
    password: str
    remember: bool = False
