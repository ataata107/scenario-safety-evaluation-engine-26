import hashlib
import re
from typing import Protocol

import numpy as np

from app.models.scenario import EMBEDDING_DIMENSIONS

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


class EmbeddingClient(Protocol):
    def embed(self, text: str) -> list[float]: ...


class LocalHashingEmbeddingClient:
    """Deterministic, offline embedding client using the hashing trick.

    Maps each token to a pseudo-random dimension/sign via SHA-256 and sums the
    resulting vectors, so semantically overlapping text (shared words) lands
    close together in cosine space without calling out to a hosted model.
    Swappable behind `EmbeddingClient` for a hosted embedding API in production.
    """

    def __init__(self, dimensions: int = EMBEDDING_DIMENSIONS) -> None:
        self._dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        vector = np.zeros(self._dimensions, dtype=np.float64)
        for token in _TOKEN_PATTERN.findall(text.lower()):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:8], "big") % self._dimensions
            sign = 1.0 if digest[8] % 2 == 0 else -1.0
            vector[index] += sign

        norm = np.linalg.norm(vector)
        if norm == 0.0:
            return vector.tolist()
        return (vector / norm).tolist()
