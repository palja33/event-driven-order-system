from contextlib import asynccontextmanager
import logging
from typing import AsyncGenerator

from fastapi import FastAPI
from src.api.routes import router
from src.core.config import settings
from src.events.consumer import kafka_consumer
from src.events.publisher import kafka_publisher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Kontekstni menadžer koji kontroliše podizanje i gašenje pratećih Kafka procesa uz FastAPI aplikaciju."""
    kafka_publisher.ensure_topic(settings.KAFKA_INVENTORY_TOPIC)
    kafka_consumer.start()
    kafka_publisher.start()
    yield
    kafka_consumer.stop()
    kafka_publisher.stop()


app = FastAPI(title="Inventory Processing Service", lifespan=lifespan)
app.include_router(router)