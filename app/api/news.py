from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database.session import get_db
from app.schemas.news import News, NewsCreate, NewsUpdate
from app.database.repositories.news import NewsRepository
from app.api.dependencies import get_current_verified_author, get_news_for_owner
from app.tasks.email_tasks import send_new_news_notification
from app.core.metrics import NEWS_CREATED_TOTAL
from app.core.logging import get_logger

logger = get_logger()
router = APIRouter(prefix="/news", tags=["news"])

@router.post("/", response_model=News)
def create_news(
    news: NewsCreate,
    current_user=Depends(get_current_verified_author),
    db: Session = Depends(get_db),
):
    repo = NewsRepository(db)
    created = repo.create(news, current_user.id)

    NEWS_CREATED_TOTAL.inc()

    # Запускаем фоновую задачу для уведомлений
    send_new_news_notification.delay(created.id)
    logger.info("news_created", news_id=created.id, author_id=current_user.id)

    return created

@router.get("/", response_model=List[News])
def read_news(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    repo = NewsRepository(db)
    return repo.get_all(skip=skip, limit=limit)

@router.get("/{news_id}", response_model=News)
def read_news_item(news_id: int, db: Session = Depends(get_db)):
    repo = NewsRepository(db)
    item = repo.get(news_id)
    if item is None:
        raise HTTPException(status_code=404, detail="News not found")
    return item

@router.put("/{news_id}", response_model=News)
def update_news(
    news_id: int,
    news: NewsUpdate,
    db_news=Depends(get_news_for_owner),
    db: Session = Depends(get_db),
):
    repo = NewsRepository(db)
    return repo.update(db_news.id, news)

@router.delete("/{news_id}")
def delete_news(
    news_id: int,
    db_news=Depends(get_news_for_owner),
    db: Session = Depends(get_db),
):
    repo = NewsRepository(db)
    success = repo.delete(db_news.id)
    if not success:
        raise HTTPException(status_code=404, detail="News not found")
    return {"message": "News and all comments deleted successfully"}
