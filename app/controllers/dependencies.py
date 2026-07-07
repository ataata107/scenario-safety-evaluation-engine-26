from fastapi import Depends
from sqlalchemy.orm import Session

from app.config.database import get_db_session
from app.config.settings import Settings, get_settings
from app.repositories.scenario_repository import SqlAlchemyScenarioRepository
from app.services.clustering_service import ScenarioClusteringService
from app.services.embedding_client import LocalHashingEmbeddingClient
from app.services.llm_client import (
    AnthropicRootCauseAnalysisClient,
    HeuristicRootCauseAnalysisClient,
    RootCauseAnalysisClient,
)
from app.services.root_cause_service import RootCauseAnalysisService
from app.services.scenario_service import ScenarioService


def get_scenario_service(session: Session = Depends(get_db_session)) -> ScenarioService:
    return ScenarioService(SqlAlchemyScenarioRepository(session), LocalHashingEmbeddingClient())


def get_clustering_service(
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> ScenarioClusteringService:
    return ScenarioClusteringService(
        SqlAlchemyScenarioRepository(session), settings.edge_case_similarity_threshold
    )


def get_root_cause_analysis_service(
    settings: Settings = Depends(get_settings),
) -> RootCauseAnalysisService:
    client: RootCauseAnalysisClient
    if settings.anthropic_api_key:
        client = AnthropicRootCauseAnalysisClient(settings.anthropic_api_key, settings.llm_model)
    else:
        client = HeuristicRootCauseAnalysisClient()
    return RootCauseAnalysisService(client)
