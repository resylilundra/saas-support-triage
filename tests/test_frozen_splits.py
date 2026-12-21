import hashlib
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCK_PATH = PROJECT_ROOT / "data" / "SPLITS.lock"


def test_frozen_split_hashes_match_lock():
    entries = {}
    for line in LOCK_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            relpath, digest = line.split(None, 1)
            entries[relpath] = digest

    assert entries
    for relpath, expected in entries.items():
        path = PROJECT_ROOT / relpath
        content = path.read_bytes().replace(b"\r\n", b"\n")
        actual = hashlib.sha256(content).hexdigest()
        assert actual == expected, f"Frozen split changed: {relpath}"
