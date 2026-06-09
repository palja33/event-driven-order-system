import pytest
from unittest.mock import AsyncMock
from src.services.inventory_service import InventoryService
from src.events.schemas import OrderCreatedEvent


@pytest.mark.parametrize("reserve_result, expected_success, expected_event_status", [
    ("RESERVED", True, "RESERVED"),
    ("FAILED", False, "FAILED"),
])
@pytest.mark.asyncio
async def test_process_order_scenarios(reserve_result, expected_success, expected_event_status):
    """Parametrizovan test za uspeh i neuspeh obrade porudžbine."""
    # Arrange
    mock_repo = AsyncMock()
    mock_repo.reserve_stock.return_value = reserve_result
    mock_publisher = AsyncMock()

    service = InventoryService(repo=mock_repo, publisher=mock_publisher)
    event = OrderCreatedEvent(order_id="1", item_id="1", quantity=1)

    # Act
    is_success = await service.process_order(event)

    # Assert
    assert is_success == expected_success
    mock_publisher.publish.assert_called_once()
    _, kwargs = mock_publisher.publish.call_args
    assert kwargs['event'].status == expected_event_status