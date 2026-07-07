from fastapi import Depends
from sqlalchemy.orm import Session

from app.config.database import get_db_session
from app.repositories.scenario_repository import SqlAlchemyScenarioRepository
from app.services.scenario_service import ScenarioService


def get_scenario_service(session: Session = Depends(get_db_session)) -> ScenarioService:
    return ScenarioService(SqlAlchemyScenarioRepository(session))
