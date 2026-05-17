from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    env: str = "local"
    audit_dir: Path = Path(".audit")
    state_dir: Path = Path(".local_state")
    require_hitl_for_medium: bool = True
    retrieval_min_score: float = 0.65
    max_repair_attempts: int = 1
    max_financial_auto_approval: float = 100.0
    api_token: str | None = None
    tool_manifest_path: Path = Path("config/tool_manifest.yaml")
    azure_search_endpoint: str | None = None
    azure_search_index: str | None = None
    azure_openai_endpoint: str | None = None
    azure_openai_deployment_small: str | None = None
    azure_openai_deployment_strong: str | None = None

    model_config = SettingsConfigDict(env_prefix="IDR_", env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
