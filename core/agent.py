"""Agent orchestration: retrieval, browsing, synthesis."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from . import algos, crawl, heuristics
from .index import LocalIndex, IndexedDocument
from .io import append_jsonl, ensure_parent, timestamp, atomic_write_text
from .memory import MemoryStore


class LocalAgent:
    def __init__(
        self,
        index: LocalIndex,
        memory: MemoryStore,
        pages_dir: Path,
        logs_dir: Path,
    ) -> None:
        self.index = index
        self.memory = memory
        self.pages_dir = pages_dir
        self.logs_dir = logs_dir
        ensure_parent(logs_dir / "session.log")
        self.session_id = timestamp()

    def ask(self, prompt: str, allow_web: bool = False, top_n: int = 3) -> Dict[str, object]:
        prompt = prompt.strip()
        local_hits = self.index.search(prompt, top_n=top_n)
        confidence = heuristics.confidence_from_scores([score for _, score in local_hits])
        sources: List[Tuple[str, str]] = []
        used_docs: List[str] = []
        if local_hits:
            for doc, score in local_hits:
                sources.append((doc.url or doc.title, float(score)))
                used_docs.append(doc.doc_id)
        gathered_texts = [doc.text for doc, _ in local_hits]

        fetched_docs: List[IndexedDocument] = []
        if allow_web and heuristics.should_search_web(confidence):
            fetched_docs = self._web_enrich(prompt, limit=top_n)
            for doc in fetched_docs:
                sources.append((doc.url or doc.title, 0.4))
                used_docs.append(doc.doc_id)
                gathered_texts.append(doc.text)

        summary = self._summarise(gathered_texts)
        if not summary:
            summary = ["Je manque de contexte. Peux-tu préciser ?"]
            confidence = 0.1
        answer = self._compose_answer(summary, confidence)
        source_list = self._format_sources(sources)[:3]
        self._update_memory(prompt, answer)
        self._log_interaction(prompt, answer, source_list, used_docs)
        return {
            "answer": answer,
            "sources": source_list,
            "confidence": confidence,
        }

    def _web_enrich(self, prompt: str, limit: int) -> List[IndexedDocument]:
        results = crawl.google_search(prompt, limit=limit)
        if not results:
            results = crawl.ddg_search(prompt, limit=limit)
        documents: List[IndexedDocument] = []
        for title, url in results:
            html_text = crawl.fetch_url(url)
            if not html_text:
                continue
            clean = crawl.clean_html(html_text)
            if not clean:
                continue
            cache_path = crawl.cache_filename(self.pages_dir, url)
            atomic_write_text(cache_path, clean)
            doc = self.index.add_document(title=title, url=url, text=clean)
            documents.append(doc)
        return documents

    def _summarise(self, texts: List[str]) -> List[str]:
        sentences: List[str] = []
        for text in texts:
            sentences.extend(algos.sentence_split(text)[:10])
        ranked = algos.textrank(sentences, top_n=4)
        return ranked

    def _compose_answer(self, sentences: List[str], confidence: float) -> str:
        intro = "Dexter en ligne." if confidence >= 0.5 else "Dexter hésite."
        body = " ".join(sentence.strip() for sentence in sentences)
        footer = f"Confiance: {confidence:.2f}."
        return f"{intro} {body} {footer}".strip()

    def _format_sources(self, sources: List[Tuple[str, float]]) -> List[Dict[str, str]]:
        formatted = []
        for url, score in heuristics.diversify_sources(sources):
            label = url.split("//")[-1] if "//" in url else url[:60]
            formatted.append({"label": label, "url": url, "score": f"{score:.2f}"})
        return formatted

    def _update_memory(self, prompt: str, answer: str) -> None:
        lowered = prompt.lower()
        if "souviens" in lowered or "remember" in lowered:
            key = f"note_{timestamp()}"
            self.memory.add_note(key, prompt)
        self.memory.set("last_answer", answer)

    def _log_interaction(
        self,
        prompt: str,
        answer: str,
        sources: List[Dict[str, str]],
        used_docs: List[str],
    ) -> None:
        log_path = self.logs_dir / f"session-{self.session_id[:8]}.jsonl"
        record = {
            "ts": timestamp(),
            "user": prompt,
            "answer": answer,
            "sources": sources,
            "used_docs": used_docs,
        }
        append_jsonl(log_path, record)
