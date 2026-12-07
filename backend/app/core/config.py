from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: Literal["development", "production"] = "development"
    app_name: str = "YourBrand API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = (
        "postgresql+psycopg://yourbrand@localhost:5432/yourbrand_dev"
    )
    test_database_url: str = "sqlite://"
    frontend_origin: str = "http://localhost:5173"
    media_dir: Path = Path(__file__).resolve().parents[2] / "uploads"
    secret_key: str = Field(
        default="local-development-only-change-me", min_length=32
    )
    access_token_expire_minutes: int = Field(default=60, gt=0)
    jwt_algorithm: Literal["HS256"] = "HS256"

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.app_env == "production":
            if (
                self.secret_key == "local-development-only-change-me"
                or "replace-with" in self.secret_key.lower()
            ):
                raise ValueError(
                    "SECRET_KEY must be replaced with a unique random value in production."
                )
            if not self.frontend_origin.startswith("https://"):
                raise ValueError(
                    "FRONTEND_ORIGIN must use HTTPS in production."
                )
        return self


settings = Settings()
