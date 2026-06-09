import asyncio
import logging
from typing import Any, Dict

from confluent_kafka import Producer
from confluent_kafka.admin import AdminClient, NewTopic
from src.core.config import settings
from src.events.schemas import OrderCreatedEvent

logger = logging.getLogger(__name__)


class KafkaPublisher:
    """Klasa zadužena za kreiranje topika i asinkrono izdavanje (publishing) događaja na Kafku."""

    def __init__(self) -> None:
        """Inicijalizuje publisher komponente na None pre startovanja aplikacije."""
        self.producer: Producer | None = None
        self._poll_task: asyncio.Task[None] | None = None
        self._admin: AdminClient | None = None

    @property
    def admin(self) -> AdminClient:
        """Lenjo inicijalizuje i vraća instancu Kafka AdminClient-a."""
        if self._admin is None:
            self._admin = AdminClient(
                {"bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS}
            )
        return self._admin

    def ensure_topic(self, topic_name: str, num_partitions: int = 1) -> None:
        """Proverava postojanje Kafka topika i kreira ga ukoliko ne postoji."""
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
        """Pokreće Confluent Kafka Producer i otvara pozadinski poll zadatak."""
        conf: Dict[str, Any] = {
            "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
            "client.id": "order-service-publisher",
            "acks": "all",
        }
        self.producer = Producer(conf)
        self._poll_task = asyncio.create_task(self._loop_poll())
        logger.info("Confluent Kafka producer startovan.")

    async def _loop_poll(self) -> None:
        """Pozadinska petlja koja periodično oslobađa interne Kafka callback događaje."""
        while self.producer:
            self.producer.poll(0)
            await asyncio.sleep(0.01)

    async def publish_order_created(self, event: OrderCreatedEvent) -> None:
        """Asinkrono šalje događaj o kreiranoj narudžbini na odgovarajući Kafka topik."""
        if not self.producer:
            raise RuntimeError("Kafka producer nije inicijalizovan.")

        payload = event.model_dump_json()
        loop = asyncio.get_running_loop()
        future: asyncio.Future[Any] = loop.create_future()

        def delivery_report(err: Any, msg: Any) -> None:
            if err is not None:
                logger.error(f"Dostava poruke neuspešna: {err}")
                loop.call_soon_threadsafe(
                    future.set_exception, Exception(err)
                )
            else:
                logger.info(
                    f"Poruka uspešno isporučena na topik [{msg.topic()}] (partition: {msg.partition()})"
                )
                loop.call_soon_threadsafe(future.set_result, msg)

        self.producer.produce(
            topic=settings.KAFKA_ORDER_TOPIC,
            key=event.order_id,
            value=payload,
            callback=delivery_report,
        )
        await future

    def stop(self) -> None:
        """Zaustavlja poll petlju i bezbedno prazni preostale poruke iz bafera pre gašenja."""
        if self._poll_task:
            self._poll_task.cancel()
        if self.producer:
            logger.info("Flushing preostalih Kafka poruka pri gašenju...")
            self.producer.flush(timeout=3.0)
            self.producer = None


kafka_publisher = KafkaPublisher()