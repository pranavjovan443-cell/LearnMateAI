import hashlib
import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple
import httpx
import numpy as np

from app.core.config import settings

EMBED_DIM = 192
STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "are", "was", "were",
    "have", "has", "had", "not", "but", "what", "when", "where", "which", "who",
    "how", "why", "into", "about", "your", "their", "there", "been", "being",
    "will", "would", "could", "should", "can", "may", "might", "than", "then",
}


def _tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9_+#]+", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


def _local_dense_embedding(text: str, dim: int = EMBED_DIM) -> List[float]:
    """Deterministic L2-normalized feature-hashed dense vector (words + bigrams + char 3-grams)."""
    vec = np.zeros(dim, dtype=np.float32)
    tokens = _tokenize(text)
    if not tokens:
        return vec.tolist()

    def _add_feature(feat: str, weight: float) -> None:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest, "little")
        idx = val % dim
        sign = 1.0 if ((val >> 32) & 1) == 0 else -1.0
        vec[idx] += sign * weight

    for t in tokens:
        _add_feature(f"w:{t}", 1.5)
        if len(t) >= 4:
            for i in range(len(t) - 2):
                _add_feature(f"c:{t[i:i+3]}", 0.35)

    for i in range(len(tokens) - 1):
        _add_feature(f"b:{tokens[i]}_{tokens[i+1]}", 1.1)

    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec /= norm
    return [round(float(x), 5) for x in vec]


def embed_text(text: str) -> List[float]:
    """Uses OpenAI embeddings when OPENAI_API_KEY is configured, else local dense hashing vector."""
    if settings.OPENAI_API_KEY and len(settings.OPENAI_API_KEY.strip()) > 10:
        try:
            with httpx.Client(timeout=8.0) as client:
                resp = client.post(
                    "https://api.openai.com/v1/embeddings",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    json={"model": "text-embedding-3-small", "input": text[:6000]},
                )
                if resp.status_code == 200:
                    return resp.json()["data"][0]["embedding"]
        except Exception:
            pass
    return _local_dense_embedding(text)


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    va = np.asarray(a, dtype=np.float32)
    vb = np.asarray(b, dtype=np.float32)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    return float(np.dot(va, vb) / denom)


def rank_chunks_semantically(
    query: str,
    chunks: List[Dict[str, Any]],
    top_k: int = 4,
    min_score: float = 0.04,
    allow_fallback: bool = True,
) -> List[Dict[str, Any]]:
    """Ranks persisted DocumentChunk dicts using hybrid cosine similarity + lexical overlap."""
    if not chunks:
        return []
    q_vec = embed_text(query)
    q_tokens = set(_tokenize(query))

    scored: List[Tuple[float, Dict[str, Any]]] = []
    for ch in chunks:
        text = ch.get("text", "")
        emb = ch.get("embedding_json")
        if not emb or len(emb) != len(q_vec):
            emb = _local_dense_embedding(text, dim=len(q_vec))
        vec_sim = cosine_similarity(q_vec, emb)

        ch_tokens = set(_tokenize(text))
        lex_sim = (len(q_tokens & ch_tokens) / max(1, math.sqrt(len(q_tokens) * max(1, len(ch_tokens))))) if q_tokens else 0.0
        hybrid = 0.65 * max(0.0, vec_sim) + 0.35 * lex_sim

        enriched = dict(ch)
        enriched["score"] = round(float(hybrid), 4)
        scored.append((hybrid, enriched))

    scored.sort(key=lambda item: item[0], reverse=True)
    selected = [item[1] for item in scored[:top_k] if item[0] >= min_score]
    if selected:
        return selected
    return [item[1] for item in scored[: min(2, top_k)]] if allow_fallback else []
