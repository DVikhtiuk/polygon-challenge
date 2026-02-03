import logging
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parent.parent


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

    # FastAPI APP
    app_host: str
    app_port: int

    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Logging format",
    )

    @property
    def database_url(self) -> str:
        """
        Constructs the SQLAlchemy async database URL from settings.
        """
        return f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    model_config = SettingsConfigDict(env_file=str(ROOT_DIR / ".env"), extra="ignore")

    def setup_logging(self):
        """Setup logging configuration."""
        logging.basicConfig(
            level=getattr(logging, self.log_level.upper()),
            format=self.log_format,
        )


def get_settings() -> Settings:
    return Settings()


settings = get_settings()
