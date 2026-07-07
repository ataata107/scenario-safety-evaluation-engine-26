import uuid

from app.models.scenario import ScenarioCreate, ScenarioRead
from app.repositories.scenario_repository import ScenarioRepository


class ScenarioService:
    def __init__(self, repository: ScenarioRepository) -> None:
        self._repository = repository

    def create_scenario(self, payload: ScenarioCreate) -> ScenarioRead:
        return self._repository.create(payload)

    def get_scenario(self, scenario_id: uuid.UUID) -> ScenarioRead | None:
        return self._repository.get(scenario_id)

    def list_scenarios(self) -> list[ScenarioRead]:
        return self._repository.list()
