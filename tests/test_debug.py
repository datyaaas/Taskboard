"""Tests for the debug router after the Bandit fixes (docs/scan-triage.md)."""

import pytest


def test_etag_is_a_stable_md5_hex(client):
    first = client.get("/debug/etag", params={"text": "hello"})
    second = client.get("/debug/etag", params={"text": "hello"})
    assert first.status_code == 200
    assert first.json() == second.json()
    assert first.json()["etag"] == "5d41402abc4b2a76b9719d911017c592"


def test_etag_requires_the_api_key(anonymous_client):
    response = anonymous_client.get("/debug/etag", params={"text": "hello"})
    assert response.status_code == 401


@pytest.mark.parametrize(
    "path, params",
    [
        ("/debug/ping", {"host": "example.com;cat /etc/passwd"}),
        ("/debug/calc", {"expression": "__import__('os').getcwd()"}),
        ("/debug/admin", {"token": "anything"}),
    ],
)
def test_dangerous_endpoints_are_gone(client, path, params):
    assert client.get(path, params=params).status_code == 404
