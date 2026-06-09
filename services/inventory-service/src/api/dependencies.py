import logging
from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.database import AsyncSessionLocal
from src.db.repository import InventoryRepository
from src.events.publisher import kafka_publisher
from src.services.inventory_service import InventoryService

logger = logging.getLogger(__name__)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Upravlja životnim ciklusom asinkrone sesije baze podataka za Inventory servis."""
    session = AsyncSessionLocal()
    logger.debug("Nova DB sesija otvorena (Inventory)")
    try:
        yield session
    finally:
        await session.close()
        logger.debug("DB sesija zatvorena (Inventory)")


async def get_inventory_repository(
    session: AsyncSession = Depends(get_db),
) -> InventoryRepository:
    """Injektuje aktivnu DB sesiju u Inventory repozitorijum."""
    return InventoryRepository(session)


async def get_inventory_service(
    repo: InventoryRepository = Depends(get_inventory_repository),
) -> InventoryService:
    """Injektuje repozitorijum i Kafka publisher-a u Inventory servis."""
    return InventoryService(repo=repo, publisher=kafka_publisher)