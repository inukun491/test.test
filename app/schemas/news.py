from pydantic import BaseModel
from datetime import datetime
from typing import Any, Optional
from app.schemas.user import User


class NewsBase(BaseModel):
    title: str
    content: dict[str, Any]  # JSON формат
    cover_url: Optional[str] = None


class NewsCreate(NewsBase):
    pass


class NewsUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[dict[str, Any]] = None
    cover_url: Optional[str] = None


class News(NewsBase):
    id: int
    publication_date: datetime
    author_id: int
    author: User

    class Config:
        from_attributes = True