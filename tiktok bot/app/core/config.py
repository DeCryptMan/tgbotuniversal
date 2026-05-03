from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional, List

class Settings(BaseSettings):
    # Telegram
    bot_token: str
    
    # Redis
    redis_url: str = "redis://redis:6379/0"
    
    # Bot Settings
    log_level: str = "INFO"
    rate_limit: float = 1.0
    
    # Telemetry
    telemetry_host: str = "0.0.0.0"
    telemetry_port: int = 8080
    
    # Proxies (Comma separated string or list)
    proxies: Optional[List[str]] = None
    
    # API Settings
    tikwm_api_url: str = "https://www.tikwm.com/api/"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
