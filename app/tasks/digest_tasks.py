import logging
import time
from datetime import datetime, timedelta
from celery import Task
from sqlalchemy.orm import Session
from app.core.celery_config import celery_app
from app.database.session import get_db
from app.services.notification_service import NotificationService
from app.database.repositories.news import NewsRepository
from app.database.repositories.users import UserRepository

logger = logging.getLogger(__name__)


class BaseTaskWithDB(Task):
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
    default_retry_delay=300,  # 5 minutes
    retry_backoff=True
)
def send_weekly_digest(self):
    """Отправляет еженедельный дайджест новостей всем пользователям"""
    try:
        db = self.get_db()
        notification_service = NotificationService(db)
        news_repo = NewsRepository(db)

        # Вычисляем дату неделю назад
        week_ago = datetime.utcnow() - timedelta(days=7)

        # Получаем новости за последнюю неделю
        recent_news = db.query(NewsRepository.model).filter(
            NewsRepository.model.publication_date >= week_ago
        ).all()

        if not recent_news:
            logger.info("No recent news for weekly digest")
            return

        # Получаем всех пользователей
        users = notification_service.get_users_for_notifications()

        logger.info(f"Sending weekly digest to {len(users)} users with {len(recent_news)} news")

        for user in users:
            try:
                # Создаем хеш для идемпотентности (на основе недели)
                week_str = datetime.utcnow().strftime('%Y-%U')  # Год и номер недели
                notification_hash = notification_service.create_notification_hash(
                    'weekly_digest', user['id']
                ) + f":{week_str}"

                # Проверяем, не отправляли ли уже дайджест на этой неделе
                if notification_service.is_notification_sent(notification_hash):
                    logger.info(f"Weekly digest already sent to user {user['id']} for week {week_str}")
                    continue

                # Логируем попытку отправки
                notification_log = notification_service.log_notification_attempt(
                    task_id=self.request.id,
                    notification_type='weekly_digest',
                    user_id=user['id'],
                    news_id=None,
                    content={
                        'user_name': user['name'],
                        'user_email': user['email'],
                        'news_count': len(recent_news),
                        'period': 'week',
                        'news_titles': [news.title for news in recent_news]
                    },
                    notification_hash=notification_hash
                )

                # Моковая отправка дайджеста
                self._mock_send_digest(user, recent_news, notification_log.id)

                # Отмечаем как отправленное
                notification_service.mark_notification_sent(notification_log.id)

                logger.info(f"Successfully sent weekly digest to {user['email']}")

                # Задержка между отправками
                time.sleep(0.1)

            except Exception as e:
                logger.error(f"Failed to send digest to user {user['id']}: {str(e)}")
                if notification_log:
                    notification_service.mark_notification_failed(notification_log.id, str(e))
                continue

        logger.info("Completed sending weekly digests")

    except Exception as exc:
        logger.error(f"Failed to process weekly digest task: {str(exc)}")
        raise self.retry(countdown=300, exc=exc)

    def _mock_send_digest(self, user: dict, recent_news: list, notification_log_id: int):
        """Моковая отправка еженедельного дайджеста"""
        digest_content = f"""
        =========================================
        WEEKLY NEWS DIGEST
        =========================================
        To: {user['email']}
        Subject: Your Weekly News Digest

        Hello {user['name']}!

        Here are the news from the past week:

        """

        for i, news in enumerate(recent_news, 1):
            digest_content += f"{i}. {news.title} (by {news.author.name})\n"
            digest_content += f"   Preview: {str(news.content)[:100]}...\n\n"

        digest_content += f"""
        Total news: {len(recent_news)}

        Notification ID: {notification_log_id}
        Sent at: {time.strftime('%Y-%m-%d %H:%M:%S')}
        =========================================
        """

        # Логируем в файл
        with open('weekly_digests.log', 'a', encoding='utf-8') as f:
            f.write(digest_content + '\n\n')

        logger.info(f"Mock weekly digest sent to {user['email']} with {len(recent_news)} news")