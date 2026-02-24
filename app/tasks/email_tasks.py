import logging
import time
from celery import Task
from sqlalchemy.orm import Session
from app.core.celery_config import celery_app
from app.database.session import get_db
from app.services.notification_service import NotificationService
from app.database.repositories.news import NewsRepository
from app.core.metrics import (
    NEWS_NOTIFICATIONS_ATTEMPTS_TOTAL,
    NEWS_NOTIFICATIONS_SENT_TOTAL,
    NEWS_NOTIFICATIONS_FAILED_TOTAL,
)

logger = logging.getLogger(__name__)


class BaseTaskWithDB(Task):
    """Базовый класс для задач с доступом к БД"""

    def __init__(self):
        super().__init__()
        self.db = None

    def get_db(self):
        if self.db is None:
            self.db = next(get_db())
        return self.db


@celery_app.task(
    base=BaseTaskWithDB,
    bind=True,
    max_retries=3,
    default_retry_delay=60,  # 1 minute
    retry_backoff=True,
    retry_backoff_max=600,  # 10 minutes
    acks_late=True
)
def send_new_news_notification(self, news_id: int):
    """Отправляет уведомление о новой новости всем пользователям"""
    try:
        db = self.get_db()
        notification_service = NotificationService(db)
        news_repo = NewsRepository(db)

        # Получаем информацию о новости
        news = news_repo.get(news_id)
        if not news:
            logger.error(f"News {news_id} not found")
            return

        # Получаем всех пользователей
        users = notification_service.get_users_for_notifications()

        logger.info(f"Sending new news notification to {len(users)} users")

        for user in users:
            try:
                # Создаем хеш для идемпотентности
                notification_hash = notification_service.create_notification_hash(
                    'new_news', user['id'], news_id
                )

                # Проверяем, не отправляли ли уже это уведомление
                if notification_service.is_notification_sent(notification_hash):
                    logger.info(f"Notification already sent to user {user['id']} for news {news_id}")
                    continue
                NEWS_NOTIFICATIONS_ATTEMPTS_TOTAL.inc()

                # Логируем попытку отправки
                notification_log = notification_service.log_notification_attempt(
                    task_id=self.request.id,
                    notification_type='new_news',
                    user_id=user['id'],
                    news_id=news_id,
                    content={
                        'user_name': user['name'],
                        'user_email': user['email'],
                        'news_title': news.title,
                        'news_author': news.author.name,
                        'news_content_preview': str(news.content)[:100] + '...' if len(
                            str(news.content)) > 100 else str(news.content)
                    },
                    notification_hash=notification_hash
                )

                # Моковая отправка email - логируем в файл
                self._mock_send_email(user, news, notification_log.id)

                # Отмечаем как отправленное
                notification_service.mark_notification_sent(notification_log.id)
                NEWS_NOTIFICATIONS_SENT_TOTAL.inc()


                logger.info(f"Successfully sent new news notification to {user['email']}")

                # Небольшая задержка между отправками для имитации реальной работы
                time.sleep(0.1)

            except Exception as e:
                NEWS_NOTIFICATIONS_FAILED_TOTAL.inc()
                logger.error(f"Failed to send notification to user {user['id']}: {str(e)}")
                if notification_log:
                    notification_service.mark_notification_failed(notification_log.id, str(e))
                continue

        logger.info(f"Completed sending new news notifications for news {news_id}")

    except Exception as exc:
        logger.error(f"Failed to process new news notification task: {str(exc)}")
        raise self.retry(countdown=60, exc=exc)

    def _mock_send_email(self, user: dict, news, notification_log_id: int):
        """Моковая отправка email - логирует в файл"""
        email_content = f"""
        =========================================
        NEW NEWS NOTIFICATION
        =========================================
        To: {user['email']}
        Subject: New News: {news.title}

        Hello {user['name']}!

        A new news has been published:

        Title: {news.title}
        Author: {news.author.name}
        Preview: {str(news.content)[:200]}...

        Check it out on our platform!

        Notification ID: {notification_log_id}
        Sent at: {time.strftime('%Y-%m-%d %H:%M:%S')}
        =========================================
        """

        # Логируем в файл
        with open('email_notifications.log', 'a', encoding='utf-8') as f:
            f.write(email_content + '\n\n')

        logger.info(f"Mock email sent to {user['email']} for news '{news.title}'")


@celery_app.task(
    base=BaseTaskWithDB,
    bind=True,
    max_retries=3,
    default_retry_delay=120,
    retry_backoff=True
)
def send_single_user_notification(self, user_id: int, news_id: int):
    """Отправляет уведомление о новой новости конкретному пользователю"""
    try:
        db = self.get_db()
        notification_service = NotificationService(db)
        news_repo = NewsRepository(db)
        user_repo = UserRepository(db)

        # Получаем пользователя и новость
        user = user_repo.get(user_id)
        news = news_repo.get(news_id)

        if not user or not news:
            logger.error(f"User {user_id} or News {news_id} not found")
            return

        # Создаем хеш для идемпотентности
        notification_hash = notification_service.create_notification_hash(
            'new_news', user_id, news_id
        )

        # Проверяем, не отправляли ли уже это уведомление
        if notification_service.is_notification_sent(notification_hash):
            logger.info(f"Notification already sent to user {user_id} for news {news_id}")
            return

        # Логируем попытку отправки
        notification_log = notification_service.log_notification_attempt(
            task_id=self.request.id,
            notification_type='new_news',
            user_id=user_id,
            news_id=news_id,
            content={
                'user_name': user.name,
                'user_email': user.email,
                'news_title': news.title,
                'news_author': news.author.name
            },
            notification_hash=notification_hash
        )

        # Моковая отправка
        email_content = f"""
        SINGLE USER NOTIFICATION
        To: {user.email}
        News: {news.title}
        Time: {time.strftime('%Y-%m-%d %H:%M:%S')}
        """

        with open('email_notifications.log', 'a', encoding='utf-8') as f:
            f.write(email_content + '\n\n')

        # Отмечаем как отправленное
        notification_service.mark_notification_sent(notification_log.id)

        logger.info(f"Successfully sent single notification to {user.email}")

    except Exception as exc:
        logger.error(f"Failed to send single user notification: {str(exc)}")
        raise self.retry(countdown=120, exc=exc)