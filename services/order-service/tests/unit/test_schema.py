import pytest
from pydantic import ValidationError

from src.events.schemas import OrderCreatedEvent
from src.schemas.requests import CreateOrderRequest


def test_valid_schema():
    """Verifikuje da Pydantic model ispravno validira ispravno formatiran zahtev za kreiranje porudžbine."""
    req = CreateOrderRequest(
        orderId="1",
        itemId="item-1",
        quantity=2
    )

    assert req.quantity == 2


def test_invalid_quantity():
    """Osigurava da validacija odbija kreiranje zahteva sa količinom manjom ili jednakom nuli."""
    with pytest.raises(ValidationError):
        CreateOrderRequest(
            orderId="1",
            itemId="item-1",
            quantity=0
        )


def test_create_order_request_valid():
    """Testira ispravan format JSON-a ka našem API-ju."""
    data = {"orderId": "ORD-123", "itemId": "ITEM-99", "quantity": 10}
    req = CreateOrderRequest(**data)
    assert req.orderId == "ORD-123"
    assert req.quantity == 10


@pytest.mark.parametrize("invalid_data", [
    {"orderId": "1", "itemId": "1", "quantity": 0},
    {"orderId": "1", "itemId": "1", "quantity": -5},
    {"orderId": "1", "itemId": "1"},
    {"orderId": 123, "itemId": "1", "quantity": 1},
])
def test_create_order_request_invalid(invalid_data):
    """Testira validaciju negativnih scenarija za ulazni request."""
    with pytest.raises(ValidationError):
        CreateOrderRequest(**invalid_data)


def test_order_created_event_serialization():
    """Proverava da li se OrderCreatedEvent model ispravno serijalizuje u očekivani JSON format."""
    event = OrderCreatedEvent(
        order_id="ORD-001",
        item_id="LAPTOP-Z",
        quantity=1
    )
    json_str = event.model_dump_json()
    assert '"order_id":"ORD-001"' in json_str
    assert '"item_id":"LAPTOP-Z"' in json_str
    assert '"quantity":1' in json_str


def test_order_created_event_invalid():
    """Provera da event ne dozvoljava pogrešne tipove podataka."""
    with pytest.raises(ValidationError):
        OrderCreatedEvent(
            order_id=123,
            item_id="ITEM",
            quantity="invalid"
        )