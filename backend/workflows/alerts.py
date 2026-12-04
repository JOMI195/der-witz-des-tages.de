import logging

from django.conf import settings
from django.core.cache import cache
from django.core.mail import mail_admins

logger = logging.getLogger(__name__)

ALERTED_TASKS = {
    "jokes.tasks.select_joke_of_the_day",
    "jokes.tasks.create_joke_picture",
    "jokes.tasks.create_shareable_image",
    "joke_newsletter.tasks.send_newsletter",
    "socials_sharing.tasks.share_on_socials",
    "workflows.tasks.dispatch_missing_steps",
    "workflows.tasks.catch_up_joke_of_the_day",
    "workflows.tasks.joke_of_the_day_full_workflow",
}
ALERT_INTERVAL_SECONDS = 60 * 60


def alert_failed_task(task_name, task_id, exception, args) -> bool:
    """Runs once retries are used up, at most one mail per task and hour."""
    if task_name not in ALERTED_TASKS or not settings.ADMINS:
        return False

    if not cache.add(f"task-failure-alert:{task_name}", True, ALERT_INTERVAL_SECONDS):
        return False

    try:
        mail_admins(
            subject=f"Task {task_name} failed",
            message=(
                f"Task: {task_name}\n"
                f"Task ID: {task_id}\n"
                f"Arguments: {args}\n"
                f"Error: {exception!r}\n"
            ),
        )
    except Exception:
        logger.exception("Could not send the failure alert for %s", task_name)
        return False

    return True
