import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.config.database import Base
from app.enums.scenario_enums import ScenarioCategory, ScenarioSeverity

EMBEDDING_DIMENSIONS = 1536


class ScenarioORM(Base):
    __tablename__ = "scenarios"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    description: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[str] = mapped_column(String, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(EMBEDDING_DIMENSIONS), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class ScenarioCreate(BaseModel):
    description: str = Field(min_length=1)
    category: ScenarioCategory
    severity: ScenarioSeverity


class ScenarioRead(BaseModel):
    id: uuid.UUID
    description: str
    category: ScenarioCategory
    severity: ScenarioSeverity
    created_at: datetime

    model_config = {"from_attributes": True}
