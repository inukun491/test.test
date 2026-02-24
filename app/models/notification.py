from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, JSON
from sqlalchemy.sql import func
from app.database.base import Base


class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(String(255), unique=True, index=True, nullable=False)
    notification_type = Column(String(50), nullable=False)  # 'new_news', 'weekly_digest'
    user_id = Column(Integer, nullable=False)
    news_id = Column(Integer, nullable=True)  # Для уведомлений о конкретной новости
    content = Column(JSON, nullable=False)  # Данные уведомления
    sent_at = Column(DateTime(timezone=True), server_default=func.now())
    is_sent = Column(Boolean, default=False)
    retry_count = Column(Integer, default=0)
    last_attempt = Column(DateTime(timezone=True))
    error_message = Column(Text, nullable=True)

    # Для идемпотентности
    notification_hash = Column(String(64), unique=True, index=True)