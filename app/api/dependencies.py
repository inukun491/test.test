from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.database.repositories.users import UserRepository
from app.core.config import settings
from app.core.security import verify_token

security = HTTPBearer()


async def get_current_user(
        request: Request,
        credentials: HTTPAuthorizationCredentials = Depends(security),
        db: Session = Depends(get_db)
):
    try:
        payload = verify_token(credentials.credentials)
        if payload is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials"
            )

        user_id: int = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials"
            )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )

    # Try to get user from cache first, then database
    user_repo = UserRepository(db)
    user = await user_repo.get(user_id)  # Now uses cache

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    # Сохраняем пользователя в request state для использования в резолверах
    request.state.user = user
    return user


async def get_current_verified_author(
        current_user: User = Depends(get_current_user)
):
    if not current_user.is_verified and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not verified to create news"
        )
    return current_user


async def get_current_admin(
        current_user: User = Depends(get_current_user)
):
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user


# Резолвер для проверки прав на новость
async def get_news_for_owner(
        news_id: int,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    from app.database.repositories.news import NewsRepository

    news_repo = NewsRepository(db)
    news = news_repo.get(news_id)
    if not news:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="News not found"
        )

    # Админ может все
    if current_user.is_admin:
        return news

    # Автор может редактировать свою новость
    if news.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to edit this news"
        )

    return news


# Резолвер для проверки прав на комментарий
async def get_comment_for_owner(
        comment_id: int,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    from app.database.repositories.comments import CommentRepository

    comment_repo = CommentRepository(db)
    comment = comment_repo.get(comment_id)
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found"
        )

    if current_user.is_admin:
        return comment

    if comment.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to edit this comment"
        )

    return comment