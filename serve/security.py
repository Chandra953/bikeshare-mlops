"""Security helpers for the model service: API keys and model file integrity."""
import hashlib
import hmac
import os
from pathlib import Path

from fastapi import Header, HTTPException


def load_api_keys() -> set[str]:
    """Keys come from a mounted secret file (one per line), never from code."""
    path = os.getenv("API_KEYS_FILE", "/var/run/secrets/station-api/keys")
    try:
        return {line.strip() for line in Path(path).read_text().splitlines() if line.strip()}
    except FileNotFoundError:
        return set()


def require_api_key(x_api_key: str = Header(default="")) -> None:
    keys = load_api_keys()
    # Constant-time comparison avoids leaking key contents through response timing.
    if not keys or not any(hmac.compare_digest(x_api_key, k) for k in keys):
        raise HTTPException(status_code=401, detail="missing or invalid API key")


def verify_model_file(path: str, expected_sha256: str | None) -> None:
    """Refuse to load a model file whose hash doesn't match the registry's record."""
    if not expected_sha256:
        raise RuntimeError("MODEL_SHA256 is not set; refusing to load an unverified model")
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if not hmac.compare_digest(digest, expected_sha256):
        raise RuntimeError(f"model hash mismatch: expected {expected_sha256}, got {digest}")
