from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "trade_and_study",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.modules.coins.tasks"],
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "sync-top-coins-every-minute": {
            "task": "app.modules.coins.tasks.sync_top_coins_task",
            "schedule": crontab(minute="*"),
            "kwargs": {"limit": 100, "convert": "USD"},
        },
    },
)
