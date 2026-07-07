from pydantic import BaseModel

from app.models.analysis import RootCauseAnalysis
from app.models.scenario import ScenarioRead


class ScenarioCluster(BaseModel):
    scenarios: list[ScenarioRead]


class ScenarioClusterAnalysis(BaseModel):
    scenarios: list[ScenarioRead]
    analysis: RootCauseAnalysis
