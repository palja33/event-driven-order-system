from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_inventory_repository, get_db
from src.db.repository import InventoryRepository
from src.events.publisher import kafka_publisher
from src.schemas.requests import AddInventoryRequest

router = APIRouter(tags=["Inventory"])


@router.post("/inventory", status_code=status.HTTP_201_CREATED)
async def seed_inventory(
    request: AddInventoryRequest,
    repo: InventoryRepository = Depends(get_inventory_repository),
) -> Dict[str, Any]:
    """Ubacuje ili ažurira količinu zaliha određenog artikla radi testiranja sistema."""
    item = await repo.get_item(request.item_id)

    if item:
        await repo.update_quantity(
            request.item_id, item.quantity + request.quantity
        )
    else:
        await repo.create_item(request.item_id, request.quantity)

    await repo.session.commit()
    return {
        "message": f"Artiklu {request.item_id} uspešno dodato {request.quantity} komada."
    }


@router.get("/healthz", status_code=status.HTTP_200_OK)
async def health_check(
    session: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Proverava status zdravlja servisa, baze podataka i Kafka brokera."""
    health_status: Dict[str, Any] = {"status": "healthy", "components": {}}

    try:
        await session.execute(text("SELECT 1"))
        health_status["components"]["database"] = "UP"
    except Exception as e:
        health_status["status"] = "unhealthy"
        health_status["components"]["database"] = f"DOWN: {str(e)}"

    try:
        if kafka_publisher.producer:
            kafka_publisher.producer.list_topics(timeout=1.0)
            health_status["components"]["kafka"] = "UP"
        else:
            health_status["components"]["kafka"] = "DOWN: Producer not started"
    except Exception as e:
        health_status["status"] = "unhealthy"
        health_status["components"]["kafka"] = f"DOWN: {str(e)}"

    if health_status["status"] == "unhealthy":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=health_status,
        )

    return health_status