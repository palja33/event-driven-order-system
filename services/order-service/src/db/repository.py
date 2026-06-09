from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.models import Order


class OrderRepository:
    """Klasa zadužena za direktnu komunikaciju sa bazom podataka za entitet Order."""

    def __init__(self, session: AsyncSession) -> None:
        """Inicijalizuje repozitorijum sa prosleđenom asinkronom sesijom."""
        self.session = session

    async def create_order(
        self, order_id: str, item_id: str, quantity: int
    ) -> Order:
        """Kreira novi objekat narudžbine i šalje ga ka bazi podataka."""
        new_order = Order(id=order_id, item_id=item_id, quantity=quantity)
        self.session.add(new_order)
        await self.session.flush()
        return new_order

    async def get_order_by_id(self, order_id: str) -> Order | None:
        """Dohvata instancu narudžbine na osnovu njenog primarnog ključa."""
        stmt = select(Order).where(Order.id == order_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def mark_order_as_sent(self, order_id: str) -> None:
        """Menja status specifične narudžbine u 'SENT'."""
        stmt = update(Order).where(Order.id == order_id).values(status="SENT")
        await self.session.execute(stmt)

    async def update_order_status(self, order_id: str, status: str) -> None:
        """Ažurira status odabrane narudžbine na prosleđenu vrednost."""
        stmt = update(Order).where(Order.id == order_id).values(status=status)
        await self.session.execute(stmt)