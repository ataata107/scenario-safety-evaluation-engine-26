import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.controllers.dependencies import get_scenario_service
from app.main import app
from app.models.scenario import ScenarioCreate, ScenarioRead
from app.services.scenario_service import ScenarioService


class InMemoryScenarioRepository:
    """Fake repository used to exercise the API contract without a live database."""

    def __init__(self) -> None:
        self._scenarios: dict[uuid.UUID, ScenarioRead] = {}

    def create(self, scenario: ScenarioCreate) -> ScenarioRead:
        record = ScenarioRead(
            id=uuid.uuid4(),
            description=scenario.description,
            category=scenario.category,
            severity=scenario.severity,
            created_at=datetime.now(timezone.utc),
        )
        self._scenarios[record.id] = record
        return record

    def get(self, scenario_id: uuid.UUID) -> ScenarioRead | None:
        return self._scenarios.get(scenario_id)

    def list(self) -> list[ScenarioRead]:
        return list(self._scenarios.values())


@pytest.fixture
def client() -> TestClient:
    repository = InMemoryScenarioRepository()
    app.dependency_overrides[get_scenario_service] = lambda: ScenarioService(repository)
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_scenario_service, None)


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
