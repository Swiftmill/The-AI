# My Local AI – Dexter

Dexter est une IA locale autonome écrite en Python standard. Elle apprend au fil des conversations, peut explorer le web (Google ou DuckDuckGo) et stocke toutes ses données sous forme de fichiers JSONL/TXT.

## Fonctionnalités

- **Interface desktop** tkinter sombre avec toggles "Autoriser web" et ingestion de fichiers.
- **RAG local** via TF‑IDF + BM25 + TextRank (implémentations maison).
- **Recherche web** via `urllib` (Google → DuckDuckGo en secours) et extraction de contenu.
- **Mémoire persistante** dans `data/memory/profile.json` avec notes éditables.
- **Index JSONL** incrémental stocké dans `data/index/` et cache de pages dans `data/pages/`.
- **Logs de session** JSONL dans `data/logs/`.
- **Packaging Windows** en exécutable `.exe` autonome via PyInstaller (`tools/pack_win.bat`).

## Installation & exécution (développement)

Pré-requis : Python 3.11.

```bash
python main.py
```

La fenêtre Dexter s'ouvre. Tape un message, active la recherche web si nécessaire.

## Packaging Windows

Sur Windows, exécute :

```bat
call tools\pack_win.bat
```

Le binaire `dist\MyLocalAI.exe` est auto‑portant.

## Structure du dépôt

```
my_local_ai/
  main.py
  core/
    agent.py
    algos.py
    index.py
    crawl.py
    memory.py
    heuristics.py
    io.py
  ui/
    app.pyw
    theme.py
  data/
    index/index.jsonl
    pages/
    memory/profile.json
    logs/
  tools/pack_win.bat
  tests/test_algos.py
```

## Tests

Tests unitaires basiques sur les algorithmes :

```bash
python -m unittest tests/test_algos.py
```

## Notes

- Aucun paquet tiers requis à l'exécution.
- Les requêtes web utilisent un User-Agent dédié et un timeout de 10 s.
- Les écritures de fichiers se font de manière atomique.
