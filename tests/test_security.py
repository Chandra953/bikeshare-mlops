"""Security tests: the service refuses tampered or
unverified model files."""
import hashlib

import pytest

from serve.security import verify_model_file

DATA = b"trusted model bytes"


def test_accepts_matching_hash(tmp_path):
    f = tmp_path / "model.bin"
    f.write_bytes(DATA)
    verify_model_file(str(f), hashlib.sha256(DATA).hexdigest())


def test_rejects_tampered_file(tmp_path):
    f = tmp_path / "model.bin"
    f.write_bytes(b"tampered model bytes")
    good = hashlib.sha256(DATA).hexdigest()
    with pytest.raises(RuntimeError, match="hash mismatch"):
        verify_model_file(str(f), good)


def test_rejects_missing_hash(tmp_path):
    f = tmp_path / "model.bin"
    f.write_bytes(DATA)
    with pytest.raises(RuntimeError, match="refusing"):
        verify_model_file(str(f), None)
