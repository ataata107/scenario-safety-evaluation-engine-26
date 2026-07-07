from app.models.analysis import RootCauseAnalysis
from app.models.scenario import ScenarioRead
from app.services.llm_client import RootCauseAnalysisClient


class RootCauseAnalysisService:
    def __init__(self, client: RootCauseAnalysisClient) -> None:
        self._client = client

    def analyze_cluster(self, scenarios: list[ScenarioRead]) -> RootCauseAnalysis:
        return self._client.analyze([scenario.description for scenario in scenarios])
