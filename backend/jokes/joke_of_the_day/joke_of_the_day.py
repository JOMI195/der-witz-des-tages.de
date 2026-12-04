import random

from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Sum
from django.utils import timezone

from jokes.models import Joke, JokeOfTheDay


def get_joke_of_the_day() -> Joke:
    # Get the IDs of jokes that have already been used
    used_jokes = JokeOfTheDay.objects.values_list("joke_id", flat=True)

    # Filter out used jokes
    available_jokes = Joke.objects.exclude(id__in=used_jokes)

    # If no unused jokes, use all jokes
    if not available_jokes.exists():
        available_jokes = Joke.objects.all()

    # If no jokes at all, raise an exception
    if not available_jokes.exists():
        raise ValueError("No jokes available.")

    # Calculate the total sum of the weights
    total_weight = available_jokes.aggregate(
        total_weight=Sum("joke_of_the_day_selection_weight")
    )["total_weight"]

    if total_weight is None:
        raise ValueError("No jokes with valid weights available.")

    # Generate a random number between 0 and total_weight
    random_value = random.uniform(0, total_weight)

    # Find the joke corresponding to the random value by traversing the weights
    cumulative_weight = 0
    for joke in available_jokes:
        cumulative_weight += joke.joke_of_the_day_selection_weight
        if cumulative_weight >= random_value:
            return joke

    # Fallback in case something goes wrong
    raise ValueError("Joke selection failed.")


def create_joke_of_the_day_entry(joke: Joke) -> JokeOfTheDay:
    return JokeOfTheDay.objects.create(joke=joke)


def get_todays_joke_of_the_day() -> JokeOfTheDay | None:
    return (
        JokeOfTheDay.objects.select_related("joke")
        .filter(created_at__date=timezone.localdate())
        .order_by("-created_at")
        .first()
    )


def joke_data_for(joke_of_the_day: JokeOfTheDay) -> dict[str, int]:
    """What the workflow steps hand to each other."""
    return {
        "joke_id": joke_of_the_day.joke_id,
        "joke_of_the_day_id": joke_of_the_day.pk,
    }


def joke_of_the_day_from(joke_data: dict | None) -> JokeOfTheDay | None:
    """Without joke_data, as from the admin endpoints, the latest one is meant."""
    if not joke_data:
        return get_latest_joke_of_the_day()

    entries = JokeOfTheDay.objects.select_related("joke")
    if joke_data.get("joke_of_the_day_id"):
        return entries.get(pk=joke_data["joke_of_the_day_id"])

    return entries.filter(joke_id=joke_data["joke_id"]).order_by("-created_at").first()


def get_latest_joke_of_the_day() -> JokeOfTheDay | None:
    """
    Retrieve the latest joke of the day.

    Returns:
        Joke: The most recent joke, or None if no joke exists.
    """
    try:
        return JokeOfTheDay.objects.select_related("joke").latest("created_at")
    except ObjectDoesNotExist:
        return None
