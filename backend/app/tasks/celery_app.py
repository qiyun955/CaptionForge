"""
CaptionForge - Celery 配置
"""
from celery import Celery
from ..config import CELERY_BROKER_URL, CELERY_RESULT_BACKEND

celery_app = Celery(
    "caption_forge",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,       # 硬限制：1小时
    task_soft_time_limit=3000,  # 软限制：50分钟
    worker_max_tasks_per_child=10,
    worker_prefetch_multiplier=1,
)

celery_app.autodiscover_tasks(["app.tasks"])
