"""Utilities for robust file I/O used across the local AI stack."""
from __future__ import annotations

from pathlib import Path
import json
import tempfile
import time
from typing import Any, Dict

ENCODING = "utf-8"


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def atomic_write_text(path: Path, text: str) -> None:
    """Write text to *path* atomically using a temporary file."""
    ensure_parent(path)
    with tempfile.NamedTemporaryFile("w", encoding=ENCODING, dir=str(path.parent), delete=False) as tmp:
        tmp.write(text)
        tmp.flush()
        tmp_name = Path(tmp.name)
    tmp_name.replace(path)


def atomic_write_json(path: Path, data: Any) -> None:
    atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2))


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding=ENCODING) as fh:
        return json.load(fh)


def append_jsonl(path: Path, record: Dict[str, Any]) -> None:
    ensure_parent(path)
    with path.open("a", encoding=ENCODING) as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def timestamp() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
