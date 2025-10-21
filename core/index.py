"""Persistent JSONL-backed index for local retrieval."""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from . import algos
from .io import append_jsonl, ensure_parent


@dataclass
class IndexedDocument:
    doc_id: str
    title: str
    url: str
    text: str
    tokens: List[str] = field(default_factory=list)
    term_counts: Dict[str, int] = field(default_factory=dict)
    length: int = 0

    @classmethod
    def from_json(cls, payload: Dict[str, object]) -> "IndexedDocument":
        tokens = list(payload.get("tokens", []))  # backward compatible
        if not tokens and "text" in payload:
            tokens = algos.tokenize(str(payload["text"]))
        term_counts = {
            k: int(v) for k, v in dict(payload.get("tf", {})).items()
        }
        length = int(payload.get("len", 0) or len(tokens))
        return cls(
            doc_id=str(payload.get("id")),
            title=str(payload.get("title", "")),
            url=str(payload.get("url", "")),
            text=str(payload.get("text", "")),
            tokens=tokens,
            term_counts=term_counts or algos.raw_term_counts(tokens),
            length=length or len(tokens),
        )

    def to_json(self) -> Dict[str, object]:
        return {
            "id": self.doc_id,
            "title": self.title,
            "url": self.url,
            "text": self.text,
            "tf": self.term_counts,
            "len": self.length,
        }


class LocalIndex:
    def __init__(self, directory: Path):
        self.directory = directory
        ensure_parent(directory / "dummy")
        self.documents: Dict[str, IndexedDocument] = {}
        self.idf: Dict[str, float] = {}

    def _jsonl_paths(self) -> List[Path]:
        return sorted(self.directory.glob("*.jsonl"))

    def load(self) -> None:
        self.documents.clear()
        for path in self._jsonl_paths():
            with path.open("r", encoding="utf-8") as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    payload = json.loads(line)
                    doc = IndexedDocument.from_json(payload)
                    if not doc.doc_id:
                        doc.doc_id = str(uuid.uuid4())
                    self.documents[doc.doc_id] = doc
        self._recompute_idf()

    def _recompute_idf(self) -> None:
        tokens = [doc.tokens for doc in self.documents.values()]
        self.idf = algos.inverse_document_frequency(tokens) if tokens else {}

    def iter_documents(self) -> Iterable[IndexedDocument]:
        return self.documents.values()

    def add_document(
        self,
        title: str,
        url: str,
        text: str,
        doc_id: Optional[str] = None,
        persist: bool = True,
    ) -> IndexedDocument:
        tokens = algos.tokenize(text)
        term_counts = algos.raw_term_counts(tokens)
        doc = IndexedDocument(
            doc_id=doc_id or str(uuid.uuid4()),
            title=title,
            url=url,
            text=text,
            tokens=tokens,
            term_counts=term_counts,
            length=len(tokens),
        )
        self.documents[doc.doc_id] = doc
        self._recompute_idf()
        if persist:
            path = self.directory / "index.jsonl"
            append_jsonl(path, doc.to_json())
        return doc

    def search(self, query: str, top_n: int = 5) -> List[Tuple[IndexedDocument, float]]:
        if not self.documents:
            return []
        tokens = algos.tokenize(query)
        if not tokens:
            return []
        doc_entries: List[Tuple[str, Dict[str, int], int]] = [
            (doc.doc_id, doc.term_counts, doc.length) for doc in self.documents.values()
        ]
        scores = algos.bm25_scores(tokens, doc_entries, self.idf)
        ranked = sorted(
            ((self.documents[doc_id], score) for doc_id, score in scores.items()),
            key=lambda pair: pair[1],
            reverse=True,
        )
        return ranked[:top_n]

    def as_passages(self, doc_ids: Sequence[str], max_chars: int = 600) -> List[str]:
        passages = []
        for doc_id in doc_ids:
            doc = self.documents.get(doc_id)
            if not doc:
                continue
            snippet = doc.text.strip()
            passages.append(snippet[:max_chars])
        return passages
