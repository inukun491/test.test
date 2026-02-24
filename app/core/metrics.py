import asyncio
import json
import os
from typing import Any, Dict, List

from fastapi import FastAPI, Request
from prometheus_client import Counter, Histogram, REGISTRY, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

from app.core.config import settings

# HTTP метрики
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "path", "status_code"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
)

# Бизнес метрики
USERS_REGISTERED_TOTAL = Counter(
    "users_registered_total",
    "Total number of registered users",
)

NEWS_CREATED_TOTAL = Counter(
    "news_created_total",
    "Total number of created news",
)

# Кастом метрики уведомлений
NEWS_NOTIFICATIONS_ATTEMPTS_TOTAL = Counter(
    "news_notifications_attempts_total",
    "Total notification send attempts for news",
)

NEWS_NOTIFICATIONS_SENT_TOTAL = Counter(
    "news_notifications_sent_total",
    "Total notifications successfully sent for news",
)

NEWS_NOTIFICATIONS_FAILED_TOTAL = Counter(
    "news_notifications_failed_total",
    "Total notifications failed for news",
)

def metrics_as_json() -> Dict[str, Any]:
    """
    Преобразуем текущие метрики Prometheus registry в JSON-структуру.
    """
    result: Dict[str, Any] = {"metrics": []}
    for metric in REGISTRY.collect():
        item = {
            "name": metric.name,
            "documentation": metric.documentation,
            "type": metric.type,
            "samples": [],
        }
        for s in metric.samples:
            item["samples"].append(
                {
                    "name": s.name,
                    "labels": dict(s.labels),
                    "value": s.value,
                }
            )
        result["metrics"].append(item)
    return result
async def dump_metrics_json_forever() -> None:

    os.makedirs(os.path.dirname(settings.METRICS_JSON_PATH), exist_ok=True)

    while True:
        payload = metrics_as_json()
        tmp_path = settings.METRICS_JSON_PATH + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, settings.METRICS_JSON_PATH)

        await asyncio.sleep(settings.METRICS_DUMP_INTERVAL_SECONDS)

def setup_metrics(app: FastAPI) -> None:
    @app.get("/metrics")
    def prometheus_metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.get("/metrics/json")
    def prometheus_metrics_json():
        return metrics_as_json()

    @app.middleware("http")
    async def prometheus_http_middleware(request: Request, call_next):
        method = request.method
        path = request.url.path

        with HTTP_REQUEST_DURATION_SECONDS.labels(method=method, path=path).time():
            response = await call_next(request)

        HTTP_REQUESTS_TOTAL.labels(
            method=method, path=path, status_code=str(response.status_code)
        ).inc()

        return response

    @app.on_event("startup")
    async def _start_metrics_dump_task():
        asyncio.create_task(dump_metrics_json_forever())
