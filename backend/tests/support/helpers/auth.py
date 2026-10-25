"""Signing in the way the SPA does: djoser JWT, sent as a Bearer header."""

from rest_framework.test import APIClient

from tests.support import seed


def sign_in_with(client, email, password):
    response = client.post(
        "/api/auth/jwt/create/",
        {"email": email, "password": password},
        format="json",
    )
    assert response.status_code == 200, response.data
    client.access_token = response.data["access"]
    client.refresh_token = response.data["refresh"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {client.access_token}")
    return client


def sign_in(client, username=seed.ALICE):
    return sign_in_with(client, *seed.credentials(username))


def new_client():
    return APIClient()
