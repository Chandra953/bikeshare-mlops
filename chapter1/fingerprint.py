"""Record the three things that produced a model: code, data, and environment.

Usage:  python fingerprint.py path/to/training_data.csv
"""
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_commit():
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
        return out.stdout.strip() + ("-dirty" if dirty else "")
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "not-a-git-repo"


def package_versions(names):
    found = {}
    for name in names:
        try:
            found[name] = version(name)
        except PackageNotFoundError:
            found[name] = "not installed"
    return found


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python fingerprint.py path/to/training_data.csv")
    data_path = sys.argv[1]
    record = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "code_commit": git_commit(),
        "data_file": data_path,
        "data_sha256": sha256_of(data_path),
        "python": platform.python_version(),
        "packages": package_versions(["scikit-learn", "numpy", "pandas", "scipy"]),
    }
    print(json.dumps(record, indent=2))
