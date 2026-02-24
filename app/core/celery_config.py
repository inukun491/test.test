import os
from celery import Celery
from app.core.config import settings

# Создаем экземпляр Celery
celery_app = Celery(
    "news_notifications",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.email_tasks",
        "app.tasks.digest_tasks"
    ]
)

# Конфигурация Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Europe/Moscow',
    enable_utc=True,

    # Retry configuration
    task_acks_late=True,
    task_reject_on_worker_lost=True,

    # Graceful shutdown
    worker_cancel_long_running_tasks_on_connection_loss=True,
    worker_prefetch_multiplier=1,

    # Beat schedule for periodic tasks
    beat_schedule={
        'weekly-digest': {
            'task': 'app.tasks.digest_tasks.send_weekly_digest',
            'schedule': 604800.0,  # 7 days in seconds
            'options': {
                'expires': 3600,  # 1 hour
            }
        },
    }
)


# Graceful shutdown handlers
@celery_app.task_acks_late
def task_acks_late(task):
    return True


@celery_app.worker_shutting_down
def worker_shutting_down(sig, how, exitcode):
    print(f"Worker shutting down: {sig} {how} {exitcode}")