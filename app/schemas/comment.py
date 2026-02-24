from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from app.schemas.user import User


class CommentBase(BaseModel):
    text: str


class CommentCreate(CommentBase):
    pass


class CommentUpdate(BaseModel):
    text: Optional[str] = None


class Comment(CommentBase):
    id: int
    publication_date: datetime
    news_id: int
    author_id: int
    author: User

    class Config:
        from_attributes = True