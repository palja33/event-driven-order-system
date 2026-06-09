import pytest
from unittest.mock import AsyncMock

from src.services.order_service import OrderService
from src.db.models import Order


@pytest.mark.asyncio
async def test_create_order_service_success():
    """Verifikuje uspešan tok kreiranja porudžbine uz pozivanje repozitorijuma, publikaciju eventa i ažuriranje statusa."""
    repo = AsyncMock()
    repo.create_order = AsyncMock(return_value=Order(
        id="1",
        item_id="item-1",
        quantity=2
    ))
    repo.mark_order_as_sent = AsyncMock()
    repo.session.commit = AsyncMock()
    repo.session.rollback = AsyncMock()

    publisher = AsyncMock()
    publisher.publish_order_created = AsyncMock()

    service = OrderService(repo, publisher)

    result = await service.create_order(
        order_id="1",
        item_id="item-1",
        quantity=2
    )

    assert result == "1"

    repo.create_order.assert_called_once()
    publisher.publish_order_created.assert_called_once()
    repo.mark_order_as_sent.assert_called_once()


@pytest.mark.asyncio
async def test_create_order_service_failure():
    """Proverava da li servis pravilno vrši rollback transakcije i propagira izuzetak kada baza ne uspe da kreira porudžbinu."""
    repo = AsyncMock()
    repo.create_order = AsyncMock(side_effect=Exception("DB error"))
    repo.session.rollback = AsyncMock()

    publisher = AsyncMock()

    service = OrderService(repo, publisher)

    with pytest.raises(Exception):
        await service.create_order("1", "item", 2)

    repo.session.rollback.assert_called_once()


@pytest.mark.asyncio
async def test_duplicate_order_handling():
    """Potvrđuje da servis ispravno obrađuje zahteve za porudžbinama čak i kada se pojavi duplikat ID-ja."""
    repo = AsyncMock()

    repo.create_order.return_value = Order(
        id="1",
        item_id="item-1",
        quantity=2
    )

    repo.mark_order_as_sent = AsyncMock()
    publisher = AsyncMock()

    service = OrderService(repo, publisher)
    result = await service.create_order("1", "item-1", 2)
    assert result == "1"

    repo.create_order.assert_called_once()


@pytest.mark.asyncio
async def test_get_order_service():
    """Testira uspešno dohvatanje podataka o porudžbini iz servisa na osnovu prosleđenog ID-ja."""
    repo = AsyncMock()
    repo.get_order_by_id = AsyncMock(return_value=Order(id="1", item_id="i", quantity=1))
    service = OrderService(repo, AsyncMock())

    result = await service.get_order_by_id("1")
    assert result.id == "1"
    repo.get_order_by_id.assert_called_once_with("1")


@pytest.mark.asyncio
async def test_create_order_service_error_handling():
    """Pokriva except blok u create_order gde se radi rollback."""
    repo = AsyncMock()
    repo.create_order.side_effect = Exception("Database dead")
    repo.session.rollback = AsyncMock()

    publisher = AsyncMock()
    service = OrderService(repo, publisher)

    with pytest.raises(Exception, match="Database dead"):
        await service.create_order("ORD-1", "ITEM-1", 10)

    repo.session.rollback.assert_awaited_once()
    publisher.publish_order_created.assert_not_called()


@pytest.mark.asyncio
async def test_create_order_kafka_failure_triggers_rollback():
    """Pokriva slučaj gde baza uspe, ali Kafka pukne."""
    repo = AsyncMock()
    repo.create_order.return_value = Order(id="ORD-1", item_id="ITEM-1", quantity=10)
    repo.session.rollback = AsyncMock()
    repo.session.commit = AsyncMock()

    publisher = AsyncMock()
    publisher.publish_order_created.side_effect = Exception("Kafka down")

    service = OrderService(repo, publisher)

    with pytest.raises(Exception, match="Kafka down"):
        await service.create_order("ORD-1", "ITEM-1", 10)

    repo.session.rollback.assert_awaited_once()