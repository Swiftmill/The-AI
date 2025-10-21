"""Entry point launching the Dexter tkinter UI and agent pipeline."""
from __future__ import annotations

from pathlib import Path

from core.agent import LocalAgent
from core.index import LocalIndex
from core.memory import MemoryStore
from ui.app import launch_ui


def _seed_index(index: LocalIndex) -> None:
    if list(index.iter_documents()):
        return
    samples = [
        (
            "Dexter: présentation",
            "local://dexter-intro",
            "Dexter est une IA locale conçue pour apprendre des conversations. "
            "Elle stocke ses connaissances en fichiers et privilégie la sobriété.",
        ),
        (
            "Dexter: mode hors ligne",
            "local://dexter-offline",
            "Dexter fonctionne hors-ligne en exploitant un index JSONL. "
            "Active l'option web pour déclencher la recherche sur Internet.",
        ),
        (
            "Dexter: mémoire",
            "local://dexter-memory",
            "Dexter mémorise les notes quand tu écris 'souviens-toi'. "
            "Tu peux modifier les notes via l'onglet mémoire.",
        ),
    ]
    for title, url, text in samples:
        index.add_document(title=title, url=url, text=text, persist=True)


def main() -> None:
    root = Path(__file__).resolve().parent
    data_dir = root / "data"
    index_dir = data_dir / "index"
    pages_dir = data_dir / "pages"
    logs_dir = data_dir / "logs"
    memory_path = data_dir / "memory" / "profile.json"

    index = LocalIndex(index_dir)
    index.load()
    _seed_index(index)

    memory = MemoryStore(memory_path)

    agent = LocalAgent(index=index, memory=memory, pages_dir=pages_dir, logs_dir=logs_dir)
    launch_ui(agent, index, memory)


if __name__ == "__main__":
    main()
