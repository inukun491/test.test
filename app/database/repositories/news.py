from sqlalchemy.orm import Session
from typing import List, Optional
from app.models.news import News
from app.schemas.news import NewsCreate, NewsUpdate
from app.services.cache_service import cache_service
import logging

logger = logging.getLogger(__name__)


class NewsRepository:
    def __init__(self, db: Session):
        self.db = db

    async def get(self, news_id: int) -> Optional[News]:
        # Try cache first
        cached_news = await cache_service.get_news_item(news_id)
        if cached_news:
            # Convert dict back to News object
            news = News(**cached_news)
            logger.info(f"Returning news {news_id} from cache")
            return news

        # Fallback to database
        news = self.db.query(News).filter(News.id == news_id).first()
        if news:
            # Cache the result
            news_dict = {
                'id': news.id,
                'title': news.title,
                'content': news.content,
                'publication_date': news.publication_date.isoformat(),
                'author_id': news.author_id,
                'cover_url': news.cover_url
            }
            await cache_service.set_news_item(news_id, news_dict)
            logger.info(f"Returning news {news_id} from database and cached it")

        return news

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[News]:
        # Try cache first
        cached_news_list = await cache_service.get_news_list(skip, limit)
        if cached_news_list:
            news_list = [News(**news_data) for news_data in cached_news_list]
            logger.info(f"Returning news list from cache (skip: {skip}, limit: {limit})")
            return news_list

        # Fallback to database
        news_items = self.db.query(News).offset(skip).limit(limit).all()

        # Cache the result
        news_list_data = []
        for news in news_items:
            news_data = {
                'id': news.id,
                'title': news.title,
                'content': news.content,
                'publication_date': news.publication_date.isoformat(),
                'author_id': news.author_id,
                'cover_url': news.cover_url
            }
            news_list_data.append(news_data)

        await cache_service.set_news_list(skip, limit, news_list_data)
        logger.info(f"Returning news list from database and cached it (skip: {skip}, limit: {limit})")

        return news_items

    async def create(self, news_in: NewsCreate, author_id: int) -> News:
        news = News(**news_in.dict(), author_id=author_id)
        self.db.add(news)
        self.db.commit()
        self.db.refresh(news)

        # Invalidate cache since we added new news
        await cache_service.invalidate_news_cache()
        logger.info(f"Created news {news.id} and invalidated cache")

        return news

    async def update(self, news_id: int, news_in: NewsUpdate) -> Optional[News]:
        news = await self.get(news_id)
        if news:
            update_data = news_in.dict(exclude_unset=True)
            for field, value in update_data.items():
                setattr(news, field, value)
            self.db.commit()
            self.db.refresh(news)

            # Invalidate cache for this specific news
            await cache_service.invalidate_news_cache(news_id)
            logger.info(f"Updated news {news_id} and invalidated its cache")

        return news

    async def delete(self, news_id: int) -> bool:
        news = await self.get(news_id)
        if news:
            self.db.delete(news)
            self.db.commit()

            # Invalidate cache
            await cache_service.invalidate_news_cache(news_id)
            logger.info(f"Deleted news {news_id} and invalidated cache")
            return True
        return False