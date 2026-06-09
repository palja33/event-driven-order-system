import logging
from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.database import AsyncSessionLocal
from src.db.repository import OrderRepository
from src.events.publisher import KafkaPublisher, kafka_publisher
from src.services.order_service import OrderService

logger = logging.getLogger(__name__)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Upravlja životnim ciklusom asinkrone sesije sa bazom podataka."""
    session = AsyncSessionLocal()
    logger.debug("Nova DB sesija otvorena")
    try:
        yield session
    finally:
        await session.close()
        logger.debug("DB sesija zatvorena")


async def get_order_repository(
    session: AsyncSession = Depends(get_db),
) -> OrderRepository:
    """Injektuje aktivnu sesiju baze podataka u OrderRepository."""
    return OrderRepository(session)


async def get_order_service(
    repo: OrderRepository = Depends(get_order_repository),
) -> OrderService:
    """Injektuje repozitorijum i Kafka izdavača u OrderService."""
    return OrderService(repo=repo, publisher=kafka_publisher)