import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from src.db.repository import OrderRepository
from src.main import app
from src.db.models import Order
from src.events.publisher import kafka_publisher


@pytest.mark.asyncio
async def test_create_order_happy_path(mocker, db_session):
    """Proverava standardni protok: Baza čuva, Kafka šalje."""

    # Arrange: Ućutkamo Kafku
    mocker.patch.object(kafka_publisher, "publish_order_created", return_value=None)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Act
        response = await ac.post("/orders", json={"orderId": "100", "itemId": "i-1", "quantity": 2})

    # Assert: API odgovor
    assert response.status_code == 201

    # Assert: Stanje sistema u bazi mora biti "SENT"
    stmt = select(Order).where(Order.id == "100")
    order = (await db_session.execute(stmt)).scalar_one()
    assert order.status == "SENT"


@pytest.mark.asyncio
async def test_create_order_resilience_when_kafka_down(mocker, db_session):
    """Proverava da li sistem gubi podatke ako broker padne."""

    mocker.patch.object(kafka_publisher, "publish_order_created", side_effect=Exception("Connection refused"))

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Act
        response = await ac.post("/orders", json={"orderId": "200", "itemId": "i-2", "quantity": 5})

    # Assert: API prepoznaje grešku
    assert response.status_code == 500
    assert "Doslo je do greske" in response.json()["detail"]["message"]

    stmt = select(Order).where(Order.id == "200")
    order = (await db_session.execute(stmt)).scalar_one()
    assert order.status == "CREATED"


@pytest.mark.asyncio
async def test_get_order_status_endpoint(db_session):
    """Proverava endpoint za dobijanje statusa porudžbine"""
    repo = OrderRepository(db_session)
    await repo.create_order(order_id="111", item_id="i1", quantity=1)
    await db_session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/orders/111/status")

    assert response.status_code == 200
    assert response.json()["order_id"] == "111"


@pytest.mark.asyncio
async def test_get_order_status_not_found(db_session):
    """Proverava da li API vraća 404 za nepostojeću narudžbinu."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/orders/nepostojeci-id/status")

    assert response.status_code == 404
    assert response.json()["detail"] == "Narudžbina nije pronađena"


@pytest.mark.asyncio
async def test_create_order_validation_error():
    """Proverava da li API odbija loš format zahteva."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Šaljemo quantity: 0 (schema zahteva gt=0)
        response = await ac.post("/orders", json={"orderId": "1", "itemId": "i-1", "quantity": 0})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_nonexistent_order_status(client):
    """Pokriva 404 granu u get_order_status."""
    response = await client.get("/orders/NEPOSTOJI/status")
    assert response.status_code == 404
    assert response.json()["detail"] == "Narudžbina nije pronađena"


@pytest.mark.asyncio
async def test_create_order_invalid_data(client):
    """Pokriva Pydantic validaciju kroz API (422 Unprocessable Entity)."""
    response = await client.post("/orders", json={"orderId": "1", "itemId": "1", "quantity": -5})
    assert response.status_code == 422