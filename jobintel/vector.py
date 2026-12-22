"""Deterministic, dependency-free baseline embeddings for the pilot.

This is intentionally a *baseline* vector space, not a claim of semantic SOTA:
- Latin words become lowercase tokens; CJK gets unigrams + bigrams + trigrams;
- feature hashing maps tokens to a fixed 128-d vector with signed collisions;
- L2 normalised, cosine similarity.

The point is to prove the OWL → data term → vector view contract and to have a
reproducible index with no API keys, no network and no hidden model changes.
In production the `embedding_model` / `dim` in the vector-space map can be
swapped for bge-m3 or another model while keeping doc_type + provenance.
"""
from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from typing import Iterable

DIM = 128
MODEL = "hash-cjk-char3-v1"
_LATIN = re.compile(r"[a-z][a-z0-9+#._-]*|\d+(?:\.\d+)?", re.I)
_CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")


def tokens(text: str) -> Counter:
    """Extract lowercase Latin terms + CJK uni/bi/trigrams with counts."""
    text = str(text or "").lower()
    bag: Counter = Counter()
    for token in _LATIN.findall(text):
        bag[token] += 2 if len(token) > 1 else 1
    for run in _CJK_RUN.findall(text):
        for ch in run:
            bag[ch] += 1
        for n in (2, 3):
            for i in range(max(0, len(run) - n + 1)):
                bag[run[i:i + n]] += 2 if n == 2 else 3
    return bag


def embed(text: str, dim: int = DIM) -> list[float]:
    """Stable signed feature-hashing into a unit vector."""
    vec = [0.0] * dim
    for tok, count in tokens(text).items():
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        hv = int.from_bytes(digest, "big")
        idx = hv % dim
        sign = 1.0 if (hv >> 8) & 1 else -1.0
        vec[idx] += sign * (1.0 + math.log1p(count))
    norm = math.sqrt(sum(x * x for x in vec))
    if norm:
        vec = [round(x / norm, 8) for x in vec]
    return vec


def cosine(a: Iterable[float], b: Iterable[float]) -> float:
    aa, bb = list(a), list(b)
    n = min(len(aa), len(bb))
    if n == 0:
        return 0.0
    return round(sum(aa[i] * bb[i] for i in range(n)), 6)


def top_terms(text: str, limit: int = 8) -> list[str]:
    """Human-readable top terms for debugging a query / doc view."""
    return [tok for tok, _ in tokens(text).most_common(limit)]
