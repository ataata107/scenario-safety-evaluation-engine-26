import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.controllers.dependencies import get_scenario_service
from app.models.scenario import ScenarioCreate, ScenarioRead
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


@router.get("/{scenario_id}", response_model=ScenarioRead)
def get_scenario(
    scenario_id: uuid.UUID,
    service: ScenarioService = Depends(get_scenario_service),
) -> ScenarioRead:
    scenario = service.get_scenario(scenario_id)
    if scenario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scenario not found")
    return scenario
