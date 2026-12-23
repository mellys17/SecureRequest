
"""Pruebas de autenticación y protección CSRF mediante HTTPS."""

import re

import pytest


BASE_URL = "https://localhost"


def get_login_token(client):
    response = client.get("/login", base_url=BASE_URL)
    assert response.status_code == 200

    match = re.search(
        r'name="csrf_token"[^>]*value="([^"]+)"',
        response.get_data(as_text=True),
    )

    assert match is not None
    return match.group(1)


def test_https_referrer_policy(client):
    response = client.get("/login", base_url=BASE_URL)

    assert response.status_code == 200
    assert response.headers["Referrer-Policy"] == "same-origin"


def test_https_login_same_origin(client, account_password):
    token = get_login_token(client)

    response = client.post(
        "/login",
        base_url=BASE_URL,
        headers={"Referer": f"{BASE_URL}/login"},
        data={
            "username": "worker_a",
            "password": account_password,
            "csrf_token": token,
        },
    )

    assert response.status_code == 302

    dashboard = client.get("/requests", base_url=BASE_URL)
    assert dashboard.status_code == 200


@pytest.mark.parametrize(
    "referer",
    [None, "https://example.com/login"],
)
def test_https_rejects_invalid_referer(
    client, account_password, referer
):
    token = get_login_token(client)

    headers = {"Referer": referer} if referer else {}

    response = client.post(
        "/login",
        base_url=BASE_URL,
        headers=headers,
        data={
            "username": "worker_a",
            "password": account_password,
            "csrf_token": token,
        },
    )

    assert response.status_code == 400


def test_https_login_requires_csrf(client, account_password):
    response = client.post(
        "/login",
        base_url=BASE_URL,
        headers={"Referer": f"{BASE_URL}/login"},
        data={
            "username": "worker_a",
            "password": account_password,
        },
    )

    assert response.status_code == 400
