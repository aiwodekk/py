import time
import uuid
import json
import logging
import traceback
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.logging import get_logger
from app.core.security import decode_access_token

logger = get_logger("middleware")
access_logger = get_logger("access")

SENSITIVE_KEYS = {"password", "secret", "token", "code"}


def _mask_body(body: dict) -> dict:
    if not body or not isinstance(body, dict):
        return body
    return {k: "***" if k in SENSITIVE_KEYS else v for k, v in body.items()}


def _extract_user_id(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        return "-"
    token = auth[7:]
    payload = decode_access_token(token)
    if payload and "sub" in payload:
        return payload["sub"]
    return "-"


class RequestLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        request.state.start_time = time.time()

        body = None
        if request.method in ("POST", "PUT", "PATCH"):
            try:
                raw = await request.body()
                if raw:
                    body = json.loads(raw)
            except Exception:
                pass

        log_body = _mask_body(body)
        access_logger.info(
            "REQ %s %s query=%s body=%s client=%s",
            request.method,
            str(request.url.path),
            str(dict(request.query_params)),
            log_body,
            request.client.host if request.client else "-",
            extra={"request_id": request_id, "user_id": "-"},
        )

        response: Response = await call_next(request)

        elapsed = (time.time() - request.state.start_time) * 1000
        status_code = response.status_code
        user_id = _extract_user_id(request)
        level = logging.WARNING if status_code >= 400 else logging.INFO
        access_logger.log(
            level,
            "RES %s %s status=%d elapsed=%.1fms user=%s",
            request.method,
            str(request.url.path),
            status_code,
            elapsed,
            user_id,
            extra={"request_id": request_id, "user_id": user_id},
        )

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{elapsed:.1f}ms"
        return response


class ErrorLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            response = await call_next(request)
            return response
        except Exception as e:
            request_id = getattr(request.state, "request_id", uuid.uuid4().hex[:12])
            user_id = _extract_user_id(request)
            logger.error(
                "Unhandled exception: %s path=%s traceback=%s",
                str(e),
                str(request.url.path),
                traceback.format_exc(),
                extra={"request_id": request_id, "user_id": user_id},
            )
            return Response(
                content='{"code":500,"message":"服务器内部错误"}',
                status_code=500,
                media_type="application/json",
            )
