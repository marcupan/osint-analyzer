from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    openai_api_key: str = ""
    chroma_persist_dir: str = "./.chroma"
    spacy_model: str = "en_core_web_sm"

    # Chunking parameters for ingested documents
    chunk_size: int = 1000
    chunk_overlap: int = 200

    log_level: str = "INFO"


settings = Settings()
