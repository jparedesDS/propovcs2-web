"""The collector's store, data/collected.json: what it read of each player
(prosettings.net, cybershoke.net), the videos' views and the settings changes.
Written deterministically, so a run that learns nothing changes no bytes."""

from __future__ import annotations

import json
from pathlib import Path


def empty() -> dict:
    return {"players": {}, "views": {}, "changes": []}


def load_store(path: Path) -> dict:
    """The store, or an empty one when the file is missing or unreadable."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return empty()
    return {**empty(), **data} if isinstance(data, dict) else empty()


def save_store(path: Path, data: dict) -> bool:
    """Write the store; whether the file's bytes changed."""
    path = Path(path)
    text = json.dumps(data, sort_keys=True, indent=1, ensure_ascii=False) + "\n"
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return True
