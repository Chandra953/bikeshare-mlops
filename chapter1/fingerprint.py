"""Record the three things that produced a model: code, data and
environment.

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


def git(*args):
    return subprocess.run(
        ["git", *args], capture_output=True, text=True
    )


def git_commit():
    try:
        inside = git("rev-parse", "--is-inside-work-tree")
    except FileNotFoundError:
        return "git-not-installed"
    if inside.returncode != 0:
        return "not-a-git-repo"
    head = git("rev-parse", "HEAD")
    if head.returncode != 0:
        return "no-commits-yet"
    # Changed tracked files make the commit "dirty". New files
    # you never added (like the CSV itself) don't count.
    changes = git("status", "--porcelain", "--untracked-files=no")
    dirty = "-dirty" if changes.stdout.strip() else ""
    return head.stdout.strip() + dirty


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
        sys.exit("usage: python fingerprint.py DATA_FILE.csv")
    data_path = sys.argv[1]
    now = datetime.now(timezone.utc)
    record = {
        "created_utc": now.isoformat(timespec="seconds"),
        "code_commit": git_commit(),
        "data_file": data_path,
        "data_sha256": sha256_of(data_path),
        "python": platform.python_version(),
        "packages": package_versions(
            ["scikit-learn", "numpy", "pandas", "scipy"]
        ),
    }
    print(json.dumps(record, indent=2))
