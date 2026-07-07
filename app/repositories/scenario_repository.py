import uuid
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.scenario import ScenarioCreate, ScenarioORM, ScenarioRead


class ScenarioRepository(Protocol):
    def create(self, scenario: ScenarioCreate) -> ScenarioRead: ...

    def get(self, scenario_id: uuid.UUID) -> ScenarioRead | None: ...

    def list(self) -> list[ScenarioRead]: ...


class SqlAlchemyScenarioRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, scenario: ScenarioCreate) -> ScenarioRead:
        record = ScenarioORM(
            description=scenario.description,
            category=scenario.category.value,
            severity=scenario.severity.value,
        )
        self._session.add(record)
        self._session.commit()
        self._session.refresh(record)
        return ScenarioRead.model_validate(record)

    def get(self, scenario_id: uuid.UUID) -> ScenarioRead | None:
        record = self._session.get(ScenarioORM, scenario_id)
        return ScenarioRead.model_validate(record) if record else None

    def list(self) -> list[ScenarioRead]:
        records = self._session.scalars(select(ScenarioORM)).all()
        return [ScenarioRead.model_validate(record) for record in records]
