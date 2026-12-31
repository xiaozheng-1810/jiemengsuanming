# -*- coding: utf-8 -*-
"""
统一响应格式与全局异常处理

所有接口统一返回 {code, message, data}：
    - 成功：code=0，data 为业务数据
    - 失败：非 0 业务码，data=null，同时映射对应的 HTTP 状态码
"""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger('uvicorn.error')


class ApiException(Exception):
    """业务异常：携带业务码与对应 HTTP 状态码"""

    def __init__(self, code: int, message: str, http_status: int = 400):
        self.code = code
        self.message = message
        self.http_status = http_status
        super().__init__(message)


class Code:
    """统一业务错误码（约定见《开发文档/API接口设计.md》）"""
    SUCCESS = 0          # 成功
    PARAM_ERROR = 40001  # 参数校验失败
    UNAUTHORIZED = 40101  # 未登录或登录过期
    FORBIDDEN = 40301    # 无权访问他人数据
    NOT_FOUND = 40401    # 资源不存在
    SERVER_ERROR = 50001  # 服务器内部错误
    AI_ERROR = 50002     # AI 调用失败 / 超时


def ok(message: str = '成功', data=None) -> dict:
    """统一成功响应"""
    return {'code': Code.SUCCESS, 'message': message, 'data': data}


def _error_response(code: int, message: str, http_status: int) -> JSONResponse:
    return JSONResponse(
        status_code=http_status,
        content={'code': code, 'message': message, 'data': None},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """注册全局异常处理器，保证任何异常都返回统一响应格式"""

    @app.exception_handler(ApiException)
    async def api_exception_handler(request: Request, exc: ApiException):
        return _error_response(exc.code, exc.message, exc.http_status)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return _error_response(Code.PARAM_ERROR, '参数校验失败', 400)

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        mapping = {
            400: (Code.PARAM_ERROR, '参数校验失败'),
            401: (Code.UNAUTHORIZED, '请先登录'),
            403: (Code.FORBIDDEN, '无权访问'),
            404: (Code.NOT_FOUND, '资源不存在'),
            405: (Code.PARAM_ERROR, '请求方法不正确'),
        }
        code, message = mapping.get(exc.status_code, (Code.SERVER_ERROR, '服务器内部错误'))
        return _error_response(code, message, exc.status_code)

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.error('未处理的异常: %s %s -> %s', request.method, request.url.path, exc)
        return _error_response(Code.SERVER_ERROR, '服务器内部错误', 500)
