from unittest.mock import patch

import pytest
from httpx import AsyncClient, ASGITransport

from src.main import app


@pytest.mark.asyncio
async def test_healthcheck():
    """Testira /healthz endpoint za potvrdu da je servis operativan i dostupan."""
    transport = ASGITransport(app=app)

    async with AsyncClient(
            transport=transport,
            base_url="http://test"
    ) as ac:
        response = await ac.get("/healthz")

    assert response.status_code == 200
    assert "status" in response.json()


@pytest.mark.asyncio
async def test_healthcheck_kafka_down():
    """Testira da /healthz endpoint ispravno vraća 503 Service Unavailable kada Kafka producer nije dostupan."""
    class FakeProducer:
        def list_topics(self, timeout=1.0):
            raise Exception("Kafka down")

    with patch("src.events.publisher.kafka_publisher.producer", FakeProducer()):

        transport = ASGITransport(app=app)

        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            response = await ac.get("/healthz")

        assert response.status_code == 503