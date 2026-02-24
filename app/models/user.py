from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    registration_date = Column(DateTime(timezone=True), server_default=func.now())
    is_verified = Column(Boolean, default=False)
    avatar_url = Column(String(500), nullable=True)

    # Новые поля для аутентификации
    hashed_password = Column(String(255), nullable=True)  # Для локальной регистрации
    github_id = Column(String(100), nullable=True, unique=True)  # Для OAuth
    is_admin = Column(Boolean, default=False)  # Флаг администратора