import uuid

from app.services.clustering_service import ScenarioClusteringService
from app.services.embedding_client import LocalHashingEmbeddingClient
from app.utils.vector_math import cosine_similarity


class InMemoryEmbeddingRepository:
    """Minimal fake exposing only what clustering needs: list_embeddings()."""

    def __init__(self, embeddings: dict[uuid.UUID, list[float]]) -> None:
        self._embeddings = embeddings

    def list_embeddings(self) -> list[tuple[uuid.UUID, list[float]]]:
        return list(self._embeddings.items())


def test_local_hashing_embedding_client_is_deterministic():
    client = LocalHashingEmbeddingClient(dimensions=64)

    first = client.embed("vehicle hesitated at unprotected left turn")
    second = client.embed("vehicle hesitated at unprotected left turn")

    assert first == second


def test_local_hashing_embedding_client_similar_text_scores_higher_than_unrelated_text():
    client = LocalHashingEmbeddingClient(dimensions=256)

    base = client.embed("vehicle hesitated at unprotected left turn near intersection")
    near_duplicate = client.embed(
        "vehicle hesitated at an unprotected left turn near the intersection"
    )
    unrelated = client.embed("perception dropout during heavy fog on the highway")

    assert cosine_similarity(base, near_duplicate) > cosine_similarity(base, unrelated)


def test_cluster_scenarios_groups_near_duplicates_and_separates_unrelated_reports():
    embedding_client = LocalHashingEmbeddingClient(dimensions=256)

    duplicate_a = uuid.uuid4()
    duplicate_b = uuid.uuid4()
    unrelated = uuid.uuid4()

    embeddings = {
        duplicate_a: embedding_client.embed("vehicle hesitated at unprotected left turn"),
        duplicate_b: embedding_client.embed("vehicle hesitated at an unprotected left turn"),
        unrelated: embedding_client.embed("perception dropout during heavy fog"),
    }
    repository = InMemoryEmbeddingRepository(embeddings)
    clustering_service = ScenarioClusteringService(repository, similarity_threshold=0.6)

    clusters = clustering_service.cluster_scenarios()

    cluster_sets = [set(cluster) for cluster in clusters]
    assert {duplicate_a, duplicate_b} in cluster_sets
    assert {unrelated} in cluster_sets
    assert len(clusters) == 2


def test_cluster_scenarios_returns_empty_list_when_no_embeddings_exist():
    repository = InMemoryEmbeddingRepository({})
    clustering_service = ScenarioClusteringService(repository, similarity_threshold=0.85)

    assert clustering_service.cluster_scenarios() == []
