
from numpy import number
from pydantic_settings import BaseSettings
from functools import lru_cache

import logging

class Settings (BaseSettings):
    """ Application Base Settings - loaded from .env using pydantic"""
    
    # Model
    open_ai_api_key: str | None = None
    open_ai_model: str = "gpt-4o-mini"
    ollama_model_name: str = "qwen2.5:latest"
    embedding_model: str = "all-MiniLM-L6-v2"
    
    # LangSmith
    langsmith_api_key: str | None
    langsmith_agent_id: str | None
    langsmith_agent_environment: str | None
    langsmith_tracing: str | None
    langsmith_endpoint: str | None
    
    # App
    profile: str = "dev"
    postgres_connection: str
    collection_name: str = "doc_index"
    log_level: str = "INFO"
    rate_limit: str = "20/minute"
    similarity_threshold: float = 0.51
    
    model_config = {"env_file": ".env", "extra": "ignore"}
    
    @property
    def is_production(self) -> bool:
        return self.profile.lower() == "prd"
    
    

@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    logging.basicConfig(level= settings.log_level, format='%(asctime)s - %(levelname)s - %(message)s')
    return settings