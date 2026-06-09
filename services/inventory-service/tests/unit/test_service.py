import pytest
from unittest.mock import AsyncMock

from src.services.inventory_service import InventoryService
from src.events.schemas import OrderCreatedEvent


@pytest.mark.asyncio
async def test_process_order_success():
    """Unit test: Uspešna rezervacija zaliha."""
    mock_repo = AsyncMock()
    mock_repo.reserve_stock.return_value = "RESERVED"
    mock_publisher = AsyncMock()

    service = InventoryService(repo=mock_repo, publisher=mock_publisher)

    event = OrderCreatedEvent(
        order_id="ORD-123",
        item_id="ITEM-1",
        quantity=5
    )

    is_success = await service.process_order(event)

    assert is_success is True

    mock_repo.add_order_log.assert_called_once_with(
        order_id="ORD-123", item_id="ITEM-1", quantity=5, status="CREATED"
    )

    mock_repo.reserve_stock.assert_called_once_with("ORD-123", "ITEM-1", 5)

    mock_publisher.publish.assert_called_once()
    _, kwargs = mock_publisher.publish.call_args
    assert kwargs['topic'] == "inventory_events"
    assert kwargs['event'].status == "RESERVED"


@pytest.mark.asyncio
async def test_process_order_out_of_stock():
    """Unit test: Neuspešna rezervacija (nema na stanju)."""
    mock_repo = AsyncMock()
    mock_repo.reserve_stock.return_value = "FAILED"
    mock_publisher = AsyncMock()

    service = InventoryService(repo=mock_repo, publisher=mock_publisher)

    event = OrderCreatedEvent(
        order_id="ORD-999",
        item_id="ITEM-1",
        quantity=100
    )

    is_success = await service.process_order(event)

    assert is_success is False

    mock_publisher.publish.assert_called_once()
    _, kwargs = mock_publisher.publish.call_args
    assert kwargs['event'].status == "FAILED"