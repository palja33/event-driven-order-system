from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Konfiguraciona klasa za upravljanje varijablama okruženja aplikacije."""

    PROJECT_NAME: str = "Order API"
    DATABASE_URL: str = "sqlite+aiosqlite:///./orders.db"
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_ORDER_TOPIC: str = "order_events"
    KAFKA_INVENTORY_TOPIC: str = "inventory_events"

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


settings = Settings()