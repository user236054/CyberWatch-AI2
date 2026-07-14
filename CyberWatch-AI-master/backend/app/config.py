"""
Configuration centralisée de l'application.
Toutes les valeurs proviennent des variables d'environnement (.env).
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Base de données
    database_url: str = "sqlite+aiosqlite:///./cyberwatch.db"

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # Auth
    jwt_secret_key: str = "change_me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    # IA
    anthropic_api_key: str = ""
    ai_model: str = "claude-sonnet-4-6"

    # Collecte
    collect_interval_minutes: int = 15
    collect_max_concurrency: int = 10
    collect_user_agent: str = "CyberWatchAI-Bot/1.0"

    # Notifications
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    discord_webhook_url: str = ""
    slack_webhook_url: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    notify_email_to: str = ""

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_rate_limit_per_minute: int = 120

    # Divers
    environment: str = "development"
    log_level: str = "INFO"
    timezone: str = "Europe/Paris"


@lru_cache
def get_settings() -> Settings:
    return Settings()
