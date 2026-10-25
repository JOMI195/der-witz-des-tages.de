import pytest

pytestmark = pytest.mark.django_db

CONTACT = "/api/contactMe/"
MESSAGE = {
    "name": "Max",
    "subject": "Hallo",
    "email": "max@der-witz-des-tages.local",
    "message": "Tolle Witze!",
}


def test_valid_message_is_mailed_to_the_site(client, mailoutbox, settings):
    response = client.post(CONTACT, MESSAGE, format="json")

    assert response.status_code == 200
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == [settings.DEFAULT_FROM_EMAIL]
    assert "max@der-witz-des-tages.local" in mailoutbox[0].subject
    assert "Tolle Witze!" in mailoutbox[0].body


@pytest.mark.parametrize("field", ["name", "subject", "email", "message"])
def test_every_field_is_required(client, field):
    payload = {key: value for key, value in MESSAGE.items() if key != field}

    response = client.post(CONTACT, payload, format="json")

    assert response.status_code == 400
    assert field in response.data


def test_overlong_message_is_rejected(client):
    response = client.post(CONTACT, {**MESSAGE, "message": "x" * 2001}, format="json")

    assert response.status_code == 400


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_other_methods_are_not_allowed(client, method):
    assert getattr(client, method)(CONTACT).status_code == 405
