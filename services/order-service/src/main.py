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
    """Upravlja startup i shutdown procesima FastAPI aplikacije."""
    print(
        f"\n!!! PYDANTIC VIDI KAFKU KAO: {settings.KAFKA_BOOTSTRAP_SERVERS} !!!\n",
        flush=True,
    )
    kafka_publisher.ensure_topic(settings.KAFKA_ORDER_TOPIC)
    kafka_publisher.start()
    kafka_consumer.start()
    yield
    kafka_publisher.stop()
    kafka_consumer.stop()


app = FastAPI(title="Order Processing Service", lifespan=lifespan)

app.include_router(router)