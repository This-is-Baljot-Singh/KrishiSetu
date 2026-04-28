"""
Configuration module for KrishiSetu.

Handles environment variables and application settings using Pydantic v2 for type-safe config.
"""

from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Uses Pydantic Settings for validation and type safety.
    All settings can be overridden via environment variables.
    """

    # Application Configuration
    app_name: str = Field(default="KrishiSetu", description="Application name")
    app_version: str = Field(default="0.1.0", description="Application version")
    debug: bool = Field(default=False, description="Debug mode flag")
    log_level: str = Field(default="INFO", description="Logging level")

    # GCP Configuration
    gcp_project_id: str = Field(
        ..., description="GCP Project ID", alias="GCP_PROJECT_ID"
    )
    gcp_region: str = Field(default="us-central1", description="GCP Region")

    # Firebase Configuration
    firebase_credentials_path: Optional[str] = Field(
        default=None, description="Path to Firebase credentials JSON file"
    )

    # API Configuration
    api_v1_prefix: str = Field(default="/api/v1", description="API v1 prefix")
    cors_origins: list[str] = Field(
        default=["*"], description="CORS allowed origins"
    )

    class Config:
        """Pydantic Settings configuration."""

        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Initialize settings as singleton
settings = Settings()  # type: ignore


def get_settings() -> Settings:
    """
    Get the application settings.

    Returns:
        Settings: The global settings instance.
    """
    return settings
