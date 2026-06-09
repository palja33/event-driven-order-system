import logging
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from src.api.dependencies import get_db, get_order_service
from src.events.publisher import kafka_publisher
from src.schemas.requests import CreateOrderRequest
from src.services.order_service import OrderService

router = APIRouter(tags=["Orders i Health"])
logger = logging.getLogger(__name__)


@router.get("/orders/{order_id}/status")
async def get_order_status(
    order_id: str, service: OrderService = Depends(get_order_service)
) -> Dict[str, Any]:
    """Dohvata trenutni status narudžbine na osnovu njenog jedinstvenog ID-ja."""
    order = await service.get_order_by_id(order_id)

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Narudžbina nije pronađena",
        )

    return {"order_id": order.id, "status": order.status}


@router.post("/orders", status_code=status.HTTP_201_CREATED)
async def create_order(
    request: CreateOrderRequest,
    service: OrderService = Depends(get_order_service),
) -> Dict[str, Any]:
    """Procesira zahtev i kreira novu narudžbinu u sistemu."""
    logger.info(f"Primljen zahtev za kreiranje narudžbine: {request.orderId}")
    try:
        order_id = await service.create_order(
            order_id=request.orderId,
            item_id=request.itemId,
            quantity=request.quantity,
        )

        logger.info(f"Narudzbina {order_id} uspesno procesirana.")
        return {"message": "Order kreiran", "order_id": order_id}

    except Exception as e:
        logger.error(
            f"Neuspeh pri kreiranju narudžbine {request.orderId}: {str(e)}"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "message": "Doslo je do greske pri obradi porudzbine",
                "error": str(e),
            },
        )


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