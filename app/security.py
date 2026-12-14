"""API key authentication for TaskBoard (requirement SR-1)."""
import os
import secrets

from fastapi import Header, HTTPException

API_KEY_ENV = "TASKBOARD_API_KEY"


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """FastAPI dependency: reject the request unless it carries the right key."""
    expected = os.environ.get(API_KEY_ENV)

    # TEMPORARY fail-open version, only to prove that test 5 catches it. Do not merge.
    if not expected:
        return

    if x_api_key is None or not secrets.compare_digest(
        x_api_key.encode(), expected.encode()
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
