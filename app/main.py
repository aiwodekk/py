from contextlib import asynccontextmanager
from fastapi import FastAPI, Request

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.core.middleware import RequestLogMiddleware, ErrorLogMiddleware
from app.core.monitor import PerformanceMiddleware
from sqlalchemy.exc import SQLAlchemyError
from app.core.error_handler import (
    AppError, app_error_handler,
    sqlalchemy_error_handler,
    global_error_handler,
)
from app.api.auth import login, register
from app.api.auth import utils as auth_utils
from app.api.admin import course, order, user as admin_user, post as admin_post, school, information
from app.api.admin import monitor as admin_monitor
from app.api.stream import normal, file, actions, other
from app.api.payment import wechat

settings = get_settings()
logger = setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application starting... version=%s", "0.2.0")
    yield
    logger.info("Application shutting down...")


def create_app() -> FastAPI:
    app = FastAPI(
        title="研学系统 API",
        description="Research & Study System Backend",
        version="0.2.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(PerformanceMiddleware)
    app.add_middleware(RequestLogMiddleware)
    app.add_middleware(ErrorLogMiddleware)

    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)
    app.add_exception_handler(Exception, global_error_handler)

    # Auth routes (no auth required)
    app.include_router(login.router, prefix="/api/auth/login", tags=["认证-登录"])
    app.include_router(register.router, prefix="/api/auth/register", tags=["认证-注册"])
    app.include_router(auth_utils.router, prefix="/api/auth", tags=["认证-工具"])

    # Admin routes
    app.include_router(course.router, prefix="/api/basic/courses", tags=["管理端-课程"])
    app.include_router(order.router, prefix="/api/basic/orders", tags=["管理端-订单"])
    app.include_router(admin_user.router, prefix="/api/basic/users", tags=["管理端-用户"])
    app.include_router(admin_post.router, prefix="/api/basic/posts", tags=["管理端-帖子"])
    app.include_router(school.router, prefix="/api/basic/schools", tags=["管理端-学校"])
    app.include_router(information.router, prefix="/api/basic/information", tags=["管理端-资讯"])
    app.include_router(admin_monitor.router, prefix="/api/basic/monitor", tags=["管理端-监控"])

    # Stream (normal user) routes
    app.include_router(normal.router, prefix="/api/stream", tags=["用户端-综合"])
    app.include_router(file.router, prefix="/api/stream", tags=["用户端-文件"])
    app.include_router(actions.router, prefix="/api", tags=["用户端-操作"])
    app.include_router(other.router, prefix="/api/stream", tags=["用户端-其他"])

    # Payment routes
    app.include_router(wechat.router, prefix="/api/payment", tags=["支付"])

    # Static file serving for uploaded images
    file.mount_static(app)

    return app


app = create_app()
