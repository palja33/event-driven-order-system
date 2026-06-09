import asyncio
import json
import logging
from typing import Any, Dict

from confluent_kafka import Consumer, KafkaError
from pydantic import ValidationError
from src.core.config import settings
from src.db.database import AsyncSessionLocal
from src.db.repository import InventoryRepository
from src.events.publisher import kafka_publisher
from src.events.schemas import OrderCreatedEvent
from src.services.inventory_service import InventoryService

logger = logging.getLogger(__name__)


class KafkaInventoryConsumer:
    """Consumer klasa koja prati događaje kreiranja porudžbina iz Kafke i obnavlja zalihe."""

    def __init__(self) -> None:
        """Inicijalizuje konfiguraciju consumera i postavlja inicijalna stanja asinkronih zadataka."""
        self.conf: Dict[str, Any] = {
            "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
            "group.id": settings.KAFKA_CONSUMER_GROUP,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
        self.consumer: Consumer | None = None
        self._running: bool = False
        self._consume_task: asyncio.Task[None] | None = None

    def start(self) -> None:
        """Pretplaćuje se na Order topic i pokreće asinkronu petlju za konzumiranje poruka."""
        self.consumer = Consumer(self.conf)
        self.consumer.subscribe([settings.KAFKA_ORDER_TOPIC])
        self._running = True
        self._consume_task = asyncio.create_task(self._consume_loop())
        logger.info("Kafka consumer startovan.")

    async def _consume_loop(self) -> None:
        """Beskonačna petlja koja preuzima, validira i parsira poruke sa Kafka topika."""
        while self._running:
            if not self.consumer:
                break
            msg = self.consumer.poll(0)

            if msg is None:
                await asyncio.sleep(0.1)
                continue

            if msg.error():
                if msg.error().code() != KafkaError._PARTITION_EOF:
                    logger.error(f"Kafka greška: {msg.error()}")
                continue

            try:
                payload = json.loads(msg.value().decode("utf-8"))
                event = OrderCreatedEvent(**payload)

                async with AsyncSessionLocal() as session:
                    repo = InventoryRepository(session)
                    service = InventoryService(repo, kafka_publisher)

                    try:
                        await service.process_order(event)
                        await session.commit()
                        self.consumer.commit(message=msg)
                    except Exception as e:
                        await session.rollback()
                        logger.error(f"Greška u transakciji: {e}")

            except ValidationError as e:
                logger.error(f"Nevalidan event format: {e}")
            except Exception as e:
                logger.error(f"Neočekivana greška pri obradi: {e}")

    def stop(self) -> None:
        """Zaustavlja petlju konzumiranja, prekidajući zadatak i zatvarajući Kafka klijent."""
        self._running = False
        if self._consume_task:
            self._consume_task.cancel()
        if self.consumer:
            self.consumer.close()


kafka_consumer = KafkaInventoryConsumer()