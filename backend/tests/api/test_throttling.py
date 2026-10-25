import pytest

pytestmark = [pytest.mark.django_db, pytest.mark.throttled]


def test_burst_rate_answers_429(client, throttled):
    statuses = [
        client.get("/api/jokes/latest-joke-of-the-day/").status_code
        for _ in range(61)
    ]

    assert statuses[:60] == [200] * 60
    assert statuses[60] == 429


def test_throttling_is_off_without_the_fixture(client):
    statuses = {
        client.get("/api/jokes/latest-joke-of-the-day/").status_code
        for _ in range(61)
    }

    assert statuses == {200}
