"""Security helpers for the model service: API keys and model
file integrity."""
import hashlib
import hmac
import os
from pathlib import Path
from typing import Annotated

from fastapi import Header, HTTPException

KEYS_FILE = "/var/run/secrets/station-api/keys"


def load_api_keys() -> list[bytes]:
    """Keys come from a mounted secret file, one per line,
    never from code. The file is read on every request: a
    small cost, and it means an updated Secret rotates keys
    without a restart."""
    path = Path(os.getenv("API_KEYS_FILE", KEYS_FILE))
    try:
        lines = path.read_text().splitlines()
    except FileNotFoundError:
        return []
    return [k.strip().encode() for k in lines if k.strip()]


ApiKey = Annotated[str | None, Header()]


def require_api_key(x_api_key: ApiKey = None) -> None:
    # A missing header arrives as None, so it gets a 401 here
    # rather than FastAPI's 422. Comparing bytes in constant
    # time works for any input, ASCII or not, and checking
    # every key doesn't reveal which one was close.
    given = (x_api_key or "").encode()
    ok = False
    for key in load_api_keys():
        ok |= hmac.compare_digest(given, key)
    if not given or not ok:
        raise HTTPException(
            401, detail="missing or invalid API key",
            headers={"WWW-Authenticate": "ApiKey"})


def file_sha256(path: str) -> str:
    # file_digest reads in chunks, so a large model never has
    # to fit in memory at once.
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify_model_file(path: str, expected: str | None) -> None:
    """Refuse a model file whose hash doesn't match the one
    recorded in the registry."""
    if not expected:
        raise RuntimeError("MODEL_SHA256 is not set; refusing "
                           "to load an unverified model")
    actual = file_sha256(path)
    if not hmac.compare_digest(actual, expected.lower()):
        # Name the file, not the hashes: logs don't need them.
        raise RuntimeError(f"model hash mismatch for {path}")
