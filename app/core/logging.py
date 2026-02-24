import logging
import os
import sys
import time
import uuid
from typing import Any, Dict, Optional

import structlog
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.core.config import settings

def configure_logging() -> None:
    """
    JSON-логирование в stdout + в файл (jsonl), чтобы Logstash мог это читать.
    """
    os.makedirs(os.path.dirname(settings.LOG_JSON_PATH), exist_ok=True)

    root = logging.getLogger()
    root.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))

    # Очищаем хендлеры, чтобы не было дублей
    for h in list(root.handlers):
        root.removeHandler(h)

    common_formatter = structlog.stdlib.ProcessorFormatter(
        processor=structlog.processors.JSONRenderer(),
        foreign_pre_chain=[
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.stdlib.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
        ],
    )

    # stdout (для docker logs)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(common_formatter)
    root.addHandler(sh)

    # файл jsonl (для logstash file input)
    fh = logging.FileHandler(settings.LOG_JSON_PATH, encoding="utf-8")
    fh.setFormatter(common_formatter)
    root.addHandler(fh)
structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.stdlib.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
        ),
        cache_logger_on_first_use=True,
    )

def get_logger():
    return structlog.get_logger("app")

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Логирует каждый запрос + любой exception в JSON.
    """
    async def dispatch(self, request: Request, call_next):
        log = get_logger()

        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        start = time.perf_counter()

        # связываем поля со всеми логами внутри запроса
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=str(request.url.path),
            client_ip=request.client.host if request.client else None,
        )

        try:
            response: Response = await call_next(request)
            duration_ms = round((time.perf_counter() - start) * 1000, 2)

            log.info(
                "request_completed",
                status_code=response.status_code,
                duration_ms=duration_ms,
            )

            response.headers["x-request-id"] = request_id
            return response

        except Exception:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            log.exception("request_failed", duration_ms=duration_ms)
            raise

        finally:
            structlog.contextvars.clear_contextvars()
