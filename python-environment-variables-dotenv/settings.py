from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=Path(__file__).with_name(".env"), extra="ignore")

    telegram_bot_token: SecretStr
    telegram_chat_id: int
    smtp_password: SecretStr
    timeout: int = 30
    debug: bool = False


settings = Settings()
print(settings.telegram_chat_id, settings.timeout, settings.debug)
print(settings.telegram_bot_token)  # **********
