import pytest
from sqlalchemy import select

from src.db.repository import OrderRepository
from src.db.models import Order


@pytest.mark.asyncio
async def test_create_order_persists_to_database(db_session):
    """Proverava da li ORM uspešno mapira i čuva model u bazi."""
    repo = OrderRepository(db_session)

    order = await repo.create_order(order_id="123", item_id="item-A", quantity=5)

    assert order.id == "123"
    assert order.item_id == "item-A"

    stmt = select(Order).where(Order.id == "123")
    result = await db_session.execute(stmt)
    saved_order = result.scalar_one()

    assert saved_order is not None
    assert saved_order.quantity == 5


@pytest.mark.asyncio
async def test_mark_order_as_sent(db_session):
    """Proverava da li se status narudžbine uspešno menja."""
    repo = OrderRepository(db_session)
    await repo.create_order(order_id="999", item_id="item-B", quantity=1)

    await repo.mark_order_as_sent("999")

    stmt = select(Order).where(Order.id == "999")
    result = await db_session.execute(stmt)
    updated_order = result.scalar_one()

    assert updated_order.status == "SENT"


@pytest.mark.asyncio
async def test_get_order_by_id(db_session):
    """Testira uspešno dohvatanje postojeće porudžbine iz baze podataka putem njenog ID-ja."""
    repo = OrderRepository(db_session)
    await repo.create_order(order_id="555", item_id="item-X", quantity=10)
    await db_session.commit()

    order = await repo.get_order_by_id("555")
    assert order is not None
    assert order.id == "555"
    assert order.item_id == "item-X"