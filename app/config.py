from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    COLLECTION_NAME: str = "shadowmind_memory"
    APP_HOST: str = "127.0.0.1"
    APP_PORT: int = 8000
    
    # Using local FastEmbed names managed natively by qdrant-client
    DENSE_MODEL_NAME: str = "BAAI/bge-small-en-v1.5"
    SPARSE_MODEL_NAME: str = "prithivida/Splade_PP_en_v1"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("QDRANT_HOST", mode="before")
    @classmethod
    def normalize_qdrant_host(cls, value: str) -> str:
        if isinstance(value, str):
            if value.startswith("https://"):
                return value[len("https://"):]
            if value.startswith("http://"):
                return value[len("http://"):]
        return value

settings = Settings()
