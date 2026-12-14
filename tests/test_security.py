"""Security tests: the service refuses tampered or unverified model files."""
import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from serve.security import verify_model_file  # noqa: E402


def test_accepts_matching_hash(tmp_path):
    f = tmp_path / "model.bin"
    f.write_bytes(b"trusted model bytes")
    verify_model_file(str(f), hashlib.sha256(b"trusted model bytes").hexdigest())


def test_rejects_tampered_file(tmp_path):
    f = tmp_path / "model.bin"
    f.write_bytes(b"trusted model bytes")
    good = hashlib.sha256(f.read_bytes()).hexdigest()
    f.write_bytes(b"tampered model bytes")
    with pytest.raises(RuntimeError, match="hash mismatch"):
        verify_model_file(str(f), good)


def test_rejects_missing_hash(tmp_path):
    f = tmp_path / "model.bin"
    f.write_bytes(b"x")
    with pytest.raises(RuntimeError, match="refusing"):
        verify_model_file(str(f), None)
