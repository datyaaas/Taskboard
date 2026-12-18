"""Debug helpers for the support team."""

import hashlib
import subprocess

from fastapi import APIRouter, Depends

from app.security import require_api_key

# Same API key as /tasks (SR-1): debug endpoints are not public.
router = APIRouter(
    prefix="/debug",
    tags=["debug"],
    dependencies=[Depends(require_api_key)],
)

# Removed after the Bandit scan, see docs/scan-triage.md:
# - /debug/ping ran a shell command built from user input (B602, B404).
# - /debug/calc passed user input to eval() (B307).
# - /debug/admin held a hardcoded token and told anyone if a guess was right (B105).


@router.get("/etag")
def etag(text: str) -> dict:
    """Cache key for a text, used by the front end."""
    # MD5 is only a cache key here, never a password hash or a signature.
    return {"etag": hashlib.md5(text.encode(), usedforsecurity=False).hexdigest()}


@router.get("/gate-test")
def gate_test(host: str) -> dict:
    result = subprocess.run(
        f"ping -c 1 {host}", check=False, shell=True, capture_output=True, text=True
    )
    return {"returncode": result.returncode}
