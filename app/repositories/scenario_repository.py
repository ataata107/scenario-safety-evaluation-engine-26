from __future__ import annotations

import uuid
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.scenario import ScenarioCreate, ScenarioORM, ScenarioRead


class ScenarioRepository(Protocol):
    def create(
        self, scenario: ScenarioCreate, embedding: list[float] | None = None
    ) -> ScenarioRead: ...

    def get(self, scenario_id: uuid.UUID) -> ScenarioRead | None: ...

    def list(self) -> list[ScenarioRead]: ...

    def list_embeddings(self) -> list[tuple[uuid.UUID, list[float]]]: ...


class SqlAlchemyScenarioRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(
        self, scenario: ScenarioCreate, embedding: list[float] | None = None
    ) -> ScenarioRead:
        record = ScenarioORM(
            description=scenario.description,
            category=scenario.category.value,
            severity=scenario.severity.value,
            embedding=embedding,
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

    def list_embeddings(self) -> list[tuple[uuid.UUID, list[float]]]:
        records = self._session.scalars(
            select(ScenarioORM).where(ScenarioORM.embedding.is_not(None))
        ).all()
        return [(record.id, list(record.embedding)) for record in records]
