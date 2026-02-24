from sqlalchemy.orm import Session
from typing import List, Optional
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.services.cache_service import cache_service
import logging

logger = logging.getLogger(__name__)


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    async def get(self, user_id: int) -> Optional[User]:
        # Try cache first
        cached_user = await cache_service.get_user_profile(user_id)
        if cached_user:
            user = User(**cached_user)
            logger.info(f"Returning user {user_id} from cache")
            return user

        # Fallback to database
        user = self.db.query(User).filter(User.id == user_id).first()
        if user:
            # Cache the user (without sensitive data)
            user_dict = {
                'id': user.id,
                'name': user.name,
                'email': user.email,
                'registration_date': user.registration_date.isoformat(),
                'is_verified': user.is_verified,
                'avatar_url': user.avatar_url,
                'is_admin': user.is_admin
            }
            await cache_service.set_user_profile(user_id, user_dict)
            logger.info(f"Returning user {user_id} from database and cached it")

        return user

    async def get_by_email(self, email: str) -> Optional[User]:
        # Try cache first
        cached_user = await cache_service.get_user_by_email(email)
        if cached_user:
            user = User(**cached_user)
            logger.info(f"Returning user by email {email} from cache")
            return user

        # Fallback to database
        user = self.db.query(User).filter(User.email == email).first()
        if user:
            # Cache the user
            user_dict = {
                'id': user.id,
                'name': user.name,
                'email': user.email,
                'is_verified': user.is_verified,
                'is_admin': user.is_admin
            }
            await cache_service.set_user_by_email(email, user_dict)
            logger.info(f"Returning user by email {email} from database and cached it")

        return user

    async def get_by_github_id(self, github_id: str) -> Optional[User]:
        # GitHub users are not cached by GitHub ID since it's less common
        return self.db.query(User).filter(User.github_id == github_id).first()

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[User]:
        # Users list is not cached as it's not frequently accessed
        return self.db.query(User).offset(skip).limit(limit).all()

    async def create(self, user_data: UserCreate, hashed_password: str = None) -> User:
        user = User(
            name=user_data.name,
            email=user_data.email,
            hashed_password=hashed_password
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        # Cache the new user
        user_dict = {
            'id': user.id,
            'name': user.name,
            'email': user.email,
            'registration_date': user.registration_date.isoformat(),
            'is_verified': user.is_verified,
            'avatar_url': user.avatar_url,
            'is_admin': user.is_admin
        }
        await cache_service.set_user_profile(user.id, user_dict)
        await cache_service.set_user_by_email(user.email, user_dict)

        logger.info(f"Created user {user.id} and cached it")
        return user

    async def create_from_github(self, github_id: str, name: str, email: str, avatar_url: str = None) -> User:
        user = User(
            github_id=github_id,
            name=name,
            email=email,
            avatar_url=avatar_url,
            is_verified=True
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        # Cache the new user
        user_dict = {
            'id': user.id,
            'name': user.name,
            'email': user.email,
            'registration_date': user.registration_date.isoformat(),
            'is_verified': user.is_verified,
            'avatar_url': user.avatar_url,
            'is_admin': user.is_admin
        }
        await cache_service.set_user_profile(user.id, user_dict)
        await cache_service.set_user_by_email(user.email, user_dict)

        logger.info(f"Created GitHub user {user.id} and cached it")
        return user

    async def update(self, user_id: int, user_in: UserUpdate) -> Optional[User]:
        user = await self.get(user_id)
        if user:
            update_data = user_in.dict(exclude_unset=True)
            for field, value in update_data.items():
                setattr(user, field, value)
            self.db.commit()
            self.db.refresh(user)

            # Invalidate user cache
            await cache_service.invalidate_user_cache(user_id=user_id, email=user.email)
            logger.info(f"Updated user {user_id} and invalidated cache")

        return user

    async def delete(self, user_id: int) -> bool:
        user = await self.get(user_id)
        if user:
            self.db.delete(user)
            self.db.commit()

            # Invalidate user cache
            await cache_service.invalidate_user_cache(user_id=user_id, email=user.email)
            logger.info(f"Deleted user {user_id} and invalidated cache")
            return True
        return False