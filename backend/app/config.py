from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3307
    DB_USER: str = "root"
    DB_PASSWORD: str
    DB_NAME: str = "ecommerce"
    XAI_API_KEY: str = ""
    XAI_MODEL: str = "grok-4.7"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()