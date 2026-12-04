import os

from celery.schedules import crontab, timedelta

broker_host = os.environ.get("REDIS_HOST")
broker_port = os.environ.get("REDIS_PORT")
broker_db = os.environ.get("REDIS_DB")

broker_url = f"redis://{broker_host}:{broker_port}/{broker_db}"

broker_connection_max_retries = None
broker_connection_retry = True
broker_connection_retry_on_startup = True

result_backend = "django-db"
result_extended = True

timezone = "Europe/Berlin"

beat_schedule = {
    "delete-inactive-users-every-24-hours": {
        "task": "user_core.tasks.delete_inactive_users",
        "schedule": crontab(minute=0, hour=0),  # Runs daily at midnight
    },
    "delete-inactive-newsletter-recipients-every-24-hours": {
        "task": "joke_newsletter.tasks.delete_inactive_newsletter_recipients",
        "schedule": crontab(minute=0, hour=0),  # Runs daily at midnight
    },
    # Also picks up a fresh deployment: nginx writes a new template.html with
    # the new asset hashes, which the render has to be rebuilt from.
    "render-seo-pages-every-30-minutes": {
        "task": "seo.tasks.render_seo_pages",
        "schedule": timedelta(minutes=30),
    },
}

# Check for production environment
PRODUCTION = os.environ.get("PRODUCTION", False) == "True"
if PRODUCTION:
    beat_schedule["joke-of-the-day-full-workflow"] = {
        "task": "workflows.tasks.joke_of_the_day_full_workflow",
        "schedule": crontab(hour=5, minute=0),  # Runs daily at 5 AM
    }
    beat_schedule["joke-of-the-day-catch-up"] = {
        "task": "workflows.tasks.catch_up_joke_of_the_day",
        "schedule": crontab(hour="7,10,14", minute=0),
    }
    beat_schedule["instagram-daily-share"] = {
        "task": "socials_sharing.tasks.dispatch_daily_instagram_share",
        "schedule": crontab(hour="8-23", minute="*/10"),
    }
