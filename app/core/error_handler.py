from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from app.core.logging import get_logger

logger = get_logger("error_handler")


class AppError(Exception):
    def __init__(self, code: int = 400, message: str = "请求错误"):
        self.code = code
        self.message = message


class NotFoundError(AppError):
    def __init__(self, message: str = "资源不存在"):
        super().__init__(code=404, message=message)


class UnauthorizedError(AppError):
    def __init__(self, message: str = "未授权"):
        super().__init__(code=401, message=message)


class ForbiddenError(AppError):
    def __init__(self, message: str = "权限不足"):
        super().__init__(code=403, message=message)


class ValidationError(AppError):
    def __init__(self, message: str = "参数校验失败"):
        super().__init__(code=422, message=message)


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "-")
    logger.warning(
        "AppError: code=%d message=%s path=%s",
        exc.code,
        exc.message,
        str(request.url.path),
        extra={"request_id": request_id, "user_id": "-"},
    )
    return JSONResponse(
        status_code=exc.code,
        content={"code": exc.code, "message": exc.message, "data": None},
    )


async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "-")
    logger.error(
        "Database error: %s path=%s",
        str(exc),
        str(request.url.path),
        extra={"request_id": request_id, "user_id": "-"},
    )
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "数据库操作错误", "data": None},
    )


async def global_error_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "-")
    logger.error(
        "Unexpected error: %s path=%s",
        str(exc),
        str(request.url.path),
        extra={"request_id": request_id, "user_id": "-"},
    )
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "服务器内部错误", "data": None},
    )
