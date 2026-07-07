from pydantic import BaseModel

from app.models.scenario import ScenarioRead


class ScenarioCluster(BaseModel):
    scenarios: list[ScenarioRead]
