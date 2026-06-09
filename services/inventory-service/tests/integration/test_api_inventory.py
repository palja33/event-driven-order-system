from unittest.mock import MagicMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.db.models import InventoryItem


@pytest.mark.asyncio
async def test_seed_inventory_endpoint(client: AsyncClient, db_session: AsyncSession):
    """Integracioni test: Provera /inventory POST endpointa."""
    payload = {
        "item_id": "KEYBOARD-Z",
        "quantity": 50
    }

    response = await client.post("/inventory", json=payload)

    assert response.status_code == 201
    assert "KEYBOARD-Z" in response.json()["message"]

    stmt = select(InventoryItem).where(InventoryItem.item_id == "KEYBOARD-Z")
    result = await db_session.execute(stmt)
    item = result.scalar_one_or_none()

    assert item is not None
    assert item.quantity == 50


@pytest.mark.asyncio
async def test_seed_inventory_endpoint_update(client: AsyncClient, db_session: AsyncSession):
    """Integracioni test: Dodavanje količine na postojeći artikal."""
    await client.post("/inventory", json={"item_id": "MONITOR-W", "quantity": 10})

    response = await client.post("/inventory", json={"item_id": "MONITOR-W", "quantity": 15})
    assert response.status_code == 201

    stmt = select(InventoryItem).where(InventoryItem.item_id == "MONITOR-W")
    result = await db_session.execute(stmt)
    item = result.scalar_one()

    assert item.quantity == 25