# -*- coding: utf-8 -*-
"""星梦智能助手 FastAPI 应用入口"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  确保模型注册到 Base.metadata
from .database import Base, engine
from .routers import auth, constellation, dream, history
from .utils.response import register_exception_handlers

app = FastAPI(
    title='星梦智能助手',
    description='AI 驱动的星座分析与梦境解读应用',
    version='0.1.0',
)

# 跨域配置（开发阶段允许所有来源，供前端调试）
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=False,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 建表（幂等：已存在的表不会重建）
Base.metadata.create_all(bind=engine)

# 全局统一异常处理
register_exception_handlers(app)

# 路由注册
app.include_router(auth.router, prefix='/api', tags=['认证'])
app.include_router(constellation.router, prefix='/api', tags=['星座分析'])
app.include_router(dream.router, prefix='/api', tags=['周公解梦'])
app.include_router(history.router, prefix='/api', tags=['历史记录'])
