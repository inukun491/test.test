import logging
import hashlib
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.notification import NotificationLog
from app.database.repositories.users import UserRepository

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, db: Session):
        self.db = db

    def create_notification_hash(self, notification_type: str, user_id: int, news_id: Optional[int] = None) -> str:
        """Создает хеш для идемпотентности уведомлений"""
        content = f"{notification_type}:{user_id}:{news_id}:{datetime.utcnow().strftime('%Y-%m-%d')}"
        return hashlib.sha256(content.encode()).hexdigest()

    def is_notification_sent(self, notification_hash: str) -> bool:
        """Проверяет, было ли уже отправлено такое уведомление"""
        existing = self.db.query(NotificationLog).filter(
            NotificationLog.notification_hash == notification_hash,
            NotificationLog.is_sent == True
        ).first()
        return existing is not None

    def log_notification_attempt(
            self,
            task_id: str,
            notification_type: str,
            user_id: int,
            news_id: Optional[int],
            content: Dict[str, Any],
            notification_hash: str
    ) -> NotificationLog:
        """Логирует попытку отправки уведомления"""
        notification = NotificationLog(
            task_id=task_id,
            notification_type=notification_type,
            user_id=user_id,
            news_id=news_id,
            content=content,
            notification_hash=notification_hash,
            last_attempt=datetime.utcnow()
        )
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        return notification

    def mark_notification_sent(self, notification_id: int):
        """Отмечает уведомление как отправленное"""
        notification = self.db.query(NotificationLog).filter(NotificationLog.id == notification_id).first()
        if notification:
            notification.is_sent = True
            notification.sent_at = datetime.utcnow()
            self.db.commit()

    def mark_notification_failed(self, notification_id: int, error_message: str):
        """Отмечает уведомление как неудачное и увеличивает счетчик попыток"""
        notification = self.db.query(NotificationLog).filter(NotificationLog.id == notification_id).first()
        if notification:
            notification.retry_count += 1
            notification.error_message = error_message
            notification.last_attempt = datetime.utcnow()
            self.db.commit()

    def get_users_for_notifications(self) -> List[Dict[str, Any]]:
        """Получает список пользователей для уведомлений"""
        user_repo = UserRepository(self.db)
        users = user_repo.get_all()

        return [
            {
                'id': user.id,
                'name': user.name,
                'email': user.email
            }
            for user in users
        ]