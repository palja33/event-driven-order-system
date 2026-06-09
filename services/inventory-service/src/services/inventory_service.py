import logging

from src.db.repository import InventoryRepository
from src.events.publisher import KafkaPublisher
from src.events.schemas import InventoryReservedEvent, OrderCreatedEvent

logger = logging.getLogger(__name__)


class InventoryService:
    """Biznis logika zadužena za orkestraciju rezervacije zaliha prilikom kreiranja porudžbina."""

    def __init__(
        self, repo: InventoryRepository, publisher: KafkaPublisher
    ) -> None:
        """Inicijalizuje servis prosleđivanjem interfejsa za bazu podataka i Kafka izdavača."""
        self.repo = repo
        self.publisher = publisher

    async def process_order(self, event: OrderCreatedEvent) -> bool:
        """Pokušava rezervaciju robe, evidentira pokušaj i prijavljuje ishod na Kafka topik."""
        logger.info(f"Obrada porudžbine [{event.order_id}]...")

        await self.repo.add_order_log(
            order_id=event.order_id,
            item_id=event.item_id,
            quantity=event.quantity,
            status="CREATED",
        )

        status = await self.repo.reserve_stock(
            event.order_id, event.item_id, event.quantity
        )

        await self.publisher.publish(
            topic="inventory_events",
            key=event.order_id,
            event=InventoryReservedEvent(
                order_id=event.order_id, status=status
            ),
        )

        logger.info(
            f"Porudžbina {event.order_id} obrađena sa statusom: {status}"
        )
        return status == "RESERVED"