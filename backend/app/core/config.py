from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "docoment-agent"
    api_v1_prefix: str = ""
    cors_origins: str = "*"

    database_url: str = "sqlite:///./app.db"

    jwt_secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_access_token_minutes: int = 60 * 24 * 7

    encryption_key: str = "change-me-too"

    bootstrap_admin_username: str = "admin"
    bootstrap_admin_password: str = "admin"


settings = Settings()
