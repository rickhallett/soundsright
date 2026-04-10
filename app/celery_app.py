from celery import Celery

from app.config import settings

celery = Celery("soundsright", broker=settings.redis_url)
celery.conf.update(
    result_backend=settings.redis_url,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

celery.autodiscover_tasks(
    ["app.corpus", "app.rubric", "app.generator", "app.scorer"]
)
