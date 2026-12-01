from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "PVZ Load Monitoring API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "sqlite:///./pvz_dev.db"
    auto_create_tables: bool = False

    secret_key: str = "dev-secret-change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    bcrypt_rounds: int = 12

    timezone: str = "Europe/Moscow"
    csv_delimiter: str = ","
    peak_hours: str = "18,19,20"
    low_load_threshold: float = 0.3
    overload_threshold: float = 1.0

    geo_overlap_threshold: float = 0.3
    geo_cluster_k: int = 3

    integration_api_key: str = ""
    cors_origins: str = "*"
    log_level: str = "INFO"

    @property
    def peak_hour_list(self) -> list[int]:
        result: list[int] = []
        for chunk in self.peak_hours.split(","):
            chunk = chunk.strip()
            if not chunk:
                continue
            value = int(chunk)
            if 0 <= value <= 23:
                result.append(value)
        return sorted(set(result)) or [18, 19, 20]

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
