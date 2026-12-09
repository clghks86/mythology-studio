"""Application configuration loaded from environment variables and .env."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the local MVP."""

    episodes_dir: Path = Field(default=Path("episodes"), validation_alias="EPISODES_DIR")
    ffmpeg_binary: str = Field(default="ffmpeg", validation_alias="FFMPEG_BINARY")
    ffprobe_binary: str = Field(default="ffprobe", validation_alias="FFPROBE_BINARY")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
