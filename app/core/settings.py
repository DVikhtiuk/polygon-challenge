from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """
    Loads application environment variables from a `.env` file.
    Includes DB credentials and logging configuration.
    """

    # DB
    db_name: str
    db_host: str
    db_port: int
    db_user: str
    db_password: str
    log_level: str = "INFO"

    # FastAPI APP
    app_host: str
    app_port: int

    # Auth
    secret_key: str
    refresh_token_secret_key: str
    refresh_token_expire_days: int = 15
    algorithm: str

    @property
    def database_url(self) -> str:
        """
        Constructs the SQLAlchemy async database URL from settings.
        """
        return f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    model_config = SettingsConfigDict(env_file=str(ROOT_DIR / ".env"), extra="ignore")


def get_settings() -> Settings:
    return Settings()


settings = get_settings()
