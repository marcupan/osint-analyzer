from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    openai_api_key: str = ""
    chroma_persist_dir: str = "./.chroma"
    spacy_model: str = "en_core_web_sm"

    # Chunking parameters for ingested documents
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Comma-separated allowed CORS origins (frontend). Override in deploy, e.g.
    # CORS_ORIGINS="https://osint.example.com".
    cors_origins: str = "http://localhost:3000"

    log_level: str = "INFO"

    @property
    def cors_origins_list(self) -> list[str]:
        """CORS origins as a list, split from the comma-separated setting."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
