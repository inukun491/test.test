import redis
import json
import logging
from typing import Optional, Any
from app.core.config import settings

logger = logging.getLogger(__name__)


class RedisClient:
    def __init__(self):
        self.redis_client = redis.Redis(
            host=settings.REDIS_URL.split('://')[1].split(':')[0],
            port=6379,
            password=settings.REDIS_PASSWORD or None,
            db=settings.REDIS_DB,
            decode_responses=True
        )

    def ping(self) -> bool:
        try:
            return self.redis_client.ping()
        except redis.ConnectionError:
            logger.error("Redis connection failed")
            return False

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        try:
            serialized_value = json.dumps(value)
            if ttl:
                return self.redis_client.setex(key, ttl, serialized_value)
            else:
                return self.redis_client.set(key, serialized_value)
        except (redis.RedisError, TypeError) as e:
            logger.error(f"Redis set error for key {key}: {e}")
            return False

    def get(self, key: str) -> Optional[Any]:
        try:
            value = self.redis_client.get(key)
            if value:
                return json.loads(value)
            return None
        except (redis.RedisError, json.JSONDecodeError) as e:
            logger.error(f"Redis get error for key {key}: {e}")
            return None

    def delete(self, key: str) -> bool:
        try:
            return bool(self.redis_client.delete(key))
        except redis.RedisError as e:
            logger.error(f"Redis delete error for key {key}: {e}")
            return False

    def exists(self, key: str) -> bool:
        try:
            return bool(self.redis_client.exists(key))
        except redis.RedisError as e:
            logger.error(f"Redis exists error for key {key}: {e}")
            return False

    def keys(self, pattern: str) -> list:
        try:
            return self.redis_client.keys(pattern)
        except redis.RedisError as e:
            logger.error(f"Redis keys error for pattern {pattern}: {e}")
            return []


# Global Redis instance
redis_client = RedisClient()