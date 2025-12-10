from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    BOT_TOKEN: str

    class Config:
        env_file = ".env"

config = Settings()

MAX_EMAILS_PER_REQUEST = 1000  # Максимальное количество email за один запрос
VALIDATION_TIMEOUT = 30  # Таймаут на проверку в секундах