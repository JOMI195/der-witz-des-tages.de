import os

from celery import Celery
from celery.signals import task_failure

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

celery = Celery("config")
default_config = "config.celeryconfig"
celery.config_from_object(default_config)
celery.autodiscover_tasks()


@task_failure.connect
def alert_admins_on_failure(
    sender=None, task_id=None, exception=None, args=None, **kwargs
):
    from workflows.alerts import alert_failed_task

    alert_failed_task(sender.name, task_id, exception, args)
