import logging

from src.db.models import Order
from src.db.repository import OrderRepository
from src.events.publisher import KafkaPublisher
from src.events.schemas import OrderCreatedEvent

logger = logging.getLogger(__name__)


class OrderService:
    """Biznis logika aplikacije zadužena za upravljanje poslovnim procesima narudžbina."""

    def __init__(
        self, repo: OrderRepository, publisher: KafkaPublisher | None
    ) -> None:
        """Inicijalizuje servis sa potrebnim slojem skladišta i izdavačem događaja."""
        self.repo = repo
        self.publisher = publisher

    async def get_order_by_id(self, order_id: str) -> Order | None:
        """Poziva repozitorijum radi pronalaženja narudžbine pomoću ID-ja."""
        logger.debug(f"Dohvatanje narudžbine {order_id} iz baze.")
        return await self.repo.get_order_by_id(order_id)

    async def create_order(
        self, order_id: str, item_id: str, quantity: int
    ) -> str:
        """Kreira narudžbinu, pokreće transakciju, šalje Kafka događaj i ažurira status."""
        try:
            logger.debug(f"Pocetak transakcije za {order_id}")
            order = await self.repo.create_order(
                order_id=order_id, item_id=item_id, quantity=quantity
            )
            await self.repo.session.commit()

            logger.debug(
                f"Narudzbina {order_id} upisana u bazu, saljem event."
            )
            event = OrderCreatedEvent(
                order_id=order.id,
                item_id=order.item_id,
                quantity=order.quantity,
            )

            if self.publisher:
                await self.publisher.publish_order_created(event)
            logger.debug(
                f"Narudzbina {order_id} upisana u kafku, menjam status."
            )

            await self.repo.mark_order_as_sent(order.id)
            await self.repo.session.commit()

            logger.info(f"Transakcija uspešno kompletirana za {order_id}")
            return str(order.id)

        except Exception as e:
            logger.warning(
                f"Rollback transakcije za {order_id} zbog: {str(e)}"
            )
            await self.repo.session.rollback()
            raise e

    async def update_order_status(self, order_id: str, status: str) -> None:
        """Menja status postojeće porudžbine na osnovu povratnih informacija."""
        logger.debug(
            f"Ažuriranje statusa za narudžbinu {order_id} na: {status}"
        )
        try:
            await self.repo.update_order_status(order_id, status)
        except Exception as e:
            logger.error(
                f"Neuspešno ažuriranje statusa za {order_id}: {str(e)}"
            )
            raise e