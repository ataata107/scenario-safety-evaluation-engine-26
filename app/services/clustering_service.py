import uuid

from app.repositories.scenario_repository import ScenarioRepository
from app.utils.vector_math import cosine_similarity


class _DisjointSet:
    def __init__(self, items: list[uuid.UUID]) -> None:
        self._parent = {item: item for item in items}

    def find(self, item: uuid.UUID) -> uuid.UUID:
        root = item
        while self._parent[root] != root:
            root = self._parent[root]
        while self._parent[item] != root:
            self._parent[item], item = root, self._parent[item]
        return root

    def union(self, a: uuid.UUID, b: uuid.UUID) -> None:
        root_a, root_b = self.find(a), self.find(b)
        if root_a != root_b:
            self._parent[root_a] = root_b


class ScenarioClusteringService:
    """Groups ingested scenarios into recurring edge-case clusters.

    Uses a similarity threshold rather than a fixed cluster count so new,
    previously-unseen edge cases naturally form their own singleton cluster
    instead of being forced into an existing bucket.
    """

    def __init__(self, repository: ScenarioRepository, similarity_threshold: float) -> None:
        self._repository = repository
        self._similarity_threshold = similarity_threshold

    def cluster_scenarios(self) -> list[list[uuid.UUID]]:
        embeddings = self._repository.list_embeddings()
        disjoint_set = _DisjointSet([scenario_id for scenario_id, _ in embeddings])

        for i in range(len(embeddings)):
            id_a, embedding_a = embeddings[i]
            for j in range(i + 1, len(embeddings)):
                id_b, embedding_b = embeddings[j]
                if cosine_similarity(embedding_a, embedding_b) >= self._similarity_threshold:
                    disjoint_set.union(id_a, id_b)

        clusters: dict[uuid.UUID, list[uuid.UUID]] = {}
        for scenario_id, _ in embeddings:
            root = disjoint_set.find(scenario_id)
            clusters.setdefault(root, []).append(scenario_id)

        return list(clusters.values())
