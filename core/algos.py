"""Lightweight NLP algorithms implemented with the Python standard library."""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from typing import Dict, Iterable, List, Sequence, Tuple

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "has",
    "he",
    "in",
    "is",
    "it",
    "its",
    "of",
    "on",
    "that",
    "the",
    "to",
    "was",
    "were",
    "will",
    "with",
}
TOKEN_RE = re.compile(r"[\w']+")
SENTENCE_RE = re.compile(r"[^.!?]+[.!?]?")


def tokenize(text: str) -> List[str]:
    tokens = [t.lower() for t in TOKEN_RE.findall(text)]
    return [t for t in tokens if t not in STOPWORDS]


def sentence_split(text: str) -> List[str]:
    sentences = [s.strip() for s in SENTENCE_RE.findall(text)]
    return [s for s in sentences if s]


def term_frequency(tokens: Sequence[str]) -> Dict[str, float]:
    counts = Counter(tokens)
    total = float(sum(counts.values())) or 1.0
    return {token: count / total for token, count in counts.items()}


def raw_term_counts(tokens: Sequence[str]) -> Dict[str, int]:
    return dict(Counter(tokens))


def inverse_document_frequency(documents: Iterable[Sequence[str]]) -> Dict[str, float]:
    doc_count = 0
    df = Counter()
    for doc in documents:
        doc_count += 1
        df.update(set(doc))
    return {
        term: math.log((1 + doc_count) / (1 + freq)) + 1
        for term, freq in df.items()
    }


def tf_idf_vector(tf: Dict[str, float], idf: Dict[str, float]) -> Dict[str, float]:
    return {term: tf_val * idf.get(term, 0.0) for term, tf_val in tf.items()}


def cosine_similarity(vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
    if not vec_a or not vec_b:
        return 0.0
    common = set(vec_a) & set(vec_b)
    numerator = sum(vec_a[t] * vec_b[t] for t in common)
    denom_a = math.sqrt(sum(v * v for v in vec_a.values()))
    denom_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if denom_a == 0 or denom_b == 0:
        return 0.0
    return numerator / (denom_a * denom_b)


def bm25_scores(
    query_tokens: Sequence[str],
    documents: Sequence[Tuple[str, Dict[str, int], int]],
    idf: Dict[str, float],
    k1: float = 1.5,
    b: float = 0.75,
) -> Dict[str, float]:
    avg_len = (
        sum(doc_len for _, _, doc_len in documents) / len(documents)
        if documents
        else 1.0
    )
    query_terms = Counter(query_tokens)
    scores: Dict[str, float] = {}
    for doc_id, tf_counts, doc_len in documents:
        score = 0.0
        for term, q_freq in query_terms.items():
            if term not in tf_counts:
                continue
            idf_val = idf.get(term, 0.0)
            freq = tf_counts[term]
            denom = freq + k1 * (1 - b + b * doc_len / avg_len)
            score += idf_val * freq * (k1 + 1) / denom * q_freq
        scores[doc_id] = score
    return scores


def textrank(sentences: Sequence[str], top_n: int = 3, min_similarity: float = 0.1) -> List[str]:
    if not sentences:
        return []
    tokenized = [tokenize(sentence) for sentence in sentences]
    tf_vectors = [term_frequency(tokens) for tokens in tokenized]
    graph = defaultdict(dict)
    for i in range(len(sentences)):
        for j in range(i + 1, len(sentences)):
            sim = cosine_similarity(tf_vectors[i], tf_vectors[j])
            if sim < min_similarity:
                continue
            graph[i][j] = sim
            graph[j][i] = sim
    scores = [1.0 for _ in sentences]
    if graph:
        damping = 0.85
        for _ in range(40):
            new_scores = [1 - damping for _ in sentences]
            for idx, neighbors in graph.items():
                total = sum(neighbors.values()) or 1.0
                contrib = sum(scores[nbr] * weight / total for nbr, weight in neighbors.items())
                new_scores[idx] += damping * contrib
            scores = new_scores
    ranked = sorted(enumerate(scores), key=lambda item: item[1], reverse=True)
    top_indices = sorted(idx for idx, _ in ranked[:top_n])
    return [sentences[idx] for idx in top_indices]
