"""Profile and memory persistence utilities."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from .io import atomic_write_json, read_json


class MemoryStore:
    def __init__(self, path: Path):
        self.path = path
        self.data: Dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        self.data = read_json(self.path, default={})

    def save(self) -> None:
        atomic_write_json(self.path, self.data)

    def get(self, key: str, default: Optional[Any] = None) -> Any:
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value
        self.save()

    def notes(self) -> Dict[str, Any]:
        return self.data.get("notes", {})

    def add_note(self, key: str, value: str) -> None:
        notes = dict(self.notes())
        notes[key] = value
        self.data["notes"] = notes
        self.save()

    def merge_notes(self, updates: Dict[str, str]) -> None:
        notes = dict(self.notes())
        notes.update(updates)
        self.data["notes"] = notes
        self.save()
