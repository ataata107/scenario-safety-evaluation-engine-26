import uuid

from app.models.scenario import ScenarioCreate, ScenarioRead
from app.repositories.scenario_repository import ScenarioRepository
from app.services.embedding_client import EmbeddingClient


class ScenarioService:
    def __init__(self, repository: ScenarioRepository, embedding_client: EmbeddingClient) -> None:
        self._repository = repository
        self._embedding_client = embedding_client

    def create_scenario(self, payload: ScenarioCreate) -> ScenarioRead:
        embedding = self._embedding_client.embed(payload.description)
        return self._repository.create(payload, embedding=embedding)

    def get_scenario(self, scenario_id: uuid.UUID) -> ScenarioRead | None:
        return self._repository.get(scenario_id)

    def list_scenarios(self) -> list[ScenarioRead]:
        return self._repository.list()
