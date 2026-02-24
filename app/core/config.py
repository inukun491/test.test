import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):

        # Observability
        LOG_LEVEL: str = "INFO"
        LOG_JSON_PATH: str = "./observability/logs/app.jsonl"

        METRICS_JSON_PATH: str = "./observability/metrics/metrics.json"
        METRICS_DUMP_INTERVAL_SECONDS: int = 10  # как часто обновлять json-файл

        # Hawk (https://hawk.so)
        HAWK_TOKEN: str = ""  # положишь в .env
        HAWK_COLLECTOR_ENDPOINT: str = ""  # опционально, если нужен кастомный endpoint

    # Database
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/news_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0

    # Cache TTLs
    NEWS_CACHE_TTL: int = 300  # 5 minutes
    USER_CACHE_TTL: int = 3600  # 1 hour
    SESSION_CACHE_TTL: int = 2592000  # 30 days (matches refresh token)

    # JWT
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # GitHub OAuth
    GITHUB_CLIENT_ID: str = "mock-github-client-id"
    GITHUB_CLIENT_SECRET: str = "mock-github-client-secret"
    GITHUB_REDIRECT_URI: str = "http://localhost:8000/auth/github/callback"

    class Config:
        env_file = ".env"


settings = Settings()