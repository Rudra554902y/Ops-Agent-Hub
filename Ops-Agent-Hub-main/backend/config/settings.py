import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
ENV_PATH = PROJECT_ROOT / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_PATH) if ENV_PATH.exists() else ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Groq Configurations (Primary)
    groq_api_key: str = Field(default="", validation_alias="GROQ_API_KEY")
    groq_model: str = Field(default="openai/gpt-oss-120b", validation_alias="GROQ_MODEL")
    groq_base_url: str = Field(default="https://api.groq.com/openai/v1", validation_alias="GROQ_BASE_URL")
    groq_vision_model: str = Field(default="llama-3.2-11b-vision-preview", validation_alias="GROQ_VISION_MODEL")

    # Grok (xAI) Configurations (Fallback)
    grok_api_key: str = Field(default="", validation_alias="GROK_API_KEY")
    grok_model: str = Field(default="grok-beta", validation_alias="GROK_MODEL")
    grok_base_url: str = Field(default="https://api.x.ai/v1", validation_alias="GROK_BASE_URL")
    
    # Gemini Configurations (Optional / Backward compatibility)
    gemini_api_key: str = Field(default="", validation_alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.0-flash", validation_alias="GEMINI_MODEL")

    @property
    def active_llm_api_key(self) -> str:
        return self.groq_api_key or self.grok_api_key

    @property
    def active_llm_model(self) -> str:
        if self.groq_api_key:
            return self.groq_model
        if self.grok_api_key:
            return self.grok_model
        return self.groq_model

    @property
    def active_llm_base_url(self) -> str:
        if self.groq_api_key:
            return self.groq_base_url
        if self.grok_api_key:
            return self.grok_base_url
        return self.groq_base_url

    # DB Configurations
    sqlite_db_path_raw: str = Field(default="ops_agent_hub.db", validation_alias="SQLITE_DB_PATH")
    chroma_persist_dir_raw: str = Field(default="chroma_db", validation_alias="CHROMA_PERSIST_DIR")

    @property
    def sqlite_db_path(self) -> str:
        if os.path.isabs(self.sqlite_db_path_raw):
            return self.sqlite_db_path_raw
        return str(PROJECT_ROOT / self.sqlite_db_path_raw)

    @property
    def chroma_persist_dir(self) -> str:
        if os.path.isabs(self.chroma_persist_dir_raw):
            return self.chroma_persist_dir_raw
        return str(PROJECT_ROOT / self.chroma_persist_dir_raw)

    # Slack Configuration
    slack_webhook_url: str = Field(default="", validation_alias="SLACK_WEBHOOK_URL")
    slack_enabled: bool = Field(default=True, validation_alias="SLACK_ENABLED")

    # Resend Configuration
    resend_api_key: str = Field(default="", validation_alias="RESEND_API_KEY")
    resend_from_email: str = Field(default="onboarding@resend.dev", validation_alias="RESEND_FROM_EMAIL")
    frontend_base_url: str = Field(default="http://localhost:3000", validation_alias="FRONTEND_BASE_URL")

    # Core System & Orchestration Configuration
    embedding_model: str = "all-MiniLM-L6-v2"
    vector_database: str = "ChromaDB"
    collection_name: str = "ops_agent_hub"
    top_k: int = 5
    similarity_threshold: float = 0.70
    resolution_threshold: float = 0.80
    max_retries: int = 2
    checkpoint_backend: str = "SQLite"

# Global settings instance
settings = Settings()
