import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.controllers.dependencies import (
    get_clustering_service,
    get_root_cause_analysis_service,
    get_scenario_service,
)
from app.models.cluster import ScenarioCluster, ScenarioClusterAnalysis
from app.models.scenario import ScenarioCreate, ScenarioRead
from app.services.clustering_service import ScenarioClusteringService
from app.services.root_cause_service import RootCauseAnalysisService
from app.services.scenario_service import ScenarioService

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


@router.post("", response_model=ScenarioRead, status_code=status.HTTP_201_CREATED)
def create_scenario(
    payload: ScenarioCreate,
    service: ScenarioService = Depends(get_scenario_service),
) -> ScenarioRead:
    return service.create_scenario(payload)


@router.get("", response_model=list[ScenarioRead])
def list_scenarios(
    service: ScenarioService = Depends(get_scenario_service),
) -> list[ScenarioRead]:
    return service.list_scenarios()


@router.get("/clusters", response_model=list[ScenarioCluster])
def list_scenario_clusters(
    clustering_service: ScenarioClusteringService = Depends(get_clustering_service),
    service: ScenarioService = Depends(get_scenario_service),
) -> list[ScenarioCluster]:
    clusters = clustering_service.cluster_scenarios()
    scenarios_by_id = {scenario.id: scenario for scenario in service.list_scenarios()}
    return [
        ScenarioCluster(scenarios=[scenarios_by_id[scenario_id] for scenario_id in cluster])
        for cluster in clusters
    ]


@router.get("/clusters/analysis", response_model=list[ScenarioClusterAnalysis])
def list_scenario_cluster_analyses(
    clustering_service: ScenarioClusteringService = Depends(get_clustering_service),
    scenario_service: ScenarioService = Depends(get_scenario_service),
    root_cause_service: RootCauseAnalysisService = Depends(get_root_cause_analysis_service),
) -> list[ScenarioClusterAnalysis]:
    clusters = clustering_service.cluster_scenarios()
    scenarios_by_id = {scenario.id: scenario for scenario in scenario_service.list_scenarios()}
    analyses = []
    for cluster in clusters:
        cluster_scenarios = [scenarios_by_id[scenario_id] for scenario_id in cluster]
        analysis = root_cause_service.analyze_cluster(cluster_scenarios)
        analyses.append(ScenarioClusterAnalysis(scenarios=cluster_scenarios, analysis=analysis))
    return analyses


@router.get("/{scenario_id}", response_model=ScenarioRead)
def get_scenario(
    scenario_id: uuid.UUID,
    service: ScenarioService = Depends(get_scenario_service),
) -> ScenarioRead:
    scenario = service.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scenario not found")
    return scenario
