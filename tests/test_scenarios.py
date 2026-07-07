from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.controllers.dependencies import get_clustering_service, get_scenario_service
from app.main import app
from app.models.scenario import ScenarioCreate, ScenarioRead
from app.services.clustering_service import ScenarioClusteringService
from app.services.embedding_client import LocalHashingEmbeddingClient
from app.services.scenario_service import ScenarioService

SIMILARITY_THRESHOLD_FOR_TESTS = 0.6


class InMemoryScenarioRepository:
    """Fake repository used to exercise the API contract without a live database."""

    def __init__(self) -> None:
        self._scenarios: dict[uuid.UUID, ScenarioRead] = {}
        self._embeddings: dict[uuid.UUID, list[float]] = {}

    def create(
        self, scenario: ScenarioCreate, embedding: list[float] | None = None
    ) -> ScenarioRead:
        record = ScenarioRead(
            id=uuid.uuid4(),
            description=scenario.description,
            category=scenario.category,
            severity=scenario.severity,
            created_at=datetime.now(timezone.utc),
        )
        self._scenarios[record.id] = record
        if embedding is not None:
            self._embeddings[record.id] = embedding
        return record

    def get(self, scenario_id: uuid.UUID) -> ScenarioRead | None:
        return self._scenarios.get(scenario_id)

    def list(self) -> list[ScenarioRead]:
        return list(self._scenarios.values())

    def list_embeddings(self) -> list[tuple[uuid.UUID, list[float]]]:
        return list(self._embeddings.items())


@pytest.fixture
def client() -> TestClient:
    repository = InMemoryScenarioRepository()
    app.dependency_overrides[get_scenario_service] = lambda: ScenarioService(
        repository, LocalHashingEmbeddingClient()
    )
    app.dependency_overrides[get_clustering_service] = lambda: ScenarioClusteringService(
        repository, SIMILARITY_THRESHOLD_FOR_TESTS
    )
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_scenario_service, None)
        app.dependency_overrides.pop(get_clustering_service, None)


def test_create_scenario_returns_created_record(client: TestClient):
    response = client.post(
        "/scenarios",
        json={
            "description": "Vehicle hesitated at unprotected left turn",
            "category": "planner_deviation",
            "severity": "high",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["description"] == "Vehicle hesitated at unprotected left turn"
    assert body["category"] == "planner_deviation"
    assert body["severity"] == "high"
    assert "id" in body


def test_get_scenario_returns_previously_created_record(client: TestClient):
    created = client.post(
        "/scenarios",
        json={
            "description": "Unexpected disengagement near construction zone",
            "category": "disengagement",
            "severity": "critical",
        },
    ).json()

    response = client.get(f"/scenarios/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_scenario_returns_404(client: TestClient):
    response = client.get(f"/scenarios/{uuid.uuid4()}")

    assert response.status_code == 404


def test_list_scenarios_returns_all_created_records(client: TestClient):
    client.post(
        "/scenarios",
        json={
            "description": "Near miss with cyclist",
            "category": "near_miss",
            "severity": "medium",
        },
    )
    client.post(
        "/scenarios",
        json={
            "description": "Perception dropout in fog",
            "category": "perception_failure",
            "severity": "high",
        },
    )

    response = client.get("/scenarios")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_create_scenario_rejects_invalid_category(client: TestClient):
    response = client.post(
        "/scenarios",
        json={"description": "Bad payload", "category": "not_a_real_category", "severity": "high"},
    )

    assert response.status_code == 422


def test_list_scenario_clusters_groups_near_duplicate_reports(client: TestClient):
    client.post(
        "/scenarios",
        json={
            "description": "vehicle hesitated at unprotected left turn",
            "category": "planner_deviation",
            "severity": "high",
        },
    )
    client.post(
        "/scenarios",
        json={
            "description": "vehicle hesitated at an unprotected left turn",
            "category": "planner_deviation",
            "severity": "high",
        },
    )
    client.post(
        "/scenarios",
        json={
            "description": "perception dropout during heavy fog",
            "category": "perception_failure",
            "severity": "medium",
        },
    )

    response = client.get("/scenarios/clusters")

    assert response.status_code == 200
    clusters = response.json()
    cluster_sizes = sorted(len(cluster["scenarios"]) for cluster in clusters)
    assert cluster_sizes == [1, 2]


def test_list_scenario_cluster_analyses_returns_root_cause_per_cluster(client: TestClient):
    client.post(
        "/scenarios",
        json={
            "description": "vehicle hesitated at unprotected left turn",
            "category": "planner_deviation",
            "severity": "high",
        },
    )
    client.post(
        "/scenarios",
        json={
            "description": "vehicle hesitated at an unprotected left turn",
            "category": "planner_deviation",
            "severity": "high",
        },
    )
    client.post(
        "/scenarios",
        json={
            "description": "perception dropout during heavy fog",
            "category": "perception_failure",
            "severity": "medium",
        },
    )

    response = client.get("/scenarios/clusters/analysis")

    assert response.status_code == 200
    analyses = response.json()
    assert len(analyses) == 2
    for entry in analyses:
        assert set(entry["analysis"].keys()) == {
            "summary",
            "likely_root_cause",
            "contributing_factors",
            "recommended_action",
        }
