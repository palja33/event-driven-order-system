import asyncio
import json
import logging
from typing import Any, Dict

from confluent_kafka import Consumer
from pydantic import ValidationError
from src.core.config import settings
from src.db.database import AsyncSessionLocal
from src.db.repository import OrderRepository
from src.events.schemas import InventoryReservedEvent
from src.services.order_service import OrderService

logger = logging.getLogger(__name__)


class KafkaInventoryResponseConsumer:
    """Consumer klasa zadužena za slušanje i obradu odgovora sa Kafka inventory topika."""

    def __init__(self) -> None:
        """Inicijalizuje consumer i postavlja inicijalna stanja za asinkrone zadatke."""
        self.consumer: Consumer | None = None
        self._running: bool = False
        self._consume_task: asyncio.Task[None] | None = None

    def start(self) -> None:
        """Konfiguriše, pretplaćuje i pokreće asinkronu petlju za konzumiranje poruka."""
        conf: Dict[str, Any] = {
            "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
            "group.id": "order-service-inventory-group",
            "auto.offset.reset": "earliest",
            "enable.auto.commit": False,
        }
        self.consumer = Consumer(conf)
        self.consumer.subscribe([settings.KAFKA_INVENTORY_TOPIC])
        self._running = True
        self._consume_task = asyncio.create_task(self._consume_loop())
        logger.info("InventoryResponseConsumer startovan.")

    async def _consume_loop(self) -> None:
        """Unutrašnja beskonačna petlja koja preuzima poruke sa Kafke i vrši obradu."""
        while self._running:
            msg = self.consumer.poll(0)

            if msg is None:
                await asyncio.sleep(0.1)
                continue

            try:
                payload = json.loads(msg.value().decode("utf-8"))
                event = InventoryReservedEvent(**payload)

                async with AsyncSessionLocal() as session:
                    repo = OrderRepository(session)
                    service = OrderService(repo, publisher=None)

                    await service.update_order_status(
                        event.order_id, event.status
                    )
                    await session.commit()

                    self.consumer.commit(message=msg)
                    logger.info(
                        f"Porudžbina {event.order_id} uspešno ažurirana."
                    )

            except ValidationError as e:
                logger.error(f"Nevalidan event format: {e}")
            except Exception as e:
                logger.error(f"Greška pri ažuriranju statusa: {e}")

    def stop(self) -> None:
        """Prekida petlju konzumiranja, otkazuje zadatak i zatvara Kafka vezu."""
        self._running = False
        if self._consume_task:
            self._consume_task.cancel()
        if self.consumer:
            self.consumer.close()


kafka_consumer = KafkaInventoryResponseConsumer()