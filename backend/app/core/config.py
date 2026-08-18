from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', case_sensitive=False, extra='ignore')
    app_name: str = "ChatPin"
    public_base_url: str = "https://chatpin.hoktaar.de"
    database_url: str = "sqlite:////tmp/chatpin-dev.db"
    twitch_client_id: str = ""
    twitch_client_secret: str = ""
    twitch_redirect_uri: str = "https://chatpin.hoktaar.de/api/auth/twitch/callback"
    eventsub_secret: str = "change-me-eventsub-secret"
    token_encryption_key: str = ""
    session_secret: str = "change-me-session-secret"
    dev_mock_twitch: bool = True
    cors_origins: str = "*"
    default_channel_login: str = "hoktaar"

settings = Settings()
