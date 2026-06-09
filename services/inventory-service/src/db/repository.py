from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.models import InventoryItem, OrderItem


class InventoryRepository:
    """Klasa zadužena za direktnu komunikaciju sa bazom podataka za Inventory operacije."""

    def __init__(self, session: AsyncSession) -> None:
        """Inicijalizuje repozitorijum sa prosleđenom asinkronom sesijom."""
        self.session = session

    async def add_order_log(
        self, order_id: str, item_id: str, quantity: int, status: str = "CREATED"
    ) -> OrderItem:
        """Kreira i pamti lokalnu kopiju porudžbine u bazi podataka sa inicijalnim statusom."""
        new_order = OrderItem(
            id=order_id, item_id=item_id, quantity=quantity, status=status
        )
        self.session.add(new_order)
        await self.session.commit()
        return new_order

    async def reserve_stock(
        self, order_id: str, item_id: str, quantity: int
    ) -> str:
        """Atomski proverava raspoloživost artikla, smanjuje zalihe i ažurira status porudžbine."""
        item = await self.get_item(item_id)

        if not item or item.quantity < quantity:
            await self.update_order_status(order_id, "FAILED")
            return "FAILED"

        item.quantity -= quantity
        await self.update_quantity(item_id, item.quantity)

        await self.update_order_status(order_id, "RESERVED")

        return "RESERVED"

    async def update_order_status(
        self, order_id: str, new_status: str
    ) -> None:
        """Ažurira postojeći status porudžbine na prosleđenu vrednost."""
        await self.session.execute(
            update(OrderItem)
            .where(OrderItem.id == order_id)
            .values(status=new_status)
        )
        await self.session.commit()

    async def get_item(self, item_id: str) -> InventoryItem | None:
        """Dohvata određeni artikal iz zaliha na osnovu njegovog identifikatora."""
        stmt = select(InventoryItem).where(InventoryItem.item_id == item_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_quantity(self, item_id: str, new_quantity: int) -> None:
        """Menja dostupnu količinu određenog artikla na tačno zadatu vrednost."""
        stmt = (
            update(InventoryItem)
            .where(InventoryItem.item_id == item_id)
            .values(quantity=new_quantity)
        )
        await self.session.execute(stmt)

    async def create_item(
        self, item_id: str, quantity: int
    ) -> InventoryItem:
        """Upisuje novi artikal u zalihe sa definisanom početnom količinom."""
        item = InventoryItem(item_id=item_id, quantity=quantity)
        self.session.add(item)
        await self.session.flush()
        return item