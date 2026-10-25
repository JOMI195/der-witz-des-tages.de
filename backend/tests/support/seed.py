"""The seeded world, read straight from seed-data/ so the two never drift.

seed_alice is the default subject; carol absorbs the destructive cases.
"""

import json
from functools import cache

from django.conf import settings

ALICE = "seed_alice"
BOB = "seed_bob"
CAROL = "seed_carol"
ADMIN = "admin"


@cache
def _load(name):
    with open(settings.SEED_DATA_DIR / f"{name}.json", encoding="utf-8") as f:
        return json.load(f)


def users():
    return {entry["username"]: entry for entry in _load("users")}


def user(username):
    return users()[username]


def email(username):
    return user(username)["email"]


def credentials(username):
    entry = user(username)
    return entry["email"], entry["password"]


def jokes():
    return _load("jokes")


def jokes_of_the_day():
    return sorted(_load("jokes-of-the-day"), key=lambda entry: entry["days_ago"])


def latest_joke_of_the_day():
    return jokes_of_the_day()[0]


def jokes_of_the_day_with_picture():
    return [entry for entry in jokes_of_the_day() if entry["picture_file"]]


def newsletter_recievers():
    return {entry["email"]: entry for entry in _load("newsletter-recievers")}


def active_reciever():
    return next(r for r in _load("newsletter-recievers") if r["is_active"])


def pending_reciever():
    return next(r for r in _load("newsletter-recievers") if not r["is_active"])
