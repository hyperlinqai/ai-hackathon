from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql://cooking:cooking@localhost:5432/cooking_todos"
    pydantic_ai_model: str | None = None
    openai_api_key: str | None = None


settings = Settings()
