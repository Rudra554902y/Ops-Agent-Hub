import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Gemini Configurations
    gemini_api_key: str = Field(default="", validation_alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", validation_alias="GEMINI_MODEL")

    # DB Configurations
    sqlite_db_path: str = Field(default="ops_agent_hub.db", validation_alias="SQLITE_DB_PATH")
    chroma_persist_dir: str = Field(default="chroma_db", validation_alias="CHROMA_PERSIST_DIR")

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
