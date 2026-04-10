from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://soundsright:soundsright@localhost:5434/soundsright"
    redis_url: str = "redis://localhost:6379/1"
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    cost_ceiling_usd: float = 50.0
    token_expiry_days: int = 30
    embedding_model: str = "text-embedding-3-small"
    generation_model: str = "claude-sonnet-4-20250514"
    judge_model: str = "claude-sonnet-4-20250514"
    analysis_model: str = "claude-sonnet-4-20250514"

    model_config = {"env_prefix": "SOUNDSRIGHT_", "env_file": ".env"}


settings = Settings()
