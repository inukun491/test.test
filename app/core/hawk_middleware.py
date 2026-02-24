from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.hawk import get_hawk
from app.core.logging import get_logger

class HawkMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as e:
            log = get_logger()
            hawk = get_hawk()

            log.exception("unhandled_exception")

            if hawk is not None:
                # добавим контекст запроса
                hawk.send(
                    e,
                    {
                        "method": request.method,
                        "path": str(request.url.path),
                        "query": str(request.url.query),
                    },
                )
            raise
