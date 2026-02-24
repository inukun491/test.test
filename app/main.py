from fastapi import FastAPI

from app.api import users, news, comments
from app.core.logging import configure_logging, RequestLoggingMiddleware, get_logger
from app.core.metrics import setup_metrics
from app.core.hawk import init_hawk
from app.core.hawk_middleware import HawkMiddleware

configure_logging()
logger = get_logger()

app = FastAPI(
    title="News CRUD API",
    description="CRUD API for News, Users and Comments",
    version="1.0.0",
)

# Middleware: логирование + hawk + prometheus (prometheus подключается через setup_metrics)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(HawkMiddleware)

# Метрики
setup_metrics(app)

# Роуты
app.include_router(users.router, prefix="/api/v1")
app.include_router(news.router, prefix="/api/v1")
app.include_router(comments.router, prefix="/api/v1")
@app.on_event("startup")
async def on_startup():
    init_hawk()
    logger.info("app_started")

@app.get("/")
def read_root():
    return {"message": "News CRUD API is running"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

# Тестовый эндпоинт для демонстрации Hawk
@app.get("/boom")
def boom():
    raise RuntimeError("Boom! Test error for Hawk")
