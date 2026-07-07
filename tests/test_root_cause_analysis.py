from app.services.llm_client import HeuristicRootCauseAnalysisClient
from app.services.root_cause_service import RootCauseAnalysisService


def test_heuristic_client_identifies_shared_term_across_reports():
    client = HeuristicRootCauseAnalysisClient()

    analysis = client.analyze(
        [
            "vehicle hesitated at unprotected left turn",
            "vehicle hesitated at an unprotected left turn",
        ]
    )

    assert "hesitated" in analysis.contributing_factors
    assert "2 recurring report(s)" in analysis.summary
    assert "Escalate" in analysis.recommended_action


def test_heuristic_client_recommends_monitoring_for_a_single_report():
    client = HeuristicRootCauseAnalysisClient()

    analysis = client.analyze(["perception dropout during heavy fog"])

    assert "Monitor" in analysis.recommended_action


def test_heuristic_client_handles_no_shared_vocabulary():
    client = HeuristicRootCauseAnalysisClient()

    analysis = client.analyze(["", ""])

    assert analysis.contributing_factors == ["insufficient shared vocabulary to isolate a factor"]


def test_root_cause_analysis_service_delegates_descriptions_to_client():
    captured: list[list[str]] = []

    class RecordingClient:
        def analyze(self, scenario_descriptions):
            captured.append(scenario_descriptions)
            return HeuristicRootCauseAnalysisClient().analyze(scenario_descriptions)

    from app.models.scenario import ScenarioRead
    from datetime import datetime, timezone
    from app.enums.scenario_enums import ScenarioCategory, ScenarioSeverity
    import uuid

    scenario = ScenarioRead(
        id=uuid.uuid4(),
        description="vehicle hesitated at unprotected left turn",
        category=ScenarioCategory.PLANNER_DEVIATION,
        severity=ScenarioSeverity.HIGH,
        created_at=datetime.now(timezone.utc),
    )

    service = RootCauseAnalysisService(RecordingClient())
    service.analyze_cluster([scenario])

    assert captured == [["vehicle hesitated at unprotected left turn"]]
