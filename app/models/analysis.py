from pydantic import BaseModel


class RootCauseAnalysis(BaseModel):
    summary: str
    likely_root_cause: str
    contributing_factors: list[str]
    recommended_action: str
