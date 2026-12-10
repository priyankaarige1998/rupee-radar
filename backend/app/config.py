from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "RupeeRadar"
    app_env: str = "development"
    cors_origins: list[str] = ["http://localhost:5173"]

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    groq_enabled: bool = False

    max_upload_bytes: int = 10 * 1024 * 1024
    supported_extensions: list[str] = [".csv", ".xlsx", ".pdf"]
    local_data_dir: Path = Path("./data")


settings = Settings()
