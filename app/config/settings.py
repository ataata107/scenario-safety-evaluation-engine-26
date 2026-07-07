from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Scenario Safety Evaluation Engine"
    environment: str = "development"

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/scenario_safety"

    anthropic_api_key: str | None = None
    embedding_model: str = "text-embedding-3-small"
    llm_model: str = "claude-sonnet-5"

    edge_case_similarity_threshold: float = 0.85


@lru_cache
def get_settings() -> Settings:
    return Settings()
