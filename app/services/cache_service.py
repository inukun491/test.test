import logging
from typing import Optional, List, Any
from app.core.redis import redis_client
from app.core.cache_keys import CacheKeys
from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheService:
    def __init__(self):
        self.redis = redis_client

    # News caching
    async def get_news_list(self, skip: int, limit: int) -> Optional[List[dict]]:
        cache_key = CacheKeys.news_list(skip, limit)
        cached_data = self.redis.get(cache_key)
        if cached_data:
            logger.info(f"News list cache HIT for key: {cache_key}")
            return cached_data
        logger.info(f"News list cache MISS for key: {cache_key}")
        return None

    async def set_news_list(self, skip: int, limit: int, news_list: List[dict]) -> bool:
        cache_key = CacheKeys.news_list(skip, limit)
        success = self.redis.set(cache_key, news_list, settings.NEWS_CACHE_TTL)
        if success:
            logger.info(f"News list cache SET for key: {cache_key}")
        return success

    async def get_news_item(self, news_id: int) -> Optional[dict]:
        cache_key = CacheKeys.news_item(news_id)
        cached_data = self.redis.get(cache_key)
        if cached_data:
            logger.info(f"News item cache HIT for key: {cache_key}")
            return cached_data
        logger.info(f"News item cache MISS for key: {cache_key}")
        return None

    async def set_news_item(self, news_id: int, news_data: dict) -> bool:
        cache_key = CacheKeys.news_item(news_id)
        success = self.redis.set(cache_key, news_data, settings.NEWS_CACHE_TTL)
        if success:
            logger.info(f"News item cache SET for key: {cache_key}")
        return success

    async def invalidate_news_cache(self, news_id: Optional[int] = None):
        if news_id:
            # Invalidate specific news item and all lists
            self.redis.delete(CacheKeys.news_item(news_id))
            # Find and delete all news list cache keys
            list_keys = self.redis.keys("news:list:*")
            for key in list_keys:
                self.redis.delete(key)
            logger.info(f"Invalidated cache for news {news_id}")
        else:
            # Invalidate all news cache
            news_keys = self.redis.keys("news:*")
            for key in news_keys:
                self.redis.delete(key)
            logger.info("Invalidated all news cache")

    # User caching
    async def get_user_profile(self, user_id: int) -> Optional[dict]:
        cache_key = CacheKeys.user_profile(user_id)
        cached_data = self.redis.get(cache_key)
        if cached_data:
            logger.info(f"User profile cache HIT for key: {cache_key}")
            return cached_data
        logger.info(f"User profile cache MISS for key: {cache_key}")
        return None

    async def set_user_profile(self, user_id: int, user_data: dict) -> bool:
        # Remove sensitive data before caching
        safe_user_data = {
            'id': user_data.get('id'),
            'name': user_data.get('name'),
            'email': user_data.get('email'),
            'is_verified': user_data.get('is_verified'),
            'is_admin': user_data.get('is_admin'),
            'avatar_url': user_data.get('avatar_url'),
            'registration_date': user_data.get('registration_date')
        }
        cache_key = CacheKeys.user_profile(user_id)
        success = self.redis.set(cache_key, safe_user_data, settings.USER_CACHE_TTL)
        if success:
            logger.info(f"User profile cache SET for key: {cache_key}")
        return success

    async def get_user_by_email(self, email: str) -> Optional[dict]:
        cache_key = CacheKeys.user_by_email(email)
        cached_data = self.redis.get(cache_key)
        if cached_data:
            logger.info(f"User by email cache HIT for key: {cache_key}")
            return cached_data
        logger.info(f"User by email cache MISS for key: {cache_key}")
        return None

    async def set_user_by_email(self, email: str, user_data: dict) -> bool:
        safe_user_data = {
            'id': user_data.get('id'),
            'name': user_data.get('name'),
            'email': user_data.get('email'),
            'is_verified': user_data.get('is_verified'),
            'is_admin': user_data.get('is_admin')
        }
        cache_key = CacheKeys.user_by_email(email)
        success = self.redis.set(cache_key, safe_user_data, settings.USER_CACHE_TTL)
        if success:
            logger.info(f"User by email cache SET for key: {cache_key}")
        return success

    async def invalidate_user_cache(self, user_id: Optional[int] = None, email: Optional[str] = None):
        if user_id:
            self.redis.delete(CacheKeys.user_profile(user_id))
        if email:
            self.redis.delete(CacheKeys.user_by_email(email))
        logger.info(f"Invalidated user cache for user_id: {user_id}, email: {email}")

    # Session caching
    async def get_session(self, refresh_token: str) -> Optional[dict]:
        cache_key = CacheKeys.session(refresh_token)
        cached_data = self.redis.get(cache_key)
        if cached_data:
            logger.info(f"Session cache HIT for key: {cache_key}")
            return cached_data
        logger.info(f"Session cache MISS for key: {cache_key}")
        return None

    async def set_session(self, refresh_token: str, session_data: dict) -> bool:
        cache_key = CacheKeys.session(refresh_token)
        success = self.redis.set(cache_key, session_data, settings.SESSION_CACHE_TTL)
        if success:
            logger.info(f"Session cache SET for key: {cache_key}")
        return success

    async def delete_session(self, refresh_token: str) -> bool:
        cache_key = CacheKeys.session(refresh_token)
        success = self.redis.delete(cache_key)
        if success:
            logger.info(f"Session cache DELETE for key: {cache_key}")
        return success

    async def get_user_sessions(self, user_id: int) -> List[dict]:
        cache_key = CacheKeys.user_sessions(user_id)
        cached_data = self.redis.get(cache_key)
        if cached_data:
            logger.info(f"User sessions cache HIT for key: {cache_key}")
            return cached_data
        logger.info(f"User sessions cache MISS for key: {cache_key}")
        return []

    async def set_user_sessions(self, user_id: int, sessions: List[dict]) -> bool:
        cache_key = CacheKeys.user_sessions(user_id)
        success = self.redis.set(cache_key, sessions, settings.SESSION_CACHE_TTL)
        if success:
            logger.info(f"User sessions cache SET for key: {cache_key}")
        return success

    async def invalidate_user_sessions_cache(self, user_id: int):
        cache_key = CacheKeys.user_sessions(user_id)
        self.redis.delete(cache_key)
        logger.info(f"Invalidated user sessions cache for user_id: {user_id}")


# Global cache service instance
cache_service = CacheService()