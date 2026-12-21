from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Tomato Live Backend"
    DATABASE_URL: str = "sqlite:///./tomato_live.db"
    SECRET_KEY: str = "dev-secret-key-change-in-production"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()