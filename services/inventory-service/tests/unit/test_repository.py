import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.repository import InventoryRepository


@pytest.mark.asyncio
async def test_reserve_stock_integration_success(db_session: AsyncSession):
    """Integracioni test: Provera transakcije nad bazom kada ima zaliha."""
    repo = InventoryRepository(db_session)

    await repo.create_item("LAPTOP-X", quantity=10)
    await repo.add_order_log("ORDER-001", "LAPTOP-X", quantity=3)
    await db_session.commit()

    status = await repo.reserve_stock("ORDER-001", "LAPTOP-X", quantity=3)
    await db_session.commit()

    assert status == "RESERVED"

    item = await repo.get_item("LAPTOP-X")
    assert item.quantity == 7


@pytest.mark.asyncio
async def test_reserve_stock_integration_insufficient_stock(db_session: AsyncSession):
    """Integracioni test: Pokušaj skidanja više zaliha nego što ima na stanju."""
    repo = InventoryRepository(db_session)

    await repo.create_item("MOUSE-Y", quantity=2)
    await repo.add_order_log("ORDER-002", "MOUSE-Y", quantity=5)
    await db_session.commit()

    status = await repo.reserve_stock("ORDER-002", "MOUSE-Y", quantity=5)
    await db_session.commit()

    assert status == "FAILED"

    item = await repo.get_item("MOUSE-Y")
    assert item.quantity == 2