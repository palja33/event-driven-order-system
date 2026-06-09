import asyncio
import logging
from typing import Any, Dict

from confluent_kafka import Producer
from confluent_kafka.admin import AdminClient, NewTopic
from pydantic import BaseModel
from src.core.config import settings

logger = logging.getLogger(__name__)


class KafkaPublisher:
    """Izdavač poruka koji osigurava asinkrono slanje događaja na Kafka topike."""

    def __init__(self, bootstrap_servers: str | None = None) -> None:
        """Podešava osnovne konfiguracije i inicijalizuje Kafka administrativni klijent."""
        self.conf: Dict[str, Any] = {"bootstrap.servers": bootstrap_servers}
        self.producer: Producer | None = None
        self._poll_task: asyncio.Task[None] | None = None
        self.admin = AdminClient(self.conf)

    def ensure_topic(self, topic_name: str, num_partitions: int = 1) -> None:
        """Verifikuje da traženi topik postoji i kreira ga ukoliko nije prisutan u klasteru."""
        metadata = self.admin.list_topics(timeout=10)
        if topic_name not in metadata.topics:
            logger.info(f"Kreiram topic: {topic_name}")
            new_topic = NewTopic(
                topic_name,
                num_partitions=num_partitions,
                replication_factor=1,
            )
            futures = self.admin.create_topics([new_topic])
            for topic, future in futures.items():
                future.result()
                logger.info(f"Topic {topic} je spreman.")

    def start(self) -> None:
        """Pokreće pozadinsku petlju (poll) i povezuje producentsku instancu sa Kafkom."""
        conf: Dict[str, Any] = {
            "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
            "client.id": "inventory-service-publisher",
            "acks": "all",
        }
        self.producer = Producer(conf)
        self._poll_task = asyncio.create_task(self._loop_poll())
        logger.info("Inventory Kafka Producer startovan.")

    async def _loop_poll(self) -> None:
        """Petlja koja osigurava ispravnu distribuciju internih callback funkcija producera."""
        while self.producer:
            self.producer.poll(0)
            await asyncio.sleep(0.01)

    async def publish(
        self, topic: str, key: str, event: BaseModel
    ) -> None:
        """Konvertuje Pydantic objekat u JSON i vrši asinkrono izdavanje na specifičan topik."""
        if not self.producer:
            raise RuntimeError("Kafka producer nije inicijalizovan.")

        payload = event.model_dump_json()
        loop = asyncio.get_running_loop()
        future: asyncio.Future[Any] = loop.create_future()

        def delivery_report(err: Any, msg: Any) -> None:
            if err is not None:
                loop.call_soon_threadsafe(
                    future.set_exception, Exception(err)
                )
            else:
                loop.call_soon_threadsafe(future.set_result, msg)

        self.producer.produce(
            topic=topic,
            key=key,
            value=payload,
            callback=delivery_report,
        )
        await future

    def stop(self) -> None:
        """Otkazuje poll proces i prazni neposlate baferovane poruke pre zatvaranja."""
        if self._poll_task:
            self._poll_task.cancel()
        if self.producer:
            self.producer.flush(timeout=3.0)
            self.producer = None


kafka_publisher = KafkaPublisher(
    bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS
)