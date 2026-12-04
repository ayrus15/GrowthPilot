from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    frontend_origin: str = "http://localhost:3000"
    max_crawl_bytes: int = 1_500_000
    request_timeout_seconds: int = 12
    max_redirects: int = 3
    max_visible_text_characters: int = 12_000
    audit_prompt_version: str = "seo-audit-v1"
    log_level: str = "INFO"
    database_url: str = "sqlite:///./growthpilot.db"
    redis_url: str = "redis://localhost:6379/0"
    allowed_cors_origins: str = "http://localhost:3000"
    auto_create_local_schema: bool = True
    run_audits_inline: bool = True
    max_audit_attempts: int = 3
    auth_secret: str = "development-only-change-me"
    access_token_hours: int = 12
    environment: str = "development"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
