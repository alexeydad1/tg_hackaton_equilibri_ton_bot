"""Application configuration with pydantic-settings"""
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Telegram
    bot_token: str = Field(..., description="Telegram bot token from @BotFather")

    # OpenAI
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_base_url: str = Field(..., description="OpenAI Base URL")

    # TON API
    tonapi_key: str | None = Field(default=None, description="TonAPI key (optional for free tier)")

    # Database
    postgres_host: str = Field(default="localhost")
    postgres_port: int = Field(default=5432)
    postgres_db: str = Field(default="ton_rebalancer")
    postgres_user: str = Field(default="postgres")
    postgres_password: str = Field(..., description="PostgreSQL password")

    # Redis
    redis_host: str = Field(default="localhost")
    redis_port: int = Field(default=6379)

    # Application
    environment: str = Field(default="development")
    log_level: str = Field(default="INFO")
    monitor_check_interval_minutes: int = Field(default=10, description="Portfolio monitoring check interval in minutes")

    @property
    def database_url(self) -> str:
        """Construct async database URL"""
        return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    @property
    def redis_url(self) -> str:
        """Construct Redis URL"""
        return f"redis://{self.redis_host}:{self.redis_port}"


# Global settings instance
settings = Settings()
